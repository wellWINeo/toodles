"""Chronological summary of all sixteen new catalogs. Each version is used once per pair."""
from benchmarks.series30 import series
from benchmarks.dev34 import OUT
from benchmarks.compare8 import save


if __name__=="__main__":
    save(OUT/"series.json",{lang:series(lang,34) for lang in ("en","ru")})
