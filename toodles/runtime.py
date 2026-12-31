"""One local, non-executing inference path shared by web, text and WAV evaluation."""
from copy import deepcopy
import json
from pathlib import Path
import re

import numpy as np

from . import corpus3, real4
from .adapter import validate
from .codec3 import token, BINS
from .data import words,LENGTH
from .duration6 import normalize_duration
from .ground import resolve
from .infer3 import validate_tools

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT/"results"/"models"
SEMANTIC = ROOT/".local"/"semantic-q4"


def default_tools(lang):
    pool = {**corpus3.catalog(lang), **real4.catalog(lang)}
    return [pool[t] for t in ("set_timer","set_light","set_volume","get_weather",
                               "get_local_time","tell_joke","define_word","list_alarms")]


def routing_text(tokens, lang):
    """Normalize lighting verbs only for search. Keep CTC and copy positions intact."""
    text = " ".join(tokens)
    if lang == "ru" and re.search(r"\b(?:свет|ламп|освещени|люстр)", text):
        text = re.sub(r"\bзажги\b", "включи", text)
        text = re.sub(r"\bпогаси\b", "выключи", text)
    elif lang == "en" and re.search(r"\b(?:lights?|lamps?|lighting)\b", text):
        text = re.sub(r"\blight up\b", "turn on", text)
    return text


class Engine:
    """Load one frozen encoder, one trainable checkpoint per language."""
    def __init__(self, path=PACKAGE, encoder_path=None, *, normalize_timers=False):
        from .semantic4 import Semantic
        self.path=path
        if encoder_path is None and (SEMANTIC/"encoder.json").exists():
            encoder_path=SEMANTIC
        self.encoder=Semantic(encoder_path,bits=4)
        self.normalize_timers=normalize_timers
        self.tracks={}

    def open(self,lang,tools):
        from .evaluate5 import load_net
        from .route5 import Index
        if lang not in ("ru","en"):
            raise ValueError("Unsupported language")
        validate_tools(tools)
        if lang not in self.tracks:
            directory=self.path/lang
            model=json.loads((directory/"router.json").read_text())
            decoder,meta=load_net(directory)
            if meta["lang"] != lang or model["lang"]!=lang or model["bits"]!=self.encoder.bits:
                raise ValueError("Wrong language or precision")
            index=Index(directory/"index.npz")
            vocab=json.loads((directory/"vocab.json").read_text())
            self.tracks[lang]=(model,index,decoder,vocab)
        return Recognizer(self.encoder,deepcopy(tools),*self.tracks[lang],
                          normalize_timers=self.normalize_timers)


class Recognizer:
    resolve = staticmethod(resolve)

    def __init__(self,encoder,tools,model,index,decoder,vocab,*,normalize_timers=False,selector=None):
        self.tools=tools
        self.normalize_timers=normalize_timers
        self.lang=model["lang"]
        self.method=model["method"]
        if selector is None:
            from .route5 import Selector
            selector=Selector(encoder,model,index,tools)
        self.selector=selector
        self.decoder=decoder
        self.vocab=vocab
        self.vectors=np.vstack([np.zeros((2,BINS),np.float32),
                                np.stack([token(w) for w in self.vocab[2:]])])

    def features(self,tokens,soft):
        if soft is None:
            return None
        validate(soft,len(self.vocab))
        if len(soft)!=len(tokens):
            raise ValueError("Misaligned CTC words")
        # Assign out-of-vocabulary mass to what was heard, keeping copying
        # possible for a novel value. No future hypotheses enter the table.
        known=soft@self.vectors
        heard=np.stack([token(w) for w in tokens])
        return known + soft[:,:2].sum(1,keepdims=True)*heard

    def predict(self,text,soft=None,*,trace=None):
        """Populate optional UI diagnostics from this inference only."""
        from .evaluate5 import decode
        tokens=(words(text) if soft is None else text.split()) if isinstance(text,str) else text
        if trace is not None:
            trace.clear()
            trace.update(reason="empty", candidates=[], passes=[])
        if not tokens:
            return {"status":"no_call"}
        if len(tokens)>LENGTH:
            raise ValueError("Transcript too long")
        if self.normalize_timers:
            normalized = normalize_duration(tokens, self.lang)
            if normalized != list(tokens):
                # The replacement has different word boundaries. Preserve the
                # transcript shown to the user and discard stale CTC positions.
                tokens, soft = normalized, None
        if trace is not None:
            trace.update(input=" ".join(tokens), soft=soft is not None)
        ix=self.selector.select(routing_text(tokens,self.lang),self.method,trace=trace)
        if not ix:
            return {"status":"no_call"}
        tool=self.tools[ix-1]
        rows=[(tokens,self.tools,self.features(tokens,soft))]
        raw=decode(self.decoder,self.lang,rows,[ix],
                   passes=trace["passes"] if trace is not None else None)[0]
        return self.resolve(tokens,self.lang,tool,raw)
