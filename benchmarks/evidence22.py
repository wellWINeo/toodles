"""Verify modality, agreement and evidence for a candidate."""
from functools import lru_cache
import re
import numpy as np
from benchmarks.alignment20 import WANTED,CHANGED,SWITCH


def pattern(s):
    return re.compile(r"\b(?:"+s+r")\b")


KINDS=tuple(map(pattern,[
    r"can|may|allow\w*|disallow\w*|grant\w*|permit\w*|permissions?|access|block\w*|deny|forbid\w*|restrict\w*|доступ\w*|разреш\w*|запре\w*|прав[оа]|позвол\w*|огранич\w*",
    r"when|what|where|why|which|who|whose|how|are there|is there|have i|does|do i|can i|whether|сколько|где|когда|что|как\w*|кто|ли|чей|почему|зачем|котор\w*",
    r"start\w*|launch\w*|begin\w*|run|initiat\w*|create\w*|add\w*|open\w*|нача\w*|начни|запус\w*|созда\w*|добав\w*|откр\w*",
    r"finish\w*|end|stop\w*|cancel\w*|abort\w*|terminate\w*|delete\w*|remov\w*|close\w*|drop|остан\w*|закон\w*|отмен\w*|удал\w*|убр\w*|убер\w*|сним\w*|закр\w*|заверш\w*",
    r"every|always|auto\w*|daily|weekly|repeat\w*|whenever|each|regular\w*|ежедн\w*|всегда|кажд\w*|автомат\w*|постоянн\w*",
    r"remind\w*|notify|alert\w*|warn\w*|alarm\w*|уведом\w*|напом\w*|оповещ\w*|предупред\w*|разбуд\w*|будиль\w*",
    r"later|tomorrow|at \d+|after|until|schedule\w*|next week|завтра|через|позже|в \d+|заплан\w*|расписани\w*|после",
    r"all|everyone|everything|each|every|entire|both|whole|multiple|several|все\w*|оба|обе|целиком|нескольк\w*",
    r"less|more|increase\w*|decrease\w*|raise\w*|reduce\w*|lower\w*|up by|down by|add \d+|уменьш\w*|увелич\w*|повы\w*|убав\w*|прибав\w*|больше|меньше|прибли\w*",
    r"for (?:only |just )?(?:an?|\d+) (?:second|minute|hour|day)\w*|temporar\w*|permanent\w*|forever|навсегда|временн\w*|на (?:один |\d+ )?(?:минут|час|день|сутки)\w*",
    r"send\w*|deliver\w*|forward\w*|share\w*|publish\w*|отправ\w*|достав\w*|подел\w*|опубли\w*|перешл\w*|пересла\w*|пришл\w*",
    r"resume\w*|continue\w*|proceed\w*|unpause\w*|carry on|продолж\w*|возобнов\w*",
    r"pause\w*|suspend\w*|on hold|break|пауз\w*|приостанов\w*|перерыв\w*",
]))+(WANTED,CHANGED,SWITCH)
ABORT=pattern(r"(?:actually|wait|no) (?:please |let s |i ll |i will )?(?:keep|do it|do that|let|some other|skip|cancel|later|another|forget|figure)|not now|maybe later|never ?mind|take that back|no let s|another time|нет (?:давай|лучше|потом|продолж\w*|подожд\w*|остав\w*|отмен\w*|просто|не|сам\w*|стой|хватит)|передумал\w*|ладно (?:не|забудь)|как нибудь потом|в другой раз|отбой|ой нет|хотя нет|забудь|оставь как")


@lru_cache(maxsize=65536)
def signature(text):
    return tuple(bool(x.search(text)) for x in KINDS)


def qualifiers(text,tools):
    a=signature(text)
    out=[]
    for t in tools:
        props=list(t["parameters"]["properties"].values())
        b=signature(t["description"].casefold()+" "+" ".join(sorted(f["description"].casefold() for f in props)))
        switch=any(f["type"]=="boolean" for f in props)
        miss=[a[1] and (switch or b[14]) and not b[13],switch and b[0] and not (a[0] or a[15] or a[3]),
              a[8] and b[14] and not b[8],a[11] and b[12] and not b[11],
              a[2] and b[3] and not b[2] and not a[3],a[5] and not b[5],a[9] and not b[9],
              a[10] and not b[10] and not b[0],a[6] and not b[6] and not b[13],
              a[13] and not b[13] and not a[0] and b[0]]
        out.append([sum(miss),*miss,sum(x and not y for x,y in zip(a,b)),sum(x and y for x,y in zip(a,b)),
                    *[x and not y for x,y in zip(a,b)],*a,*b])
    return np.array(out,np.float32)


def gap(z):
    if z.shape[-1]==1:
        return np.zeros_like(z)
    p=np.partition(z,-2,axis=-1)
    return z-np.where(z==p[...,[-1]],p[...,[-2]],p[...,[-1]])


def inputs(past,values,single,x,near,legacy,flags):
    avg=.7*values+.3*past
    parts=[]
    for v in (past,values,single,avg):
        g=gap(v)
        parts.extend([v,g,g>=0,v>=0,v-g])
    for a,b in ((past,values),(single,values),(single,past)):
        parts.extend([a-b,abs(a-b),np.minimum(a,b),np.maximum(a,b),(a>=0)&(b>=0)])
    roles=x[...,276:]
    parts.extend([near[...,12]*(past-values),near[...,0]*(values-single),x[...,183]+x[...,211],
                  x[...,227]+x[...,257],roles[...,8]+roles[...,42],roles[...,7]-roles[...,41]])
    return np.concatenate([np.stack(parts,axis=-1),flags,near,legacy,x],axis=-1).astype(np.float32)

