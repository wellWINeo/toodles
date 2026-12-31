"""Audit lexical overlap against all actual compact routing data and prefixes."""
from benchmarks import novel11,novel12
from benchmarks.train11 import rows, contrasts, prefixes
from benchmarks.report9 import read
from benchmarks.compare8 import save
from toodles.compact11 import DEFAULT
from toodles.data import words
from pathlib import Path
from itertools import chain


def audit(lang, extra=()):
    cfg = read(DEFAULT/lang/"router.json")
    known = list(chain(rows(lang,cfg),contrasts(lang,cfg),prefixes(lang)))
    report={}
    for version,source in ((11,novel11),(12,novel12),*extra):
        texts = {tuple(words(q)) for q,*_ in known}
        names = {t["name"] for _,tools,*_ in known for t in tools}
        descriptions = {tuple(words(t["description"])) for _,tools,*_ in known for t in tools}
        bank = source.catalog(lang)
        data = source.cases(lang)
        stats = dict(rows_checked=len(known),name_overlap=sum(t["name"] in names for t in bank),
                     description_overlap=sum(tuple(words(t["description"])) in descriptions for t in bank),
                     text_overlap=sum(tuple(words(r["text"])) in texts for r in data))
        report[version]=stats
        print(lang,version,stats)
        known.extend((r["text"],r["tools"],-1,"verify") for r in data)
    return report


if __name__=="__main__":
    save(Path("results/exp12/overlap.json"),{lang:audit(lang) for lang in ("en","ru")})
