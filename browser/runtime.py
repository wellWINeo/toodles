"""JSON bridge. All text and catalog data are values, never Python source."""
from functools import lru_cache
import json

from benchmarks import shrink20
from benchmarks.pair32 import Engine
from benchmarks.timer_preview import adapt_timer


class BrowserLexicon(shrink20.Lexicon):
    def encode(self, text):
        labels, ids, vectors = super().encode(text)
        # Wasm lacks the native BLAS kernels. Accumulate lexical similarities
        # in double precision before the router converts the features to FP32.
        return labels, ids, vectors.astype(float)


shrink20.Lexicon = BrowserLexicon
_engine = Engine()


@lru_cache(maxsize=2)
def _session(lang, catalog):
    tools = json.loads(catalog)
    return adapt_timer(_engine.open(lang, tools), lang, tools)


def predict(lang, text, catalog):
    trace = {}
    result = _session(lang, catalog).predict(text, trace=trace)
    return json.dumps({"result": result, "trace": trace}, allow_nan=False)
