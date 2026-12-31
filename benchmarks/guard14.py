"""Small schema-conditioned verifier. Inference uses only NumPy and Compact 12.1."""
from functools import lru_cache
from pathlib import Path
import re
import numpy as np
from toodles.compact11 import DEFAULT, STOP, surface_pair, stem
from toodles.compact12 import input_features
from toodles.fields12 import Engine as Base
from toodles.router4 import linear
from toodles.values3 import _NUMBERS
from toodles.data import words

ROOT = DEFAULT.parent/"guard14"
FILLER = STOP | set("""
default existing active whole named specific currently system into in on of with at
also go ahead exactly directly just some particular click need want sure give me use using
i d have an put make already someone right away should time option value set new whose one single
нужен нужна нужно нужны надо мне сейчас хочу поставь сделай выбранного
выбранной выбранное выбранную текущем текущего текущую указанного указанной
данный активной пожалуйста уже давай нажатие самое один одну из
новое нового заданный по данному заданного прямо данный этот этой значение
""".split())
STOP_TAIL = re.compile(r"\b(?:never ?mind|forget (?:it|that)|cancel (?:it|that|this)|i changed my mind|don t do (?:it|that)|ignore (?:that|this)|leave it (?:alone|as it is)|scratch that|no thanks|hold on|wait (?:i|we)|не надо|не делай|передумал[аи]?|отбой|не нужно|не стоит|оставь как (?:есть|было)|ничего не|отменяю|нет отмен[аи]|стой|хотя нет|забудь)\b")


@lru_cache(maxsize=16384)
def lexical(a,b,lang):
    if a==b:
        return 1.
    aa,bb=stem(a,lang),stem(b,lang)
    if aa==bb:
        return .97
    if min(len(aa),len(bb))>=4 and (aa.startswith(bb) or bb.startswith(aa)):
        return .88
    return surface_pair(a,b) if min(len(a),len(b))>=4 else 0.


def encode(bank,text):
    ws=[w for w in bank.tokens(text) if w and w not in FILLER and w not in _NUMBERS[bank.lang]]
    filtered=" ".join(ws)
    _,ids,vectors=bank.encode(filtered)
    return bank.tokens(filtered),ids,vectors


def align(a,b,lang,free):
    q,qc,qv=a
    d,dc,dv=b
    sim=qv@dv.T
    shared=(qc[:,None]==dc)&(dc!=0)
    conflict=(qc[:,None]>0)&(dc>0)&~shared
    lex=np.array([[lexical(x,y,lang) if x and y else 0 for y in d] for x in q],np.float32)
    hard=np.maximum(lex,shared)
    hard[conflict]=0
    score=np.maximum(hard,(sim*.91).clip(0,1))
    score[conflict]=0
    sq,sd=score.max(1),score.max(0)
    qh,dh=hard.max(1),hard.max(0)
    usable=np.sort(sq)[min(len(sq)-1,free):]
    unmatched=(qh<.7)
    uncovered=(dh<.7)
    need=max(0,int(unmatched.sum())-free)
    matched=(qh>=.7).sum()
    return [
        score[0,0],sq[0],sd[0],sd[-1],float(qh[0]>.75 and dh[0]>.75),
        matched, (dh>=.7).sum(),matched/max(1,len(q)-free),need,
        need/max(1,len(q)-free),abs(int(unmatched.sum())-free),uncovered.sum(),
        usable.mean(),usable.min(),sd.mean(),sd.min(),(usable<.4).sum(),(sd<.4).sum(),
        (unmatched&(qc>0)).sum(),(uncovered&(dc>0)).sum(),
        (unmatched&(qc<0)).sum(),(uncovered&(dc<0)).sum(),
        bool((shared&(dc>0)).any() and (shared&(dc<0)).any()),
        (dh[0]>.8 and matched>=2),len(q)-free-len(d),
        sim.max(1).mean(), sim.max(0).mean(),sim[0,0],
        max(0,free-int(unmatched.sum())), (sq>.8).sum()>=2 and not need,
    ]


