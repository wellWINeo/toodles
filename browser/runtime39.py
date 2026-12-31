"""Opt-in Web Worker bridge, sharing the stock worker's NumPy lexicon."""
from functools import lru_cache
import json

import browser_runtime
from benchmarks.pair38 import Engine, FOLLOWUP

_engine = Engine(FOLLOWUP, frozen=browser_runtime._engine)


@lru_cache(maxsize=2)
def _session(lang, catalog):
    return _engine.open(lang, json.loads(catalog))


def predict(lang, text, catalog, demo_speech=False):
    trace = {}
    result = _session(lang, catalog).predict(text, trace=trace)
    trace["resolved"] = result
    return json.dumps({"result": result, "trace": trace}, allow_nan=False)
