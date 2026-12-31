"""Public schema + observed words in, constrained candidate pointers out."""
from functools import lru_cache
import zlib

import numpy as np

from .data import LENGTH, words
from .values3 import candidates

BINS = 1024
TOOLS = 32
FIELDS = 3
CANDIDATES = 3 * LENGTH + 3
TYPES = ("pad", "boolean", "string", "integer")
OPS = ("null", "false", "true", "copy", "room", "number", "mul60", "div60", "pad")
OP_TYPES = (0, 1, 1, 2, 2, 3, 3, 3, -1)


@lru_cache(maxsize=8192)
def token(word):
    # Signed hashing keeps accidental collisions approximately centred. New words
    # never require resizing the embedding table or fitting a vocabulary.
    x = np.zeros(BINS, np.float32)
    marked = "^" + word + "$"
    grams = [marked[i:i+n] for n in (2, 3, 4) for i in range(len(marked) - n + 1)]
    for gram in grams + [marked] * 2:
        key = zlib.crc32(gram.encode())
        x[key % BINS] += 1 if key & (1 << 20) else -1
    if word.isdigit():
        x[-1] += 5
    return x / max(float(np.linalg.norm(x)), 1.)


def pooled(text):
    if not (parts := words(text)):
        return np.zeros(BINS, np.float32)
    x = np.sum([token(w) for w in parts], axis=0)
    return x / max(float(np.linalg.norm(x)), 1.)


def signature(tool):
    schema = tool["parameters"]
    props = schema["properties"]
    if (schema["type"] != "object" or set(schema["required"]) != set(props)
            or len(props) > FIELDS or any(p["type"] not in TYPES[1:] for p in props.values())):
        raise ValueError("Expected up to three required scalar properties")
    return tool["description"], tuple((p["type"], p["description"]) for p in props.values())


def schema_arrays(keys):
    features = np.zeros((len(keys) + 1, FIELDS + 1, BINS), np.float32)
    types = np.zeros((len(keys) + 1, FIELDS), np.int32)
    for i, (description, fields) in enumerate(keys, 1):
        features[i, 0] = pooled(description)
        for j, (kind, desc) in enumerate(fields):
            features[i, j+1] = pooled(desc)
            types[i, j] = TYPES.index(kind)
    return features, types


def render(tools, choices, prediction):
    route, *indices = map(int, prediction)
    if route == 0:
        return {"status": "no_call"}
    tool = tools[route-1]
    props = tool["parameters"]["properties"]
    args = {}
    for key, index in zip(props, indices):
        _, op, value = choices[index]
        if value is not None:
            if OP_TYPES[OPS.index(op)] != TYPES.index(props[key]["type"]):
                raise ValueError("Incompatible field prediction")
            args[key] = value
    return dict(status="call" if len(props) == len(args) else "incomplete",
                tool=tool["name"], arguments=args)


def target(tools, choices, label):
    y = [0] + [-1] * FIELDS
    if label["status"] != "no_call":
        y[0] = next(i for i, tool in enumerate(tools, 1) if tool["name"] == label["tool"])
        for j, key in enumerate(tools[y[0]-1]["parameters"]["properties"], 1):
            v = label["arguments"].get(key)
            # Prefer the last mention in a correction. Keep bool and int distinct.
            matches = [i for i, (_, _, val) in enumerate(choices) if type(v) is type(val) and val == v]
            if not matches:
                raise ValueError((label, key, choices))
            y[j] = matches[-1]
    if render(tools, choices, y) != label:
        raise ValueError(("Label not representable", label, choices))
    return y


class Batch:
    """Encode only public inputs. Training labels are built separately."""
    def __init__(self, rows, lang):
        # rows: (tokens, current catalog, optional soft token vectors).
        n = len(rows)
        ids = np.zeros((n, LENGTH), np.int32)
        cats = np.zeros((n, TOOLS), np.int32)
        pos = np.zeros((n, CANDIDATES), np.int32)
        op = np.full((n, CANDIDATES), OPS.index("pad"), np.int32)
        self.choices, self.tools = [], []
        lookup, keys = {}, {}
        wordbank = [np.zeros(BINS, np.float32)]
        for i, (tokens, tools, soft) in enumerate(rows):
            if (len(tokens) > LENGTH or not 1 <= len(tools) <= TOOLS
                    or len({t["name"] for t in tools}) != len(tools)):
                raise ValueError("Check input length, catalog size or duplicate function names")
            if soft is not None and soft.shape != (len(tokens), BINS):
                raise ValueError("Mismatched word alignment")
            for j, word in enumerate(tokens):
                if soft is not None:
                    ids[i, j] = len(wordbank)
                    wordbank.append(soft[j])
                else:
                    if word not in lookup:
                        lookup[word] = len(wordbank)
                        wordbank.append(token(word))
                    ids[i, j] = lookup[word]
            for j, tool in enumerate(tools):
                cats[i, j] = keys.setdefault(signature(tool), len(keys) + 1)
            choices = candidates(tokens, lang)
            for j, (p, action, _) in enumerate(choices):
                pos[i, j], op[i, j] = p+1, OPS.index(action)
            self.choices.append(choices)
            self.tools.append(tools)
        self.inputs = (ids, cats, pos, op)
        self.banks = (np.stack(wordbank), *schema_arrays(keys))

    def targets(self, labels):
        return np.array([target(t, c, y) for t, c, y in
                         zip(self.tools, self.choices, labels, strict=True)], np.int32)

    def decode(self, predictions):
        return [render(t, c, p) for t, c, p in
                zip(self.tools, self.choices, predictions, strict=True)]


def text_rows(cases, drafts=False):
    for case in cases:
        for i in ((1, 2, 3) if drafts else (3,)):
            yield words(" ".join(case.chunks[:i])), case.tools, None
