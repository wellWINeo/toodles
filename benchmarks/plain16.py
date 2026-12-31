"""Additional ablation using only pre-frozen out-of-fold cutoffs and zero post-penalties."""
from argparse import ArgumentParser
import numpy as np
from benchmarks import freeze16, pair16
from benchmarks.dev16 import OUT
from benchmarks.report9 import read
from benchmarks.run14 import config
from benchmarks.run11 import run, validate, display
from benchmarks.compare8 import save


class Unadjusted(pair16.Engine):
    def __init__(self,mode,cut):
        super().__init__(mode)
        self.cut=cut

    def open(self,lang,tools):
        session=super().open(lang,tools)
        session.selector.threshold=self.cut
        session.selector.model={**session.selector.model,"penalties":np.zeros(3)}
        return session


def compare(version):
    freeze16.verify()
    dst,src,_,_,_=config(version)
    summary={}
    for lang in ("en","ru"):
        summary[lang]={}
        rows=src.cases(lang)
        trials=read(OUT/f"dev-{lang}.json")["trials"]
        # The cutoff with all three corrections disabled was logged before
        # opening either test. No ranking from a test affects this choice.
        for mode,tag in (("binary","full-binary"),("fixed","full-fixed"),
                         ("explicit","full-explicit"),("strict","expanded")):
            cut=trials[tag]["no_penalties"]["cut"]
            engine=Unadjusted(mode,cut)
            trial=run(engine,lang,rows,"base")
            validate(lang,rows,trial)
            trial["cut"]=cut
            save(dst.OUT/f"{lang}-plain-{mode}.json",trial)
            summary[lang][mode]=trial["summary"]
            display(lang,mode,trial["summary"])
    save(dst.OUT/"plain.json",summary)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--version",type=int,choices=(16,17),default=16)
    compare(parser.parse_args().version)

