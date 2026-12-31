"""Compare factorized and joint dynamic argument decoders. No tool classifier."""
import argparse
from functools import partial
import hashlib
import json
import math
from pathlib import Path
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from .corpus5 import prepare
from .model3 import Dynamic
from .train3 import loss_fn

ROOT = Path(".local/exp5")


def train(root, lang, arch, seed, variant, width, prepared, steps):
    data, labels, prob, summary = prepared
    dest = root/f"{lang}-{arch}-{width}-{variant}-{seed}"
    dest.mkdir(exist_ok=True,parents=True)
    if (dest/"train.json").exists():
        prev=json.loads((dest/"train.json").read_text())
        if prev["steps"] != steps or prev["data"] != summary:
            raise ValueError(f"{dest} used a different budget or data")
        return
    mx.random.seed(seed)
    net = Dynamic(arch,width,argument_only=True)
    rate = .00055 * (256/width)**.5
    optimizer = optim.AdamW(optim.join_schedules([
        optim.linear_schedule(rate/20,rate,32),
        optim.cosine_decay(rate, max(steps-32,1),end=rate*.1)], [32]),
        betas=[.9,.95],weight_decay=.01,bias_correction=True)
    optimizer.init(net.trainable_parameters())
    state=[net.state,optimizer.state]
    mx.eval(state)
    grad=nn.value_and_grad(net,loss_fn)

    @partial(mx.compile,inputs=state,outputs=state)
    def step(banks,inputs,y):
        loss,g=grad(net,banks,inputs,y)
        g,norm=optim.clip_grad_norm(g,1.)
        optimizer.update(net,g)
        return loss,norm

    rng=np.random.default_rng(seed)
    batch=32
    order=rng.choice(len(labels),(steps,batch),p=prob)
    ids,cats,pos,op=data.inputs
    wordbank,descs,types=data.banks
    indices=mx.arange(batch,dtype=mx.int32)[:,None]
    losses=[]
    start=time.perf_counter()
    for i,ix in enumerate(order):
        # Only the current minibatch's 32 schemas enter the graph.
        chosen=cats[ix,0]
        x=wordbank[ids[ix]]
        # Simulate a weak alternative in part of the word posterior mass.
        if variant=="mix":
            mask=(ids[ix]>0)[:,:,None]
            mix=np.where(mask,rng.uniform(0,.15,mask.shape),0.).astype(np.float32)
            x=x*(1-mix)+wordbank[rng.integers(1,len(wordbank),ids[ix].shape)]*mix
        local_ids=np.arange(x.shape[0]*x.shape[1],dtype=np.int32).reshape(x.shape[:2])+1
        local_ids[ids[ix]==0]=0
        localbank=np.concatenate([wordbank[:1],x.reshape(-1,x.shape[-1])])
        banks=tuple(map(mx.array,(localbank,descs[chosen],types[chosen])))
        inputs=(mx.array(local_ids),indices,mx.array(pos[ix]),mx.array(op[ix]))
        loss,norm=step(banks,inputs,mx.array(labels[ix]))
        mx.eval(state,loss,norm)
        if not math.isfinite(loss.item()+norm.item()):
            raise ArithmeticError("Invalid gradients")
        losses.append(loss.item())
    seconds=time.perf_counter()-start
    net.save_weights(str(dest/"weights.safetensors"))
    report=dict(lang=lang,arch=arch,seed=seed,variant=variant,width=width,steps=steps,batch=batch,
                params=net.count(),train_s=seconds,data=summary,order=hashlib.sha256(order.tobytes()).hexdigest(),
                loss=[float(np.mean(losses[i:i+100])) for i in range(0,steps,100)])
    (dest/"train.json").write_text(json.dumps(report,indent=2)+"\n")
    print(dest.name,round(seconds,2),round(report["loss"][-1],4),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--steps",type=int,default=720)
    parser.add_argument("--seeds",type=int,nargs="+",default=[91,92])
    parser.add_argument("--widths",type=int,nargs="+",default=[256])
    parser.add_argument("--variants",nargs="+",choices=("base","augment","mix"),default=["mix"])
    args=parser.parse_args()
    for variant in args.variants:
        for lang in ("ru","en"):
            ready=prepare(lang,variant)
            for width in args.widths:
                for seed in args.seeds:
                    for arch in ("slots","hybrid"):
                        train(args.root,lang,arch,seed,variant,width,ready,args.steps)


if __name__=="__main__":
    main()
