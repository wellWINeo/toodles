"""Run both held-out catalogs without any refitting."""
from argparse import ArgumentParser
from benchmarks.run14 import evaluate,summarize


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--version",type=int,choices=(28,29))
    parser.add_argument("--summary-only",action="store_true")
    args=parser.parse_args()
    for version in ([args.version] if args.version else [28,29]):
        if not args.summary_only:
            evaluate(version)
        summarize(version)
