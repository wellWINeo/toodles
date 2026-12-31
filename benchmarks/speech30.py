"""Recheck both languages and retained ASR transcripts at the frozen operating point."""
from benchmarks import freeze30, pair30, speech28
from benchmarks.compare8 import save
from benchmarks.dev30 import OUT


def evaluate():
    freeze30.verify()
    return speech28.evaluate({**speech28.MODELS,"30":pair30.Engine},OUT,"30")


if __name__=="__main__":
    save(OUT/"speech.json",evaluate())
