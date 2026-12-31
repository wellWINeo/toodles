"""Recheck both languages and retained ASR transcripts at the frozen operating point."""
from benchmarks import freeze34, pair34, pair32, pair30, speech28
from benchmarks.compare8 import save
from benchmarks.dev34 import OUT


def evaluate():
    freeze34.verify()
    return speech28.evaluate({**speech28.MODELS,"30":pair30.Engine,"32":pair32.Engine,"34":pair34.Engine},OUT,"34")


if __name__=="__main__":
    save(OUT/"speech.json",evaluate())
