"""Small full-precision TACT-style encoder-decoder with optional field memory."""
from dataclasses import dataclass

import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten

from .data import LENGTH, SIZES

VARIANTS = ("base", "slots", "recurrent", "dynamic", "adaptive", "free", "recent",
            "local", "anchor")


@dataclass(frozen=True)
class Config:
    vocab: int
    variant: str
    width: int = 64
    heads: int = 2
    enc: int = 6
    dec: int = 4
    refinements: int | None = None
    reset: bool = False
    full_first: bool = False
    fixed_gate: bool = False
    stop_threshold: float = .5

    def __post_init__(self):
        if self.variant not in VARIANTS or min(self.width, self.heads, self.enc, self.dec) < 1:
            raise ValueError(self)
        if self.width % (2 * self.heads):
            raise ValueError("Each head needs an even width")
        if self.refinements is not None and (self.variant not in ("slots", "recent", "recurrent")
                                             or self.refinements < 0):
            raise ValueError("Fixed depth requires field memory")
        if not 0 < self.stop_threshold < 1:
            raise ValueError("Invalid stop probability")


class Attention(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        d = cfg.width
        self.heads = cfg.heads
        self.query = nn.Linear(d, d, bias=False)
        self.kv = nn.Linear(d, 2 * d, bias=False)
        self.output = nn.Linear(d, d, bias=False)
        self.rope = nn.RoPE(d // cfg.heads, traditional=True)

    def __call__(self, x, memory, mask, rotary=False):
        b, t, d = x.shape
        def heads(v):
            return v.reshape(b, -1, self.heads, d // self.heads).transpose(0, 2, 1, 3)
        q = heads(self.query(x))
        k, v = map(heads, mx.split(self.kv(memory), 2, -1))
        if rotary:
            q, k = self.rope(q), self.rope(k)
        scale = (d // self.heads)**-.5
        if d // self.heads == 64:
            # MLX 0.33 on M1 Pro selects a short-query kernel without the
            # logsumexp required by the backward pass at this head size.
            logits = (q * scale) @ k.swapaxes(-1, -2)
            if isinstance(mask, str):
                mask = mx.arange(t)[:, None] >= mx.arange(t)[None, :]
            if mask is not None:
                logits = mx.where(mask, logits, -mx.inf)
            y = mx.softmax(logits, axis=-1) @ v
        else:
            y = mx.fast.scaled_dot_product_attention(q, k, v, scale=scale, mask=mask)
        return self.output(y.transpose(0, 2, 1, 3).reshape(b, t, d))


class Stack(nn.Module):
    """Tie matrix weights across depth, but learn separate RMS gains at each pass."""
    def __init__(self, cfg, decoder=False):
        super().__init__()
        d = cfg.width
        self.attention = Attention(cfg)
        self.cross = Attention(cfg) if decoder else None
        self.up = nn.Linear(d, d * 2, bias=False)
        self.down = nn.Linear(d * 2, d, bias=False)
        self.norms = [[nn.RMSNorm(d) for _ in range(3 if decoder else 2)]
                      for _ in range(cfg.dec if decoder else cfg.enc)]
        self.out = nn.RMSNorm(d)

    def __call__(self, x, mask, memory=None, anchor=False, *, return_passes=False):
        initial = x
        if return_passes:
            stages = []
        for i, norms in enumerate(self.norms):
            if anchor and i:
                x = .75 * x + .25 * initial
            y = norms[0](x)
            x = x + self.attention(y, y, mask if memory is None else "causal", rotary=True)
            if memory is not None:
                x = x + self.cross(norms[1](x), memory, mask)
            x = x + self.down(nn.relu(self.up(norms[-1](x))))
            if return_passes:
                # Apply the output norm for inspection only. The next pass
                # must still receive the original residual stream.
                stages.append(self.out(x))
        return stages if return_passes else self.out(x)


class Network(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        d = cfg.width
        self.embedding = nn.Embedding(cfg.vocab, d)
        self.position = nn.Embedding(LENGTH, d)
        self.encoder = Stack(cfg)
        self.decoder = Stack(cfg, decoder=True)
        self.queries = nn.Embedding(len(SIZES), d)
        self.classifiers = [nn.Linear(d, n) for n in SIZES]
        if cfg.variant not in ("base", "anchor"):
            self.read = Attention(cfg)
            self.write = nn.Linear(2 * d, 2 * d)
            self.norm = nn.RMSNorm(d)
        if cfg.variant == "adaptive":
            self.halt = nn.Linear(d, 1)

    def count(self):
        return sum(x.size for _, x in tree_flatten(self.trainable_parameters()))

    def schema(self, ids):
        # Each row describes a field. Same encoder as speech, separate input and mask.
        mask = ids != 0
        h = self.encoder(self.embedding(ids), mask[:, None, None, :])
        return (h * mask[:, :, None]).sum(1) / mask.sum(1, keepdims=True)

    def encode(self, probs, ends):
        b, t, _ = probs.shape
        stages = ends.shape[1]
        x = probs @ self.embedding.weight + self.position.weight[:t]
        x = mx.broadcast_to(x[:, None], (b, stages, t, self.cfg.width)).reshape(b * stages, t, -1)
        # A leading zero denotes an inactive padded revision. Avoid an empty
        # attention row. Its results are masked out and never used as memory.
        valid = mx.arange(t)[None, None, :] < mx.maximum(ends[:, :, None], 1)
        h = self.encoder(x, valid.reshape(b * stages, 1, 1, t), anchor=self.cfg.variant == "anchor")
        return h.reshape(b, stages, t, -1), valid

    def write_fields(self, z, fields, hist, valid, refine=False):
        if refine and self.cfg.variant == "local":
            message = self.read(z + fields, z, None)
        else:
            message = self.read(z + fields, hist, valid[:, None, None, :])
        g, proposal = mx.split(self.write(mx.concatenate([z, message], -1)), 2, -1)
        keep = .5 if self.cfg.fixed_gate else mx.sigmoid(g)
        return self.norm(keep * z + (1 - keep) * proposal)

    def memories(self, fields, hist, valid, prior=None, offset=0, early=False, hard_depth=False):
        """One base write per revision. Adaptive refinement uses a learned stopping hazard."""
        variant = self.cfg.variant
        if variant in ("base", "anchor"):
            return None, None
        initial = fields if variant != "free" else mx.broadcast_to(self.position.weight[:fields.shape[1]], fields.shape)
        z = initial if prior is None or variant in ("slots", "free") or self.cfg.reset else prior
        first = valid
        if variant in ("recent", "local", "dynamic", "adaptive") and not self.cfg.full_first:
            first = valid & (mx.arange(hist.shape[1])[None, :] >= offset)
        z = self.write_fields(z, initial, hist, first)
        if variant == "adaptive":
            states, probs, stops = [], [], []
            survives = mx.ones((hist.shape[0],))
            for depth in range(3):
                hazard = mx.sigmoid(self.halt(z.mean(1))[:, 0]) if depth < 2 else mx.ones_like(survives)
                if early and hazard.item() >= self.cfg.stop_threshold:
                    return z, depth
                stops.append(hazard >= self.cfg.stop_threshold)
                states.append(z)
                probs.append(survives * hazard)
                survives = survives * (1 - hazard)
                if depth < 2:
                    z = self.write_fields(z, initial, hist, valid, refine=True)
            # Straight-through hard decision during training matches streaming inference.
            weights = mx.stack(probs, axis=1)
            exit_id = mx.argmax(mx.stack(stops, axis=1).astype(mx.int32), axis=1)
            chosen = (mx.arange(3)[None, :] == exit_id[:, None]).astype(mx.float32)
            mix = weights + mx.stop_gradient(chosen - weights)
            return (mx.stack(states, 1) * mix[:, :, None, None]).sum(1), (mix if hard_depth else weights)
        repeats = self.cfg.refinements
        if repeats is None:
            repeats = int(variant in ("local", "dynamic"))
        for _ in range(repeats):
            z = self.write_fields(z, initial, hist, valid, refine=True)
        return z, repeats if early else None

    def decode(self, fields, hist, valid, z):
        items = [fields, hist] if z is None else [fields, z, hist]
        memory = mx.concatenate(items, 1)
        mask = mx.concatenate([mx.ones((hist.shape[0], memory.shape[1] - hist.shape[1]), mx.bool_), valid], 1)
        # Fixed query positions, no ground-truth previous outputs at inference or training.
        q = mx.broadcast_to(self.queries.weight, (hist.shape[0], len(SIZES), self.cfg.width))
        h = self.decoder(q, mask[:, None, None, :], memory)
        return [head(h[:, i]) for i, head in enumerate(self.classifiers)]

    def __call__(self, x, ends, ids, *, return_depths=False):
        b, n = ends.shape
        hist, valid = self.encode(x, ends)
        schema = self.schema(ids)
        fields = mx.broadcast_to(schema, (b, *schema.shape))
        states, costs = [], []
        z = None
        for i in range(n):
            start = ends[:, i-1:i] if i else 0
            if z is not None and i:
                z = mx.where((start > 0)[:, :, None], z, fields)
            z, weights = self.memories(fields, hist[:, i], valid[:, i], z, start, hard_depth=return_depths)
            if z is not None:
                states.append(z)
            if weights is not None:
                costs.append((weights * mx.arange(3)).sum(1))
        flat = lambda a: a.reshape(b*n, *a.shape[2:])
        memory = flat(mx.stack(states, 1)) if states else None
        scores = self.decode(mx.broadcast_to(schema, (b*n, *schema.shape)), flat(hist), flat(valid), memory)
        cost = 0.
        if costs:
            costs = mx.stack(costs, 1)
            if return_depths:
                cost = costs
            else:
                cost = (costs * (ends > 0)).sum() / (ends > 0).sum()
        return [s.reshape(b, n, -1) for s in scores], cost

    def advance(self, x, fields, size, prior=None, offset=0):
        """Single-item streaming path. x contains only currently available words."""
        if not 0 <= offset < size <= x.shape[1] <= LENGTH:
            raise ValueError("Use a growing prefix or replay from the last unchanged state")
        hist, valid = self.encode(x, mx.array([[size]], mx.int32))
        z, depth = self.memories(fields, hist[:, 0], valid[:, 0], prior, offset, early=True)
        scores = self.decode(fields, hist[:, 0], valid[:, 0], z)
        return mx.stack([s.argmax(-1) for s in scores], -1), z, depth


def objective(net, x, ends, ids, y, supervised=None, target_depth=None):
    scores, cost = net(x, ends, ids)
    def field_loss(s, target):
        if supervised is None:
            return nn.losses.cross_entropy(s, target, reduction="mean")
        loss = nn.losses.cross_entropy(s, target, reduction="none")
        return (supervised * loss).sum() / supervised.sum()
    losses = [field_loss(s, y[:, :, j]) for j, s in enumerate(scores)]
    penalty = .015 * cost if target_depth is None else .05 * (cost - target_depth) ** 2
    return sum(losses) + penalty


def predictions(scores):
    return mx.stack([s.argmax(-1) for s in scores], -1)
