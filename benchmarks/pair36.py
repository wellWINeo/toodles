"""Optional support examples, attached only to schemas in the active menu."""
import numpy as np
from benchmarks import pair32,match36
from benchmarks.guard14 import evaluate
from toodles.compact12 import spoken
from toodles.data import words
from toodles.duration6 import normalize_duration
from toodles.runtime import routing_text

ROOT=pair32.ROOT.parent/"choice36"
MODES=("hard","yes","plain","random","support")


def normalize(text,lang):
    return routing_text(normalize_duration(spoken(words(text),lang,None)[0],lang),lang)


def examples(support,tools,lang):
    out=[]
    for tool in tools:
        d=support.get(tool["name"],{})
        if not isinstance(d,dict) or not set(d)<=set(("yes","no")):
            raise ValueError("Expected yes/no example lists")
        groups=[]
        for key in ("yes","no"):
            values=d.get(key,[])
            if not isinstance(values,list) or len(values)>16 or not all(isinstance(t,str) and words(t) for t in values):
                raise ValueError("Expected up to sixteen nonempty examples per list")
            groups.append(tuple(sorted(set(normalize(v,lang) for v in values))))
        if set(groups[0])&set(groups[1]):
            raise ValueError("Contradictory examples")
        out.append(tuple(groups))
    return out


class Selector(pair32.Selector):
    def __init__(self,prior,params,support):
        self.__dict__.update(vars(prior))
        self.bank36=support
        self.model36={k[2:]:v for k,v in params.items() if k.startswith("h_")}
        self.alpha36=float(params["weight"])
        self.cut36=float(params["cut"])
        self.yes_only=str(params["tag"])=="yes"

    def inspect(self,text):
        pair,raw_null,score,null,active,q=super().inspect(text)
        use=[i for i,(yes,no) in enumerate(self.bank36) if yes and (no or self.yes_only)]
        if use:
            margin=score[use]-self.threshold
            x=np.array([[z,*match36.match(text,*self.bank36[i],self.router.lang)]
                        for z,i in zip(margin,use)],np.float32)
            score=score.copy()
            score[use]=evaluate(self.model36,x)+self.alpha36*margin-self.cut36+self.threshold
        return pair,raw_null,score,null,active,q


class Engine(pair32.Engine):
    def __init__(self,mode="hard"):
        super().__init__()
        if mode not in MODES:
            raise ValueError(mode)
        self.arm=mode
        self.head36={}

    def open(self,lang,tools,examples_by_name=None):
        session=super().open(lang,tools)
        if not examples_by_name:
            return session
        bank=examples(examples_by_name,session.tools,lang)
        if lang not in self.head36:
            path=(ROOT/f"{lang}.npz" if self.arm=="hard" else ROOT.parent/"ablation36"/f"{lang}-{self.arm}.npz")
            with np.load(path,allow_pickle=False) as m:
                if str(m["lang"])!=lang or str(m["tag"])!=self.arm:
                    raise ValueError("Incompatible verifier")
                self.head36[lang]=dict(m)
        session.selector=Selector(session.selector,self.head36[lang],bank)
        return session
