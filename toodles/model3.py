"""Dynamic tool and value pointers for the third experiment."""
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten

from .codec3 import BINS, FIELDS, OPS, OP_TYPES, TYPES
from .data import LENGTH
from .model import Config, Stack

ARCHES = ("gen", "slots", "hybrid")


def gather(table, index):
    # Batch-local indexing, not a global lookup of tool IDs.
    return table[mx.arange(index.shape[0]).reshape((-1,) + (1,) * (index.ndim - 1)), index]


class Dynamic(nn.Module):
    def __init__(self, arch, width, *, argument_only=False):
        super().__init__()
        if arch not in ARCHES:
            raise ValueError(arch)
        self.arch = arch
        self.argument_only = argument_only
        self.width = width
        cfg = Config(BINS, "base", width, width // 64)
        self.embed = nn.Linear(BINS, width, bias=False)
        self.norm = nn.RMSNorm(width)
        self.position = nn.Embedding(LENGTH + 1, width)
        self.encoder = Stack(cfg)
        self.decoder = Stack(cfg, decoder=True)
        if not argument_only:
            self.route = nn.Linear(width, width, bias=False)
            self.reject = nn.Linear(width, 1)
        self.type = nn.Embedding(len(TYPES), width)
        self.source = nn.Linear(width, width, bias=False)
        self.operator = nn.Linear(width, len(OPS))
        if arch == "gen":
            self.prev = nn.Embedding(len(OPS), width)
        if arch == "hybrid":
            self.condition = nn.Linear(width, width, bias=False)

    def count(self):
        return sum(x.size for _, x in tree_flatten(self.trainable_parameters()))

    def prepare(self, bank, schemas, types):
        # The linear transform of a posterior mean equals the probability-weighted
        # sum of transformed word vectors. Normalize after mixing.
        return (bank, self.norm(self.embed(bank)), schemas[:, 0],
                self.norm(self.embed(schemas)), types)

    def __call__(self, cache, ids, cats, pos, op, labels=None, *, return_passes=False):
        if return_passes and (self.arch != "slots" or not self.argument_only or labels is not None):
            raise ValueError("Pass readouts require slots argument inference")
        bank, embedded, descriptions, schemas, types = cache
        b, length = ids.shape
        mask = mx.concatenate([mx.ones((b, 1), mx.bool_), ids != 0], 1)[:, None, None, :]
        x = mx.concatenate([mx.zeros((b, 1, self.width)), embedded[ids]], 1)
        h = self.encoder(x + 4 * self.position.weight[:length+1], mask)
        if self.argument_only:
            # A separate router supplies exactly one selected catalog entry.
            if cats.shape[1] != 1:
                raise ValueError("Argument decoder requires one schema per row")
            which = mx.ones((b,), mx.int32)
        else:
            # Shared lexical prior, including for previously unseen words.
            bag = bank[ids].sum(1)
            unit = bag * mx.rsqrt(mx.sum(bag * bag, axis=-1, keepdims=True) + 1e-6)
            lexical = unit @ descriptions.T
            semantic = self.route(h[:, 0]) @ schemas[:, 0].T * self.width**-.5
            scores = mx.take_along_axis(semantic + 8 * lexical, cats, axis=1)
            route = mx.concatenate([self.reject(h[:, 0]) + 2,
                                    mx.where(cats > 0, scores, -1e4)], 1)
            which = labels[:, 0] if labels is not None else route.argmax(-1).astype(mx.int32)
        selected = mx.where(which > 0, gather(cats, mx.maximum(0, which-1)), 0)
        desc, kinds = schemas[selected], types[selected]
        fields = desc[:, 1:] + .35 * desc[:, :1] + 8 * self.type(kinds)
        op_type = mx.array(OP_TYPES, mx.int32)[op]
        allowed = (op[:, None, :] == 0) | (op_type[:, None, :] == kinds[:, :, None])
        if labels is not None:
            gold = mx.maximum(0, labels[:, 1:])
            src = gather(pos, gold)

        def decode(q):
            return self.decoder(q, mask, h)

        def source(z):
            return (self.source(z) * self.width**-.5) @ h.swapaxes(1, 2)

        def combine(z, valid):
            a = mx.take_along_axis(source(z), pos[:, None], -1)
            o = mx.take_along_axis(self.operator(z), op[:, None], -1)
            return mx.where(valid, a + o, -1e4)

        def prediction(logits):
            return mx.concatenate([which[:, None], logits.argmax(-1).astype(mx.int32)], 1)

        def feedback(prev):
            return .5 * gather(h, gather(pos, prev)) + 6 * self.prev(gather(op, prev))

        if self.arch == "gen":
            if labels is None:
                # The next decision sees every actual preceding value token.
                # Decode a fixed three positions; missing properties are masked.
                q = fields[:, :1]
                values = []
                for i in range(FIELDS):
                    z = decode(q)[:, -1:]
                    step = combine(z, allowed[:, i:i+1]).argmax(-1).astype(mx.int32)
                    values.append(step)
                    if i < FIELDS-1:
                        q = mx.concatenate([q, fields[:, i+1:i+2] + feedback(step)], 1)
                return mx.concatenate([which[:, None], *values], 1)
            q = mx.concatenate([fields[:, :1], fields[:, 1:] + feedback(gold[:, :-1])], 1)
            logits = combine(decode(q), allowed)
        elif self.arch == "slots":
            if return_passes:
                # Project every pass with the same trained output head and
                # candidate mask. Only the last pass was supervised.
                states = self.decoder(fields, mask, h, return_passes=True)
                return mx.stack([prediction(combine(z, allowed)) for z in states])
            logits = combine(decode(fields), allowed)
        else:
            z = decode(fields)
            possible = (allowed[:, :, :, None] &
                        (pos[:, None, :, None] == mx.arange(length + 1))).any(axis=2)
            loc = mx.where(possible, source(z), -1e4)
            pick = src if labels is not None else loc.argmax(-1).astype(mx.int32)
            conditioned = z + self.condition(gather(h, pick))
            ops = mx.take_along_axis(self.operator(conditioned), op[:, None], -1)
            logits = mx.where(allowed & (pos[:, None, :] == pick[:, :, None]), ops, -1e4)

        if labels is None:
            return prediction(logits)
        loss = 0. if self.argument_only else nn.losses.cross_entropy(route, which, reduction="mean")
        losses = nn.losses.cross_entropy(logits, gold)
        if self.arch == "hybrid":
            losses = losses + nn.losses.cross_entropy(loc, src)
        active = labels[:, 1:] >= 0
        return loss + (losses * active).sum() / mx.maximum(active.sum(), 1)
