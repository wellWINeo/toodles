"""Recheck both languages and retained ASR transcripts at the frozen operating point."""
from benchmarks import freeze32, pair32, pair30, speech28
from benchmarks.compare8 import save
from benchmarks.dev32 import OUT


def evaluate():
    freeze32.verify()
    return speech28.evaluate({**speech28.MODELS,"30":pair30.Engine,"32":pair32.Engine},OUT,"32")


if __name__=="__main__":
    save(OUT/"speech.json",evaluate())
