"""Description-based routing. Fit a scalar score per pair, never a tool ID."""
from functools import lru_cache
import re
import numpy as np

from .codec3 import pooled, token
from .data import words
from .values3 import candidates

METHODS = ("lexical", "bi", "late", "cross", "rerank")
CUT = {
    "ru": (r"^(?:(?:пожалуйста|давай|сейчас|срочно|сразу|ладно|хорошо|тогда|слушай|теперь|а теперь|прямо сейчас) )+",
           r" (?:пожалуйста|если можно|если получится|как можно скорее|по возможности|если можешь|если не трудно)$"),
    "en": (r"^(?:(?:please|could you|can you|would you|okay|now|hey|all right|then|just) )+",
           r" (?:please|if possible|if you can|as soon as possible|when you can|if you would|if you please)$")
}
VETO = {
    "ru": r"^(?:не |не надо |не нужно |нет$)|(?:^| )(?:нет отмени|отмена|не надо|ничего не делай|забудь|оставь как было|я передумал[а]?|отбой)$",
    "en": r"^(?:do not |don t |dont |never |no )|(?:^| )(?:cancel that|cancel|never mind|forget it|leave it alone|ignore that|stop that|i changed my mind)$"
}


def clean(text, lang):
    text = " ".join(words(text))
    for pattern in CUT[lang]:
        text = re.sub(pattern, "", text)
    return text


def veto(text, lang):
    return not text or re.search(VETO[lang], text) is not None


@lru_cache(maxsize=16384)
def surface(text):
    pieces = text.split()
    return pooled(text), np.stack([token(w) for w in pieces] or [token("")])


def align(a, b):
    similarity = a @ b.T
    nearest = similarity.max(0)
    return (nearest.mean(), nearest.min(), nearest.max(), similarity.max(1).mean(),
            similarity[0, 0], similarity[0].max(), similarity[:, -1].max())


def pair_features(query, description, encoded, lexical=False):
    a, q = surface(query)
    b, d = surface(description)
    scores = [a @ b, *align(q, d)]
    if not lexical:
        x, u = encoded[query]
        y, v = encoded[description]
        scores.extend([x @ y, *align(u, v)])
    return scores


def fit(x, y):
    """Balanced, L2 regularized logistic regression via Newton steps."""
    x = x.astype(np.float64)
    center, sd = x.mean(0), x.std(0).clip(.05)
    z = np.column_stack([(x-center)/sd, np.ones(len(x))])
    coef = np.zeros(z.shape[1])
    weight = np.where(y, .5/y.mean(), .5/(1-y.mean()))
    reg = np.eye(z.shape[1])*len(y)*.003
    reg[-1, -1] = 0.
    for _ in range(16):
        p = 1/(1+np.exp(-np.clip(z@coef, -30, 30)))
        h = z.T @ (z*(p*(1-p)*weight)[:, None]) + reg
        update = np.linalg.solve(h, z.T @ ((p-y)*weight) + reg@coef)
        coef -= update
        if abs(update).max() < 1e-6:
            break
    w = coef[:-1] / sd
    return dict(w=w.tolist(), b=float(coef[-1] - center @ w))


def linear(model, x):
    return x @ np.asarray(model["w"]) + model["b"]


def train_pairs(cases, lang, max_cases=2600):
    """Positive and several distractors per command. Use all negative commands."""
    rng = np.random.default_rng(340)
    pairs = {}
    for i in rng.permutation(len(cases))[:max_cases]:
        c = cases[i]
        q = clean(c.text, lang)
        if veto(q, lang):
            continue
        target = c.labels[-1].get("tool")
        pool = [(t["description"], t["name"] == target) for t in c.tools]
        sims = [surface(q)[0] @ surface(s)[0] for s, _ in pool]
        indices = set(np.argsort(sims)[-2:])
        indices.add(int(rng.integers(len(pool))))
        for j, (s, match) in enumerate(pool):
            if match or j in indices:
                pairs[q, s] = int(match)
    return pairs


def encode_unique(encoder, pairs):
    unique = list(dict.fromkeys(t for pair in pairs for t in pair))
    return dict(zip(unique, encoder.encode(unique), strict=True))


