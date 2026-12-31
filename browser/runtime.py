"""JSON bridge. All text and catalog data are values, never Python source."""
from functools import lru_cache
import json

from benchmarks import shrink20
from benchmarks.pair32 import Engine
from benchmarks.live_adapter import Engine as Live


class BrowserLexicon(shrink20.Lexicon):
    def encode(self, text):
        labels, ids, vectors = super().encode(text)
        # Wasm lacks the native BLAS kernels. Accumulate lexical similarities
        # in double precision before the router converts the features to FP32.
        return labels, ids, vectors.astype(float)


shrink20.Lexicon = BrowserLexicon
_engine = Engine()
_live = Live(frozen=_engine)
_ROOMS = {"living room", "dining room", "kitchen", "bedroom", "office", "hall"}


@lru_cache(maxsize=2)
def _session(lang, catalog):
    tools = json.loads(catalog)
    return _live.open(lang, tools)


def predict(lang, text, catalog, demo_speech=False):
    trace = {}
    result = _session(lang, catalog).predict(text, trace=trace, voice_rooms=_ROOMS if demo_speech else None)
    return json.dumps({"result": result, "trace": trace}, allow_nan=False)
