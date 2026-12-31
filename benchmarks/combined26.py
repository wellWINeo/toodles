"""Paired comparison on two new independent catalogs."""
from benchmarks.combined18 import combined
from benchmarks.compare8 import save
from benchmarks.dev26 import OUT


if __name__=="__main__":
    save(OUT/"combined.json",{l:combined(l,(26,27)) for l in ("en","ru")})
