"""Rerun the compact model without loading MiniLM, its tokenizer or its example index."""
import json
from time import perf_counter

from benchmarks.ablation9 import filter_support
from benchmarks.compare8 import percentiles,save
from benchmarks.gate10 import (OUT,lexical_inputs,lexical_prior,order,read,routing_text,
                              support_file,winner,words)
from benchmarks.novel10 import cases
from toodles.duration6 import normalize_duration
from toodles.ground import resolve
from toodles.runtime import PACKAGE


def build(lang,data):
    model = read(OUT/f"gate-{lang}.json")
    compact = {"compact":model["models"]["compact"],"cut":model["limits"]["compact"]}
    path = OUT/f"compact-{lang}.json"
    save(path,compact)
    support,_ = filter_support(lang,data,read(support_file(10))[lang])
    support_bytes = len(json.dumps(support,ensure_ascii=False,separators=(",",":")).encode())
    sizes = {file:(PACKAGE/lang/file).stat().st_size for file in ("weights.safetensors","vocab.json","train.json")}
    sizes[path.name] = path.stat().st_size
    return read(path),support,sizes,support_bytes


class Compact:
    def __init__(self,lang,params):
        from toodles.evaluate5 import load_net
        self.decoder,meta = load_net(PACKAGE/lang)
        assert meta["lang"]==lang
        self.params,self.lang = params,lang

    def predict(self,text,tools,examples,calibrated=True):
        from toodles.typed4 import intent
        from toodles.evaluate5 import decode
        tokens = normalize_duration(words(text),self.lang)
        q = intent(routing_text(tokens,self.lang),self.lang)
        if q:
            x = lexical_inputs(q,self.lang,tools,examples)
            top = order(lexical_prior(x))
            ix, score = winner({"compact":(top,x[top])},"compact",self.params)
            if not calibrated or score>=self.params["cut"]:
                raw = decode(self.decoder,self.lang,[(tokens,tools,None)],[ix+1])[0]
                return resolve(tokens,self.lang,tools[ix],raw)
        return dict(status="no_call")


def run():
    report = {}
    for lang in ("ru","en"):
        data = cases(lang)
        model,support,files,extra = build(lang,data)
        net = Compact(lang,model)
        info = dict(files=files,bytes=sum(files.values()),support_bytes=extra)
        for version in ("cal","open"):
            expected = {r["id"]:r["prediction"] for r in read(OUT/f"{lang}-compact-{version}.json")}
            elapsed = []
            for row in data:
                bank = {t["name"]:support[t["name"]] for t in row["tools"]}
                start = perf_counter()
                actual = net.predict(row["text"],row["tools"],bank,version=="cal")
                elapsed.append((perf_counter()-start)*1000)
                if actual!=expected[row["id"]]:
                    raise ValueError(f"Different output {lang}, {row['id']}, {version}")
            info[version] = dict(matched=len(elapsed),p50_p95_ms=percentiles(elapsed))
        print(lang,info)
        report[lang] = info
    save(OUT/"compact.json",report)


if __name__=="__main__":
    run()
