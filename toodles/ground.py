"""Constrain field choices by explicit scalar evidence, independent of tool names."""
import re

from .values3 import candidates

ROOM = re.compile(r"\b(?:room|комнат|помещени)")
UNIT = re.compile(r"\b(минут|секунд|minute|second)")
PERCENT = re.compile(r"\b(?:процент|percent)")
POSITIVE = {"включи","вруби","активируй","зажги","включить","открой","открыть","подними",
            "on","enable","arm","open","raise","activate"}
NEGATIVE = {"выключи","выключить","отключи","отключить","погаси","закрой","закрыть","опусти",
            "off","disable","disarm","close","lower","deactivate"}
FIX = {"нет","точнее","лучше","погоди","ой","actually","rather","instead","no","sorry","wait","meant"}


def unit(text):
    match = UNIT.search(text)
    if not match:
        return None
    return 60 if match[1] in ("минут","minute") else 1


def resolve(words, lang, tool, result):
    if result["status"]=="no_call":
        return result
    args = result["arguments"].copy()
    spec = tool["parameters"]["properties"]
    choices = candidates(words,lang)
    rooms = [v for _,op,v in choices if op=="room"]
    numeric = [(i,v) for i,op,v in choices if op=="number"]
    switches = [s in POSITIVE for s in words if s in POSITIVE or s in NEGATIVE]
    if "light up" in " ".join(words):
        switches.insert(0,True)
    fields = [k for k,p in spec.items() if p["type"]=="integer"]
    for k,p in spec.items():
        desc = p["description"].lower()
        if p["type"]=="boolean" and sum(f["type"]=="boolean" for f in spec.values())==1:
            if switches:
                args[k]=switches[-1]
            elif re.search(r"включ|выключ|on or off|power|откры|закры|open or close",desc):
                args.pop(k,None)
        elif p["type"]=="string" and ROOM.search(desc):
            if rooms:
                args[k]=rooms[-1]
            else:
                args.pop(k,None)
    if fields:
        # Keep the original value's unit through a self-correction only.
        values=[]
        inherited=None
        for j,(i,v) in enumerate(numeric):
            end=numeric[j+1][0] if j+1<len(numeric) else len(words)
            text=" ".join(words[i:end])
            scale=unit(text)
            fix=j>0 and any(w in FIX for w in words[numeric[j-1][0]+1:i])
            if fix:
                scale=scale or inherited
                values.pop()
            values.append((v,scale,bool(PERCENT.search(text))))
            inherited=scale
        for k in fields:
            desc=spec[k]["description"].lower()
            scale=unit(desc)
            pct=bool(PERCENT.search(desc))
            if scale:
                matching=[(v*s,scale) for v,s,_ in values if s]
            elif pct:
                matching=[(v,1) for v,s,flag in values if flag or (not s and len(fields)==1)]
            else:
                matching=[(v,1) for v,s,flag in values if not s and not flag]
            if len(matching)==1:
                num,den=matching[0]
                if num%den or (pct and num>100):
                    args.pop(k,None)
                else:
                    args[k]=num//den
            elif not matching and (scale or pct or len(fields)==1):
                args.pop(k,None)
    return dict(status="call" if set(args)==set(spec) else "incomplete",
                tool=tool["name"], arguments=args)
