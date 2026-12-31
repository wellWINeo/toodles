"""Generate the manuscript figures directly from the public logs, without inference."""
import csv
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "results"
E36 = json.loads((DATA / "exp36/review.json").read_text())
E37 = json.loads((DATA / "exp37/summary.json").read_text())
with (DATA / "exp37/margins.csv").open() as source:
    SCORES = list(csv.DictReader(source))


def save(name, lines):
    (HERE / f"{name}.tex").write_text("\n".join(lines) + "\n")


def outcomes():
    lines = []
    for arm, heading in (("original", "Original"), ("control", "Control"),
                         ("rival", "Partner removed"), ("aligned", "Position control"),
                         ("missing", "Target absent")):
        row = [heading]
        for lang in E37:
            summary = E37[lang]["totals"][arm]
            hit, reject = summary["hit"], summary["reject"]
            row.extend([hit if arm != "missing" else "--", reject, E37[lang]["n"] - hit - reject])
        lines.append(" & ".join(map(str, row)) + r" \\")
    save("outcomes", lines)


def effects():
    lines = [r"\begin{tikzpicture}[x=0.15cm,y=0.60cm,font=\sffamily\small]",
             r"\fill[pale] (-62,-.48) rectangle (38,1.48);"]
    for x in range(-40, 6, 10):
        lines.append(rf"\draw[linegray] ({x},-.43) -- ({x},3.45);")
        lines.append(rf"\node[below] at ({x},-.40) {{\footnotesize $ {x} $}};")
    lines.extend([r"\draw[ink,thin] (0,-.43) -- (0,3.43);",
                  r"\node[anchor=west] at (-62,4) {\bfseries Panel};",
                  r"\node at (-20,4) {\bfseries Change (percentage points)};",
                  r"\node[anchor=east] at (38,4) {\bfseries Estimate and 95\% interval};"])
    for y, version, lang in [(3, 36, "en"), (2, 36, "ru"), (1, 37, "en"), (0, 37, "ru")]:
        if version == 36:
            result = E36[lang]["paired"]["swap_other->swap_rival"]
            low, high = result["ci_pp"]
            color = "muted"
        else:
            result = E37[lang]["primary"]
            low, high = result["interval_pp"]
            color = "teal"
        mid = result["delta_pp"]
        lines.extend([
            rf"\node[anchor=west] at (-62,{y}) {{E{version} \enspace {lang.upper()}}};",
            rf"\draw[{color},line width=1.2pt] ({low},{y}) -- ({high},{y});",
            rf"\fill[{color}] ({mid},{y}) circle (2.65pt);",
            rf"\node[anchor=east] at (38,{y}) {{$ {mid:.2f}\quad [{low:.2f}, {high:+.2f}] $}};",
        ])
    save("effects", lines + [r"\end{tikzpicture}"])


def margins():
    lines = [r"\begin{tikzpicture}[x=0.36cm,y=0.36cm,font=\sffamily\footnotesize]"]
    for i, lang in enumerate(("en", "ru")):
        title = ("English", "Russian")[i]
        all_rows = [r for r in SCORES if r["language"] == lang]
        rows = [r for r in all_rows if r["control_unique_target"] == r["rival_unique_target"] == "1"]
        assert len(rows) == 365 and len(all_rows) == 432
        assert all(r["control_local"] == r["rival_local"] for r in rows)
        lines.extend([
            rf"\begin{{scope}}[shift={{({21*i},0)}}]",
            rf"\node at (0,9.3) {{\small\bfseries {title}}};",
            r"\fill[rust!6] (0,-8) rectangle (8,0);",
            r"\draw[linegray] (-8,-8) rectangle (8,8);",
            r"\draw[muted,dashed] (-8,-8) -- (8,8);",
            r"\draw[muted] (0,-8) -- (0,8) (-8,0) -- (8,0);",
            r"\node at (0,-10.65) {Control margin};",
            r"\node[rotate=90] at (-10.9,0) {Partner removed};",
        ])
        for t in range(-8, 9, 4):
            lines.append(rf"\node[below] at ({t},-8) {{$ {t} $}};")
            lines.append(rf"\node[left] at (-8,{t}) {{$ {t} $}};")
        points = []
        for r in rows:
            x, y = (float(r[k + "_top_margin"]) for k in ("control", "rival"))
            lost = r["control_exact"] == "1" and r["rival_exact"] == "0"
            assert max(abs(x), abs(y)) <= 8
            points.append((lost, x, y))
        assert sum(p[0] for p in points) == E37[lang]["primary"]["losses"]
        for lost, x, y in sorted(points):
            style, radius = ("rust", "1.45") if lost else ("teal!73", "0.95")
            lines.append(rf"\fill[{style}] ({x:.4f},{y:.4f}) circle ({radius}pt);")
        lines.append(r"\end{scope}")
        print(title, "median change", median(y-x for _, x, y in points),
              "down", sum(y < 0 <= x for _, x, y in points),
              "up", sum(x < 0 <= y for _, x, y in points))
    save("margins", lines + [r"\end{tikzpicture}"])


if __name__ == "__main__":
    outcomes()
    effects()
    margins()