def schema(bank,t):
    desc=" ".join(words(t["description"]))
    fields=t["parameters"]["properties"].values()
    full=desc+" "+" ".join(sorted(" ".join(words(p["description"])) for p in fields))
    strings=sum(p["type"]=="string" for p in fields)
    return encode(bank,desc),encode(bank,full),strings


def augment(selector,q,tools,schemas):
    from benchmarks.polarity14 import features
    from benchmarks.risk14 import flags
    lang=selector.router.lang
    x=input_features(selector.menu.features(q),selector.router)
    old=linear(selector.gate,x)
    a=encode(selector.router.bank,q)
    extra=np.array([align(a,short,lang,n)+align(a,full,lang,n) for short,full,n in schemas],np.float32)
    polarity=np.array([features(q,tool,lang) for tool in tools],np.float32)
    risk=np.array([flags(q,tool) for tool in tools],np.float32)
    return np.column_stack([old,x,extra,polarity,risk]).astype(np.float32)


def eligible(text,lang):
    from toodles.typed4 import intent
    if STOP_TAIL.search(text) or re.search(
        r"\b(?:wait (?:don t|keep|leave|stay|stop|no|forget|never|cancel)|no wait|actually no|"
        r"нет (?:пусть|остав\w*|остан\w*|не)|ой остав\w*|подожди (?:не|оставь|стой))\b",text
    ):
        return ""
    return intent(text,lang)


def evaluate(model,x):
    # Internal nodes point at two consecutive children. Sum raw tree margins.
    x=x[:,model["cols"]]
    if "coef" in model:
        return x @ model["coef"] + model["offset"]
    feat,left,value=model["feat"],model["left"],model["value"]
    rows=np.arange(len(x))[:,None]
    pos=np.broadcast_to(model["roots"],(len(x),len(model["roots"])))
    for _ in range(int(model["depth"])):
        j=feat[pos]
        pos=np.where(j<0,pos,left[pos]+(x[rows,j]>value[pos]))
    return value[pos].sum(axis=1)


class Guard:
    def __init__(self, base, tools, weights, cut):
        self.base=base
        self.router=base.router
        self.tools=tools
        self.names=base.names
        self.schemas=[schema(self.router.bank,t) for t in tools]
        self.weights=weights
        self.threshold=cut

    def select(self,text,method=None,*,trace=None):
        q=eligible(text,self.router.lang)
        if trace is not None:
            trace.update(query=q,threshold=self.threshold,candidates=[],reason="filtered")
        if not q:
            return 0
        x=augment(self.base,q,self.tools,self.schemas)
        scores=evaluate(self.weights,x)-float(self.weights["penalty"])*x[:,183].astype(np.float64)
        order=np.argsort(-scores,kind="stable")
        j=int(order[0])
        ok=scores[j]>=self.threshold and (len(order)<2 or scores[j]>scores[order[1]])
        if trace is not None:
            trace.update(reason="selected" if ok else "threshold",
                         candidates=[dict(name=self.names[i],score=float(scores[i])) for i in order[:3]])
            if not ok:
                draft={}
                self.base.select(text,method,trace=draft)
                if "preview" in draft:
                    trace["preview"]=draft["preview"]
        return j+1 if ok else 0


class Engine(Base):
    def __init__(self,mode="strict",path=ROOT):
        super().__init__()
        if mode not in ("strict","recall","cautious","robust"):
            raise ValueError(f"Unknown operating point {mode}")
        self.mode=mode
        self.folder=Path(path)
        self.model={}

    def open(self,lang,tools):
        from benchmarks.slots14 import resolve
        session=super().open(lang,tools)
        if lang not in self.model:
            with np.load(self.folder/f"{lang}.npz",allow_pickle=False) as f:
                self.model[lang]=dict(f)
        config=self.model[lang]
        if str(config["lang"])!=lang:
            raise ValueError("Wrong language for verifier")
        if len(tools)==1:
            params={k[5:]:v for k,v in config.items() if k.startswith("solo_")}
            params["penalty"]=config["penalty"]
            cut=params["cut"]
        else:
            params=config
            cut=config[self.mode]
        session.selector=Guard(session.selector,session.tools,params,float(cut))
        session.resolve=resolve
        return session
