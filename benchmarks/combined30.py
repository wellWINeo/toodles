"""Paired comparison on two new independent catalogs."""
from benchmarks.combined18 import combined
from benchmarks.compare8 import save
from benchmarks.dev30 import OUT


if __name__=="__main__":
    save(OUT/"combined.json",{l:combined(l,(30,31)) for l in ("en","ru")})