def train_router(cases, lang, encoder):
    pairs = train_pairs(cases, lang)
    enc = encode_unique(encoder, pairs)
    x = np.asarray([pair_features(q, d, enc) for q, d in pairs])
    y = np.array(list(pairs.values()), np.int32)
    joint = np.asarray(encoder.encode(list(pairs), joint=True))
    return dict(lang=lang, pairs=len(y), bits=encoder.bits, positive=int(y.sum()),
                lexical=fit(x[:, :8], y), late=fit(x, y), cross=fit(np.column_stack([x, joint]), y))


def scored(model, features, joint=None):
    scores = {"lexical": linear(model["lexical"], features[:, :8])}
    if features.shape[1] > 8:
        scores.update(bi=features[:, 8], late=linear(model["late"], features))
    if joint is not None:
        scores["cross"] = linear(model["cross"], np.column_stack([features, joint]))
    return scores


def score_groups(groups, model, encoder, methods=METHODS):
    """Rank public (text, tools) rows. Return one vector per catalog and system."""
    lang = model["lang"]
    rows = []
    for text, tools in groups:
        q = clean(text, lang)
        rows.append([] if veto(q, lang) else [(q, t["description"]) for t in tools])
    pairs = list(dict.fromkeys(p for row in rows for p in row))
    lookup = {p:i for i,p in enumerate(pairs)}
    use_joint = any(m in ("cross", "rerank") for m in methods)
    lexical = set(methods) == {"lexical"}
    all_scores = {}
    if pairs:
        enc = {} if lexical else encode_unique(encoder, pairs)
        x = np.asarray([pair_features(q, d, enc, lexical) for q, d in pairs])
        joint = np.asarray(encoder.encode(pairs, joint=True)) if use_joint else None
        all_scores = scored(model, x, joint)
    result = {k: [] for k in methods}
    for row, (_, tools) in zip(rows, groups):
        if not row:
            for k in methods:
                result[k].append(np.full(len(tools), -np.inf))
            continue
        ids = [lookup[p] for p in row]
        for k in methods:
            if k == "rerank":
                keep = np.argsort(-all_scores["bi"][ids], kind="stable")[:4]
                scores = np.full(len(row), -np.inf)
                scores[keep] = all_scores["cross"][ids][keep]
            else:
                scores = all_scores[k][ids]
            result[k].append(scores)
    return result


def threshold(scores, negative, limit=.05):
    """Most permissive global threshold satisfying empirical negative acceptance."""
    values = np.asarray([np.max(s) for s, neg in zip(scores, negative, strict=True) if neg])
    if not len(values):
        raise ValueError("Calibration needs negatives")
    bound = float(np.sort(values)[::-1][int(len(values)*limit)])
    return float(np.nextafter(bound, np.inf)) if np.isfinite(bound) else -1e6


def decision(scores, cutoff):
    idx = int(np.argmax(scores))
    return idx+1 if float(scores[idx]) >= cutoff else 0


class Router:
    """Cache only the descriptions for a running catalog. No history of future words."""
    def __init__(self, encoder, model, method, tools):
        self.encoder, self.model, self.method = encoder, model, method
        self.descriptions = [t["description"] for t in tools]
        self.cache = ({} if method == "lexical" else
                      dict(zip(self.descriptions, encoder.encode(self.descriptions), strict=True)))

    def scores(self, text):
        q = clean(text, self.model["lang"])
        if veto(q, self.model["lang"]):
            return np.full(len(self.descriptions), -np.inf)
        lexical = self.method == "lexical"
        enc = {} if lexical else {**self.cache, q:self.encoder.encode([q])[0]}
        x = np.asarray([pair_features(q, d, enc, lexical) for d in self.descriptions])
        if self.method in ("cross", "rerank"):
            indices = (np.arange(len(x)) if self.method == "cross" else
                       np.argsort(-x[:, 8], kind="stable")[:4])
            extra = self.encoder.encode([(q, self.descriptions[i]) for i in indices], joint=True)
            out = np.full(len(x), -np.inf)
            out[indices] = linear(self.model["cross"], np.column_stack([x[indices], extra]))
            return out
        return scored(self.model, x)[self.method]

    def select(self, text):
        return decision(self.scores(text), self.model["thresholds"][self.method])
