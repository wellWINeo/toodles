"""Small bilingual bundle. Lossless router, INT matrix codes, FP32 inference."""
from copy import deepcopy
from io import BytesIO
import json
import lzma
from pathlib import Path

import numpy as np

from toodles.compact11 import DEFAULT,Lexicon
from toodles.compact12 import EXTRA,Recognizer,Selector
from toodles.fields12 import resolve
from toodles.infer3 import validate_tools

ROOT=DEFAULT.parent/"small20"
BITS=5
GROUP=64


def _check(lang):
    if lang not in ("en","ru"):
        raise ValueError(f"Unknown locale {lang}")


def _quantize(matrix,bits):
    """Choose one signed scale per contiguous group by minimum squared error."""
    rows=matrix.reshape(-1,GROUP)
    limit=(1<<(bits-1))-1
    peak=np.maximum(np.abs(rows).max(axis=1,keepdims=True),1.e-5)
    error=np.full_like(peak,np.inf)
    scale=np.zeros_like(peak)
    code=np.zeros_like(rows,dtype=np.int8)
    for ratio in np.linspace(.90,1.04,15,dtype=np.float32):
        step=(peak*ratio/limit).astype(np.float16).astype(np.float32)
        values=np.rint(rows/step).clip(-limit,limit)
        cost=np.square(rows-values*step).sum(axis=1,keepdims=True)
        better=cost<error
        error=np.minimum(error,cost)
        scale=np.where(better,step,scale)
        code=np.where(better,values.astype(np.int8),code)
    return code.reshape(matrix.shape),scale.astype(np.float16)


def export(lang,root=ROOT,bits=BITS):
    """Build from the original FP32 slots parameters and Compact 11 router."""
    import mlx.core as mx
    _check(lang)
    if bits not in (4,5,6,7):
        raise ValueError("Unsupported precision")
    base=DEFAULT/lang
    meta=json.loads((base/"train.json").read_text())
    meta.update(format=f"int{bits}",group_size=GROUP)
    payload=dict(meta=json.dumps(meta),config=(base/"router.json").read_text(),
                 gate=(EXTRA/f"{lang}.json").read_text(),vocab=(base/"vocab.json").read_text())
    with np.load(base/"router.npz",allow_pickle=False) as archive:
        payload.update(dict(archive))
    state=mx.load(str(DEFAULT.parent/lang/"weights.safetensors"))
    assert sum(v.size for v in state.values())==meta["params"]
    for key in sorted(state):
        w=np.asarray(state[key],dtype=np.float32)
        if w.ndim==2:
            payload["arg_"+key],payload["scale_"+key]=_quantize(w,bits)
        else:
            payload["arg_"+key]=w.astype(np.float16)
    buf=BytesIO()
    np.savez(buf,**payload)
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True)
    dest=root/f"{lang}.xz"
    dest.write_bytes(lzma.compress(buf.getvalue()))
    return dest.stat().st_size


def _read(lang,root):
    _check(lang)
    with np.load(BytesIO(lzma.decompress((Path(root)/f"{lang}.xz").read_bytes())),allow_pickle=False) as f:
        data=dict(f)
    for k in ("meta","config","gate","vocab"):
        data[k]=json.loads(str(data[k]))
    if any(data[k]["lang"]!=lang for k in ("meta","config","gate")):
        raise ValueError("Locale mismatch")
    return data


class Router:
    def __init__(self,lang,root=ROOT,*,_data=None):
        d=_read(lang,root) if _data is None else _data
        self.lang=lang
        self.config=d["config"]
        self.bank=Lexicon(self.config,d["codes"])
        self.early={k[6:]:v.astype(np.float32) for k,v in d.items() if k.startswith("early_")}
        self.w={k:d[k].astype(np.float32) for k in self.early}


def load_decoder(lang,root=ROOT,*,_data=None):
    """Decompress into memory only. No fallback to uncompressed model files."""
    import mlx.core as mx
    from toodles.model3 import Dynamic
    d=_read(lang,root) if _data is None else _data
    meta=d["meta"]
    net=Dynamic(meta["arch"],meta["width"],argument_only=True)
    weights=[]
    for name,value in d.items():
        if name.startswith("arg_"):
            key=name[4:]
            w=value.astype(np.float32)
            if value.ndim==2:
                w.reshape(-1,meta["group_size"])[:]*=d["scale_"+key]
            weights.append((key,mx.array(w)))
    net.load_weights(weights,strict=True)
    net.eval()
    mx.eval(net.parameters())
    return net,meta,d["vocab"]


class Engine:
    """Standalone equivalent of fields12.Engine, ready for a replacement selector."""
    def __init__(self,path=ROOT,*,normalize_timers=True,policy="balanced"):
        self.path=Path(path)
        self.normalize_timers=normalize_timers
        self.policy=policy
        self.tracks={}
        self.gates={}

    def open(self,lang,tools):
        _check(lang)
        validate_tools(tools)
        if lang not in self.tracks:
            d=_read(lang,self.path)
            gate=d["gate"]
            gate["threshold"]=gate["cuts"][self.policy]
            router=Router(lang,_data=d)
            decoder,_,vocab=load_decoder(lang,_data=d)
            self.tracks[lang]=router,decoder,vocab
            self.gates[lang]=gate
        router,decoder,vocab=self.tracks[lang]
        tools=deepcopy(tools)
        session=Recognizer(None,tools,dict(lang=lang,method="verify"),None,decoder,vocab,
                           normalize_timers=self.normalize_timers,selector=Selector(router,tools,self.gates[lang]))
        session.resolve=resolve
        return session


if __name__=="__main__":
    print({lang:export(lang) for lang in ("en","ru")})
