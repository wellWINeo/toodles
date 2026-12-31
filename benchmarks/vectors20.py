"""One-time sparse distillation of word neighbours. No test corpus is used."""
from pathlib import Path
import json,re,lzma
import numpy as np
from benchmarks.dev20 import CACHE
from toodles.compact11 import DEFAULT

ROOT=Path("results/models/relation20")


def vocabulary(lang):
    stock=json.loads(Path(".local/e5/tokenizer.json").read_text())["model"]["vocab"]
    seed=json.loads((DEFAULT/lang/"router.json").read_text())["vocab"]
    pattern=r"[a-z]{3,}" if lang=="en" else r"[а-я]{3,}"
    stock=[s[1:].replace("ё","е") for s,_ in stock if s.startswith("▁")]
    v=list(dict.fromkeys(w for w in seed+stock if re.fullmatch(pattern,w)))
    return sorted(v[:22500])


def encode(lang,teacher):
    vocab=vocabulary(lang)
    print("vocabulary",lang,len(vocab),flush=True)
    x=np.stack([r[0] for r in teacher.encode(["query: "+w for w in vocab])])
    x-=x.mean(0)
    x/=np.maximum(1e-8,np.linalg.norm(x,axis=1,keepdims=True))
    np.save(CACHE/f"teacher-{lang}.npy",x)
    print("embedded",lang,flush=True)


def compress(lang):
    v=vocabulary(lang)
    z=np.load(CACHE/f"teacher-{lang}.npy")
    assert len(v)==len(z)
    neighbours=[]
    for j in range(0,len(z),256):
        mat=z[j:j+256]@z.T
        idx=np.argpartition(-mat,9,axis=1)[:,:9]
        for i,col in enumerate(idx):
            neighbours.append(sorted([(round(float(mat[i,p])*100),int(p)) for p in col if p!=i+j],reverse=True)[:8])
    for w in ("repair","sitting","sell","raise","cool","turn","answer","speed","высота","открыть","включить","купить","цвет","метров","увеличить"):
        if w in v:
            print(w,[(s,v[i]) for s,i in neighbours[v.index(w)][:5]],flush=True)
    np.save(CACHE/f"links-{lang}.npy",np.array(neighbours,dtype=np.int32))


def export(lang):
    v=vocabulary(lang)
    pairs=np.load(CACHE/f"links-{lang}.npy")
    edges={}
    for i,ns in enumerate(pairs):
        for rank,(s,j) in enumerate(ns):
            if rank<3 and s>=46:
                edges[min(i,int(j)),max(i,int(j))]=int(s)
    keep=sorted(set(j for pair in edges for j in pair))
    ids={orig:i for i,orig in enumerate(keep)}
    voc="\n".join(v[i] for i in keep).encode()
    cols=np.array([(ids[a],ids[b],w) for (a,b),w in sorted(edges.items())],dtype="<u2").T
    body=len(voc).to_bytes(4,"little")+voc+cols.tobytes()
    content=lzma.compress(body,preset=6)
    ROOT.mkdir(exist_ok=True,parents=True)
    (ROOT/f"{lang}.xz").write_bytes(content)
    print(lang,len(keep),len(edges),len(content),flush=True)


if __name__=="__main__":
    from toodles.semantic4 import Semantic
    CACHE.mkdir(exist_ok=True,parents=True)
    teacher=Semantic(Path(".local/e5"))
    for lang in ("en","ru"):
        encode(lang,teacher)
        compress(lang)
        export(lang)

