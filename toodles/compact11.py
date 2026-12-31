"""Small schema-conditioned scorer. Uses no dense sentence model or per-tool state."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import re

import numpy as np

from .data import words
from .infer3 import validate_tools
from .runtime import Recognizer, PACKAGE

DEFAULT = PACKAGE/"compact11"
STOP = set("""
the an a for of is are am i'm be been get me i you my its this that there your their his her it
to from at by please can would could should do have has than or if as now just like then want need
currently current selected named specified specific given using based with and only into via here
myself us our we let make_sure which who being has was s
и для на под над из при за в во с со к по у от до а или о об я меня мне мою мой мои моя это эту
этот этом того ей его вот тут там надо нужно хочу давай сейчас чтобы пожалуйста уже можно пусть мне
бы мой моей свой ты вы текущий текущей текущую текущего выбранный указанной указанного
""".split())


def stem(x, lang):
    if lang=="ru":
        return re.sub(r"(?<=...)(?:ировать|айте|ить|ать|ять|ьте|ыми|ами|ями|ому|ого|ую|ая|ый|ое|ие|ей|ой|ам|ях|ов|ах|ом|ем|ии|ия|и|ы|а|у|е|я|ь|й)$","",x)
    return re.sub(r"(?<=...)(?:ing|ed|s)$","",x)


@lru_cache(maxsize=16384)
def surface_pair(x,y):
    if x==y:
        return 1.
    n=0
    for a,b in zip(x,y):
        if a!=b:
            break
        n+=1
    return 2*n/(len(x)+len(y)) if n>=3 else 0.


class Lexicon:
    def __init__(self, spec, codes):
        self.lang = spec["lang"]
        pairs = np.stack([codes&15,codes>>4],axis=-1).reshape(len(codes),codes.shape[1]*2)
        vec = ((pairs.astype(np.int16)+8)%16-8).astype(np.float32)
        vec /= np.maximum(1e-8,np.linalg.norm(vec,axis=1,keepdims=True))
        self.vector = dict(zip(spec["vocab"],vec,strict=True))
        self.zero = np.zeros(vec.shape[1],np.float32)
        self.roots = {}
        for w in self.vector:
            self.roots.setdefault(stem(w,self.lang),w)
        self.concepts = {}
        self.inflected = {}
        for kind,groups in spec["lex"].items():
            for i,group in enumerate(groups,1):
                for w in group:
                    code = i if kind=="+" else -i
                    self.concepts.setdefault(w,code)
                    self.inflected.setdefault(stem(w,self.lang),code)
        phrases = sorted((w.replace("_"," ") for w in self.concepts if "_" in w),key=lambda w:(-len(w),w))
        self.combine = re.compile(r"\b(?:"+"|".join(phrases)+r")\b")

    def tokens(self, text):
        s = self.combine.sub(lambda m:m[0].replace(" ","_")," ".join(words(text)))
        raw = [w for w in s.split() if w not in STOP and not w.isdigit()]
        return tuple(raw[:32] or [""])

    def encode(self, text):
        ws = self.tokens(text)
        roots = [stem(w,self.lang) for w in ws]
        ids = [self.concepts.get(w,self.inflected.get(r,0)) for w,r in zip(ws,roots)]
        v = np.stack([self.vector.get(w,self.vector.get(self.roots.get(r),self.zero))
                      for w,r in zip(ws,roots)])
        return roots, np.array(ids), v


def interaction(a,b):
    qa,qc,qv = a
    da,dc,dv = b
    sim = qv@dv.T
    raw = np.array([[surface_pair(x,y) if x and y else 0. for y in da] for x in qa],np.float32)
    same = (qc[:,None]==dc)&(dc!=0)
    # A shared suffix/root must not turn two known different actions into synonyms.
    shared = (qc[:,None]>0)&(dc>0)
    conflict = shared&~same
    literal = np.maximum(raw,same)
    literal[conflict] = 0
    soft = np.maximum(literal,sim.clip(0,1)*.84)
    soft[conflict] = 0
    hits,coverage = soft.max(0),soft.max(1)
    noun = dc<=0
    verb = dc>0
    return [
        raw.max(),raw.max(0).mean(),literal.max(0).mean(),literal.max(1).mean(),
        literal[0,0],literal[:,0].max(),literal[0].max(),literal[:,-1].max(),
        hits.mean(),hits.min(),coverage.mean(),coverage.min(),
        hits[0],hits[-1],coverage[0],hits[noun].max(initial=0),
        hits[verb].max(initial=0),hits[noun].mean() if noun.any() else 0,
        sim.max(),sim.max(0).mean(),sim.max(1).mean(),
        np.sum(sim)/(sim.size**.5),sim[0,0],sim[:,0].max(),
        same.any(),(same&shared).any(),conflict.any() and not (same&shared).any(),
        qc[0]>0,dc[0]>0, same[:,0].any(),same[0].any(),
        min(3,(literal.max(0)>.74).sum())/3, min(4,(coverage<.45).sum())/4,
        min(3,(hits<.45).sum())/3, len(qa)/10,len(da)/10,
    ]


def observation(q, lang):
    from .typed4 import cues
    obs = cues(q,lang)
    strength = bool(re.search(r"\b(?:all|every|each|both|everything|все|всех|обе|кажд\w*)\b",q))
    question = bool(re.search(r"^(?:have|is|was|when|who|why|how|what|which|are|has|где|есть|сколько|как|како\w*|когда|почему|что)\b",q))
    delay = bool(re.search(r"\b(?:tomorrow|tonight|later|after|instead|завтра|вечером|потом|через)\b",q))
    return obs,[strength,question,delay]


class Menu:
    """Precompute catalog features once, then score each arriving STT revision."""
    def __init__(self, bank, tools):
        from .typed4 import describe
        self.names = [t["name"] for t in tools]
        self.bank = bank
        self.items = []
        for t in tools:
            d,_,spec = describe(t)
            props = list(t["parameters"]["properties"].values())
            fields = sum(p["type"]=="string" for p in props)
            name = re.sub("([a-z])([A-Z])",r"\1 \2",t["name"])
            self.items.append((bank.encode(d),bank.encode(name),spec,fields))

    def features(self,q):
        from .typed4 import compatibility
        a = self.bank.encode(q)
        obs,context = observation(q,self.bank.lang)
        n = obs[0]
        rows = []
        for desc,name,spec,fields in self.items:
            k = spec[0]
            x = interaction(a,desc)
            y = interaction(a,name) if self.bank.lang=="en" else x
            rows.append([*x,*y[:18],y[21],*y[25:31],*obs,*spec,*context,fields,
                         float(k==n),max(0,n-k),max(0,k-n),compatibility(obs,spec)/4])
        return np.asarray(rows,np.float32)


def recurrent(x, w, depth):
    """Shared cell across depth, parallel candidates, no position embeddings."""
    state = x@w["embed"]+w["bias"]
    h = np.tanh(state)
    for _ in range(depth-1):
        pool = h.max(-2,keepdims=True)
        h = np.tanh(state + h@w["self"] + pool@w["menu"])
    return (h@w["output"])[...,0]+w["offset"]


class Router:
    def __init__(self,path):
        self.config = json.loads((path/"router.json").read_text())
        self.lang = self.config["lang"]
        with np.load(path/"router.npz",allow_pickle=False) as archive:
            self.bank = Lexicon(self.config,archive["codes"])
            self.w = {k:archive[k].astype(np.float32) for k in archive.files
                      if k!="codes" and not k.startswith("early_")}
            self.early = {k:archive["early_"+k].astype(np.float32) for k in self.w}


class Selector:
    def __init__(self,router,tools):
        self.router = router
        self.menu = Menu(router.bank,tools)
        self.threshold = router.config["threshold"]

    def select(self,text,method=None,*,trace=None):
        from .typed4 import intent
        q = intent(text,self.router.lang)
        if trace is not None:
            trace.update(query=q,threshold=self.threshold,candidates=[],reason="filtered")
        if not q:
            return 0
        x = self.menu.features(q)
        scores = recurrent(x,self.router.w,self.router.config["depth"])
        order = np.argsort(-scores,kind="stable")
        top = int(order[0])
        ok = scores[top]>=self.threshold and (len(order)<2 or scores[top]>scores[order[1]])
        if trace is not None:
            trace.update(candidates=[dict(name=self.menu.names[i],score=float(scores[i])) for i in order[:3]],
                         reason="selected" if ok else "threshold")
            if not ok:
                # This head can suggest a name only. It has no path to a final call.
                cfg = self.router.config
                early = recurrent(x,self.router.early,cfg["draft_depth"])
                j = int(early.argmax())
                _,_,spec,strings = self.menu.items[j]
                if (spec[0] or spec[-1] or strings) and early[j]>=cfg["draft_cut"] and (early==early[j]).sum()==1:
                    trace["preview"] = dict(name=self.menu.names[j],score=float(early[j]),cut=cfg["draft_cut"])
        return top+1 if ok else 0


class CompactRecognizer(Recognizer):
    @staticmethod
    def resolve(tokens,lang,tool,raw):
        from .copy11 import repair
        from .ground import resolve
        return repair(tokens,lang,tool,resolve(tokens,lang,tool,raw))


class Engine:
    """Load only the selected locale's standalone router and slots checkpoint."""
    def __init__(self,path=DEFAULT,*,normalize_timers=True):
        self.path = Path(path)
        self.normalize_timers = normalize_timers
        self.tracks = {}

    def open(self,lang,tools):
        from .weights11 import load_decoder
        if lang not in ("ru","en"):
            raise ValueError("Unsupported language")
        validate_tools(tools)
        if lang not in self.tracks:
            decoder,_,vocab = load_decoder(lang,self.path)
            router = Router(self.path/lang)
            if router.lang!=lang:
                raise ValueError("Wrong language for compact router")
            self.tracks[lang] = router,decoder,vocab
        router,decoder,vocab = self.tracks[lang]
        tools = deepcopy(tools)
        return CompactRecognizer(None,tools,dict(lang=lang,method="compact"),None,decoder,vocab,
                                 normalize_timers=self.normalize_timers,selector=Selector(router,tools))
