"""Generate action/object contrasts, fit the pooled router and choose cuts on old catalogs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

import numpy as np

from benchmarks.compare8 import save
from benchmarks.vectors11 import CACHE
from toodles.compact11 import Lexicon, Menu, DEFAULT, recurrent
from toodles.data import words
from toodles.duration6 import normalize_duration
from toodles.runtime import routing_text

OUT = Path("results/exp11")
WIDTH = 48
SEED = 3511


def compositional(lang,lex,n=3100):
    """Stress tests of matching operations, not a corpus of natural sentences."""
    rng = random.Random(SEED)
    verbs,objects = lex["+"],lex["="]
    extra = ("active current selected main new first stored named default application".split()
             if lang=="en" else "текущий активный выбранный основной новый первый нужный данный обычный рабочий".split())
    other = ("option mode entry item object setting record element".split()
             if lang=="en" else "режим значение элемент вариант объект параметр запись пункт".split())
    fillers = (["", "", "i want to", "i need you to", "please", "go ahead and", "try to", "now", "let us"]
               if lang=="en" else ["", "", "пожалуйста", "хочу", "мне надо", "можешь", "нужно", "попробуй", "давай"])
    names = ("summer cobalt compass rainbow raven rose alice".split()
             if lang=="en" else "лето кобальт компас радуга ворон роза алиса".split())

    def form(group):
        return rng.choice(group).replace("_"," ")

    def schema(i,j,f):
        v,o = verbs[i][0],objects[j][0]
        desc = " ".join([v,rng.choice(extra) if rng.random()<.42 else "",
                         rng.choice(other) if rng.random()<.32 else "",o])
        if rng.random()<.15:
            desc += " "+rng.choice(other)
        props = {}
        if f in (1,3):
            props["num"] = dict(type="integer",description="number" if lang=="en" else "номер")
        if f in (2,3):
            props["label"] = dict(type="string",description="name" if lang=="en" else "название")
        return dict(name=f"f{i}_{j}" if rng.random()<.28 else f"{v}_{o}",description=desc.replace("_"," "),
                    parameters=dict(type="object",required=list(props),properties=props))

    for _ in range(n):
        i,l,m = rng.sample(range(len(verbs)),3)
        j,p,r = rng.sample(range(len(objects)),3)
        f = rng.choice([0,0,1,1,2,2,3])
        v,o = form(verbs[i]),form(objects[j])
        if rng.random()<.17:
            v = rng.choice(["",rng.choice(other)])
        elif rng.random()<.11:
            o = rng.choice(other)
        values = []
        if f in (2,3):
            values.append(rng.choice(names))
        if f in (1,3):
            values.append(str(rng.randint(2,89)))
        near = rng.random()<.15
        if near:
            if rng.random()<.45:
                values.append(str(rng.randint(1,72)))
            else:
                v = form(verbs[m])
        fields = [v,o,*values]
        if rng.random()<.48:
            fields.insert(rng.randrange(1,len(fields)+1),rng.choice(extra+other))
        if rng.random()<.4:
            rng.shuffle(fields)
        query = " ".join([rng.choice(fillers),*fields])
        bank = [(i,j,f), (i^1,j,f), (i,p,f), (l,j,f), (m,r,rng.randrange(4)), (l,p,rng.randrange(4))]
        yield query, [schema(*args) for args in bank], -1 if near else 0, "compose"


def rows(lang,spec):
    from toodles.corpus5 import training
    from benchmarks import novel8,novel10
    rng = random.Random(SEED)
    mix,_ = training(lang,extra=False)
    for k,samples in mix.items():
        subset = samples if k=="natural" else rng.sample(samples,1200)
        for c in subset:
            label = c.labels[-1].get("tool")
            tools = list(c.tools)
            if len(tools)>10:
                first = [t for t in tools if t["name"]==label]
                tools = first+rng.sample([t for t in tools if t["name"]!=label],10-len(first))
            ix = next((i for i,t in enumerate(tools) if t["name"]==label),-1)
            yield c.text,tools,ix,k
    yield from compositional(lang,spec["lex"])
    for dataset,k in ((novel8,"dev8"),(novel10,"dev10")):
        for r in dataset.cases(lang):
            ix = next((i for i,t in enumerate(r["tools"]) if t["name"]==r["expected"].get("tool")),-1)
            yield r["text"],r["tools"],ix,k


def contrasts(lang, spec):
    """Local changes to a supported query with its original tools left in place."""
    rng = random.Random(9481)
    en = lang=="en"
    all_words = ("all every both each".split() if en else "все всех обе каждый".split())
    question = ("is when how are has which".split() if en else "когда как какой где сколько".split())
    times = (["tomorrow","later","tonight","after work"] if en else ["завтра","вечером","потом","через час"])
    for query,menu,label,_ in compositional(lang,spec["lex"],2400):
        if label<0:
            continue
        variant = rng.randrange(6)
        if variant==0:
            query = rng.choice(all_words)+" "+query
        elif variant==1:
            query = rng.choice(question)+" "+query
        elif variant==2:
            query += " "+rng.choice(times)
        elif variant==3:
            query = rng.choice(spec["lex"]["+"])[0].replace("_"," ")+" "+query
        else:
            # Keep a common qualifier across the menu to create plausible
            # partial matches despite incompatible actions or objects.
            qualifier = rng.choice(spec["lex"]["="])[0]
            query += " "+qualifier
            for item in menu[:4]:
                item["description"] += " "+qualifier
            if variant==4:
                menu.pop(label)
            else:
                yield query,menu,label,"qualifier"
                continue
        yield query,menu,-1,"contrast"


def prefixes(lang):
    from toodles.corpus5 import training
    rng = random.Random(SEED)
    mix,blocked = training(lang,extra=False)
    from toodles.corpus5 import key
    for c in rng.sample(mix["synthetic"],2200):
        for i in (0,1):
            gold = c.labels[i]
            if gold["status"]!="incomplete":
                continue
            query = " ".join(c.chunks[:i+1])
            if key(query) in blocked:
                continue
            tools = [t for t in c.tools if t["name"]!=gold["tool"]]
            target = next(t for t in c.tools if t["name"]==gold["tool"])
            yield query,[target]+rng.sample(tools,min(9,len(tools))),0,"prefix"


def features(lang,without=False,extra=False,prefix=False):
    from toodles.typed4 import intent
    spec = json.loads((CACHE/f"{lang}.json").read_text())
    with np.load(CACHE/f"{lang}.npz") as f:
        codes = f["codes"]
    bank = Lexicon(spec,codes if not without else np.zeros_like(codes))
    x,mask,y,group,texts = [],[],[],[],[]
    source = prefixes(lang) if prefix else contrasts(lang,spec) if extra else rows(lang,spec)
    for text,tools,ix,k in source:
        q = intent(routing_text(normalize_duration(words(text),lang),lang),lang)
        if not q and not k.startswith("dev"):
            continue
        feat = Menu(bank,tools).features(q)
        x.append(np.pad(feat,((0,10-len(tools)),(0,0))))
        mask.append((np.arange(10)<len(tools))&bool(q))
        y.append(ix)
        group.append(k)
        texts.append(" ".join(words(text)))
    name = "prefix" if prefix else "extra" if extra else "lex" if without else "full"
    np.savez(CACHE/f"{lang}-{name}.npz",x=x,mask=mask,y=y,group=group,texts=texts)
    print(lang,name,Counter(group),flush=True)


def fit(x,mask,y,depth,steps=650):
    import mlx.core as mx
    import mlx.optimizers as optim
    from functools import partial
    rng = np.random.default_rng(SEED)
    def rand(*shape):
        return mx.array(rng.standard_normal(shape).astype(np.float32)/np.sqrt(np.float32(shape[0])))
    w = dict(embed=rand(x.shape[-1],WIDTH),bias=mx.zeros(WIDTH),self=rand(WIDTH,WIDTH),
             menu=rand(WIDTH,WIDTH),output=rand(WIDTH,1),offset=mx.zeros(1))
    optimizer = optim.AdamW(optim.cosine_decay(.004,steps,end=.00045),weight_decay=.008)
    optimizer.init(w)
    def loss(w,inputs,valid,targets):
        state = inputs@w["embed"]+w["bias"]
        h = mx.tanh(state)
        for _ in range(depth-1):
            pool = mx.max(mx.where(valid[:,:,None],h,-1.),axis=1,keepdims=True)
            h = mx.tanh(state+h@w["self"]+pool@w["menu"])
        scores = (h@w["output"])[...,0]+w["offset"]
        logits = mx.concatenate([mx.zeros((len(inputs),1)),mx.where(valid,scores,-1e4)],axis=1)
        return mx.mean(mx.logsumexp(logits,axis=1)-mx.take_along_axis(logits,targets[:,None]+1,axis=1)[:,0])
    grad = mx.value_and_grad(loss)
    state = [optimizer.state]
    @partial(mx.compile,inputs=state,outputs=state)
    def update(params,inputs,valid,targets):
        val,g = grad(params,inputs,valid,targets)
        return optimizer.apply_gradients(g,params),val
    values=[]
    for _ in range(steps):
        idx = rng.integers(len(y),size=128)
        active = mask[idx].copy()
        label = y[idx].copy()
        drop = (label>=0)&(active.sum(1)>1)&(rng.random(len(idx))<.32)
        active[drop,label[drop]]=False
        label[drop]=-1
        w,val = update(w,mx.array(x[idx]),mx.array(active),mx.array(label,dtype=mx.int32))
        mx.eval(w,val,optimizer.state)
        values.append(val.item())
    return {k:np.asarray(v).astype(np.float16).astype(np.float32) for k,v in w.items()},float(np.mean(values[-50:]))


def frontier(scores,y):
    # Relative to the constant NO_CALL logit. Ties are always declined.
    possible = np.max(scores,axis=1)
    best = scores.argmax(1)
    possible[np.sum(scores==possible[:,None],axis=1)>1] = -np.inf
    def at(cut):
        pos = (possible>=cut)
        return dict(cut=float(cut),picked=int((pos&(best==y)).sum()),
                    wrong=int((pos&(y>=0)&(best!=y)).sum()),false=int((pos&(y<0)).sum()))
    neg = np.sort(possible[y<0])[::-1]
    result = dict(open=at(-1000),zero=at(0.))
    for k,rate in (("low",.05),("mid",.15),("high",.25)):
        result[k] = at(np.nextafter(neg[int(len(neg)*rate)],np.float32(np.inf)))
    return result


def trial(lang,name,depth):
    names = {"plus":("full","extra"),"live":("full","extra","prefix")}.get(name,(name,))
    slices = []
    for source in names:
        with np.load(CACHE/f"{lang}-{source}.npz") as ds:
            slices.append([ds[k] for k in ("x","mask","y","group")])
    x,mask,y,group = (np.concatenate(a) for a in zip(*slices))
    dev = np.isin(group,["dev8","dev10"])
    weights,loss = fit(x[~dev],mask[~dev],y[~dev],depth)
    scores = np.full(y[dev].shape+(10,),-np.inf,dtype=np.float32)
    for i,(features,valid) in enumerate(zip(x[dev],mask[dev])):
        if valid.any():
            scores[i,valid] = recurrent(features[valid],weights,depth)
    stats = frontier(scores,y[dev])
    print(lang,name,depth,loss,stats,flush=True)
    tag = f"{lang}-{name}-{depth}"
    np.savez(CACHE/f"{tag}-fit.npz",**weights)
    save(CACHE/f"{tag}-fit.json",dict(stats=stats,loss=loss,depth=depth,name=name,
                                     rows=Counter(group.tolist())))
    return stats


def export(lang,tag,policy):
    path = DEFAULT/lang
    path.mkdir(parents=True,exist_ok=True)
    meta = json.loads((CACHE/f"{lang}-{tag}-fit.json").read_text())
    cfg = json.loads((CACHE/f"{lang}.json").read_text())
    cfg.update(depth=meta["depth"],threshold=meta["stats"][policy]["cut"],policy=policy,
               cuts={k:r["cut"] for k,r in meta["stats"].items()})
    with np.load(CACHE/f"{lang}.npz") as f:
        codes = f["codes"]
    if meta["name"]=="lex":
        codes = np.zeros((0,1),dtype=np.uint8)
        cfg["vocab"]=[]
    draft = json.loads((CACHE/f"{lang}-live-3-fit.json").read_text())
    cfg.update(draft_depth=3,draft_cut=draft["stats"]["mid"]["cut"])
    with np.load(CACHE/f"{lang}-live-3-fit.npz") as f:
        early = {"early_"+k:f[k].astype(np.float16) for k in f.files}
    with np.load(CACHE/f"{lang}-{tag}-fit.npz") as f:
        np.savez(path/"router.npz",codes=codes,**early,**{k:f[k].astype(np.float16) for k in f.files})
    (path/"router.json").write_text(json.dumps(cfg,ensure_ascii=False,separators=(",",":"))+"\n")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=["features","fit","export"])
    p.add_argument("--langs",nargs="+",default=["en","ru"])
    p.add_argument("--name",default="full",choices=["full","lex","plus","live"])
    p.add_argument("--depths",type=int,nargs="+",default=[1,3,5])
    p.add_argument("--policy",default="mid")
    args = p.parse_args()
    for lang in args.langs:
        if args.stage=="features":
            features(lang,args.name=="lex",args.name=="plus",args.name=="live")
        elif args.stage=="fit":
            for depth in args.depths:
                trial(lang,args.name,depth)
        else:
            export(lang,f"{args.name}-{args.depths[0]}",args.policy)
