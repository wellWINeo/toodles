"""Build the offline comparison page with python -m benchmarks.explore14 --version 14."""
from argparse import ArgumentParser
from importlib import import_module
import json
from pathlib import Path

from benchmarks.compare8 import metrics, percentiles
from benchmarks.report9 import both_correct, read
from benchmarks.report12 import check, validate, verdict
from benchmarks.tact10 import fingerprint


def labels(version, lang, stats):
    if version in (34, 35):
        out = dict(strict="Compact 34 · strict", baseline="Compact 15 · strict", prev="Compact 32 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(old="34 · прежние баллы", plain="34 · отбор конкурентов",
                   mined="34 · усиление трудных ошибок", matched="34 · контрастивный штраф",
                   roles="34 · только новые признаки", target="34 · без конкурентов",
                   positive="34 · только прежние признаки", nofloor="34 · без поправки на изоляцию",
                   disabled="34 · без проверки действия", samecut="34 · усиление при том же пороге",
                   oldslots="34 · прежние аргументы")
        for arm in ("pool", "cautious", "robust", "balanced", "raw"):
            out[arm] = f"34 · {arm}"
        return out
    if version in (32, 33):
        out = dict(strict="Compact 32 · strict", baseline="Compact 15 · strict", prev="Compact 30 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(old="32 · прежние баллы", plain="32 · обычное обучение",
                   mined="32 · трудные ошибки", matched="32 · контрастивный штраф",
                   focus="32 · часть признаков", binary="32 · знак оценки",
                   disabled="32 · без проверки действия", samecut="32 · обычное обучение при том же пороге",
                   oldslots="32 · прежние аргументы")
        for arm in ("pool", "cautious", "robust", "balanced", "raw"):
            out[arm] = f"32 · {arm}"
        return out
    if version in (30, 31):
        out = dict(strict="Compact 30 · strict", baseline="Compact 15 · strict", prev="Compact 28 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(fixed="30 · только полные меню", nested="30 · разные меню",
                   hard="30 · трудные ошибки", scope="30 · смежные действия",
                   sparse="30 · равные веса", nofilter="30 · без новых правил",
                   without="30 · без поправки на размер", retain="30 · с нижней границей")
        for arm in ("pool", "cautious", "robust", "latest", "raw"):
            out[arm] = f"30 · {arm}"
        return out
    if version in (28, 29):
        out = dict(strict="Compact 28 · strict", baseline="Compact 15 · strict", prev="Compact 26 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(topic="28 · поддержка действия", paired="28 · сравнение команд",
                   selective="28 · меньше признаков", context="28 · контекст",
                   mixed="28 · контекст и пары", raw26="28 · перенастройка 26",
                   noexpert="28 · без проверки действия", nofloor="28 · без нижней границы")
        for arm in ("pool", "cautious", "balanced", "latest", "raw"):
            out[arm] = f"28 · {arm}"
        return out
    if version in (26, 27):
        out = dict(strict="Compact 26 · strict", baseline="Compact 15 · strict", prev="Compact 24 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(local="26 · независимая оценка", plain="26 · без отбора в проверке", hard="26 · трудные",
                   random="26 · случайные", close="26 · смежные действия", reject="26 · только отказы",
                   noaux="26 · проверка без естественных запросов", properties="26 · свойства",
                   nofacets="26 · без штрафа за противоречия")
        for arm in ("pool", "cautious", "robust", "latest", "raw"):
            out[arm] = f"26 · {arm}"
        return out
    if version in (24, 25):
        out = dict(strict="Compact 24 · strict", baseline="Compact 15 · strict", prev="Compact 22 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(uncoupled="24 · без новых отличий", direct="24 · сравнение свойств",
                   scope="24 · смежные действия", presence="24 · скрытая цель", recent="24 · недавние данные",
                   lean="24 · меньше признаков", nofacets="24 · без штрафа за противоречия")
        for arm in ("pool", "cautious", "robust", "latest", "raw"):
            out[arm] = f"24 · {arm}"
        return out
    if version in (22, 23):
        out = dict(strict="Compact 22 · strict", baseline="Compact 15 · strict", prev="Compact 20 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(blend="22 · линейное смешивание", scores="22 · согласие оценок",
                   intent="22 · тип запроса", verify="22 · отличия схем", full="22 · все признаки",
                   focus="22 · сложные примеры", average="22 · среднее пяти")
        for arm in ("pool", "cautious", "robust", "broad", "raw"):
            out[arm] = f"22 · {arm}"
        return out
    if version in (20, 21):
        out = dict(strict="Compact 20 · strict", baseline="Compact 15 · strict", prev="Compact 18 · strict")
        if lang == "en":
            out["TACT"] = "TACT"
        out.update(plain="20 · независимая оценка", paired="20 · обучение на парах",
                   relative="20 · сравнение описаний", drop="20 · смена конкурента",
                   nopair="20 · смена без пар")
        for arm in ("pool", "cautious", "robust", "recent", "raw"):
            out[arm] = f"20 · {arm}"
        return out
    if version >= 18:
        mode = "отказы" if lang == "en" else "два конкурента"
        labels18 = dict(strict=f"Compact 18 · strict · {mode}", baseline="Compact 15 · strict",
                        prev="Compact 16 · strict")
        if lang == "en":
            labels18["TACT"] = "TACT"
        labels18.update(base="18 · без отбора", random="18 · случайный", random2="18 · два случайных",
                        randomneg="18 · случайный при отказе", top1="18 · один трудный",
                        top2="18 · два трудных", light="18 · малый вес", strong="18 · большой вес",
                        reject="18 · трудный при отказе", raw="18 · без сдвига порога")
        for arm in ("pool", "cautious", "robust", "recall"):
            labels18[arm] = f"18 · {arm}"
        return labels18
    version = min(version, 16)
    result = {"strict": f"Compact {version} · strict", "baseline": "Compact 12.1"}
    if "prev" in stats:
        result["prev"] = f"Compact {version - 1} · strict"
    if lang == "en":
        result["TACT"] = "TACT"
    for arm in ("cautious", "robust", "recall"):
        result[arm] = f"Compact {version} · {arm}"
    if "pool" in stats:
        result["pool"] = f"Compact {version} · pool"
    if "binary" in stats:
        result.update(raw="16 · без сдвига порога", binary="16 · бинарная оценка",
                      fixed="16 · фиксированный отказ", explicit="16 · обучаемый отказ",
                      noaux="16 · без естественных примеров")
    result["threshold"] = "Compact 12.1 · threshold"
    return result


def build(version, lang):
    """Check all saved decisions and metrics, then join predictions by case ID."""
    module = import_module(f"benchmarks.novel{version}")
    folder = Path(f"results/exp{version}")
    summary = read(folder / "summary.json")[lang]
    cases = module.cases(lang)
    truth = {row["id"]: row for row in cases}
    digest = fingerprint(cases)
    check(len(cases) == len(truth) and summary["input_hash"] == digest, lang)
    catalog = {t["name"]: t for t in module.catalog(lang)}
    arms = labels(version, lang, summary["stats"])
    check(summary["primary"] == "strict" and arms.keys() == summary["stats"].keys(), lang)
    groups = {r["group"] for r in cases}
    check(groups == {"call", "missing", "near", "cancel", "negated"}, lang)
    runs, stats = {}, {}
    for key in arms:
        path = folder / ("tact-en.json" if key == "TACT" else f"{lang}-{key}.json")
        # Individual runs can include binding times or omit the group breakdown.
        # Independently check the shared summary.json against the same rows.
        entries, _ = validate(path, truth, digest, None)
        runs[key] = entries
        rows = list(entries.values())
        stats[key] = dict(
            **metrics(rows), both=both_correct(rows),
            query_ms=percentiles([r["ms"] for r in rows]),
            groups={g: metrics([r for r in rows if r["group"] == g]) for g in sorted(groups)},
        )
        check(all(summary["stats"][key][k] == v for k, v in stats[key].items()),
              f"{path} / summary.json")

    # Canonical JSON keeps true distinct from 1 when comparing raw responses.
    pool, answers, rows = {}, [], []
    for case in cases:
        row = {k: case[k] for k in ("id", "group", "target", "text", "expected")}
        row["menu"] = [t["name"] for t in case["tools"]]
        check([catalog[n] for n in row["menu"]] == case["tools"], row["id"])
        row["pred"] = {}
        for arm, run in runs.items():
            entry = run[case["id"]]
            answer = entry["prediction"]
            encoded = json.dumps(answer, ensure_ascii=False, sort_keys=True, allow_nan=False)
            if encoded not in pool:
                pool[encoded] = len(answers)
                answers.append(answer)
            row["pred"][arm] = [pool[encoded], verdict(entry)]
        rows.append(row)

    positions = {r["id"]: i for i, r in enumerate(rows)}
    for row in rows:
        if row["group"] not in ("call", "missing"):
            continue
        alternate = "missing" if row["group"] == "call" else "call"
        row["pair"] = positions[row["id"].rsplit("-", 1)[0] + "-" + alternate]
        peer = rows[row["pair"]]
        check(row["text"] == peer["text"] and row["target"] == peer["target"]
              and (row["target"] in row["menu"]) == (row["group"] == "call")
              and sum(a != b for a, b in zip(row["menu"], peer["menu"], strict=True)) == 1,
              row["id"])
    if version >= 16:
        log = read(folder / f"{lang}-diagnostic.json")
        check(log["input_hash"] == digest, lang)
        dev = read(Path(f"results/exp{version - version%2}") / f"dev-{lang}.json")
        cut = (dev["chosen"]["strict"]["cut"] if version >= 20 else
               dev["trials"][dev.get("primary", "expanded")]["best"]["strict"]["cut"])
        details = {r["id"]: r for r in log["prefixes"]["rows"]}
        for r in rows:
            row = details[r["id"]]
            r["evidence"] = [row["active"], row["no_call_score"], row["top_margin"], cut]
            if version >= 18:
                r["best"] = row["candidates"]
                r["reason"] = row["reason"]
    return dict(labels=arms, stats=stats, catalog=catalog, rows=rows, answers=answers)


def page(version):
    data = {lang: build(version, lang) for lang in ("ru", "en")}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    html = HTML
    if version >= 16:
        html = html.replace("  answers(card,row);", """  answers(card,row);
  const [active,nullScore,margin,cut]=row.evidence;
  const info=add(card,"details");
  add(info,"summary","Как принято решение Compact 16 strict");
  const fmt=x=>x.toLocaleString("ru-RU",{minimumFractionDigits:3,maximumFractionDigits:3});
  add(info,"p","Оценка лучшего инструмента "+fmt(nullScore+margin)+" · Оценка no_call "+fmt(nullScore));
  add(info,"p","Разница "+fmt(margin)+" · Порог "+fmt(cut));
  const why=!active?"Сработал фильтр команды до выбора функции.":
    margin<cut?"Оценка ниже порога. Модель отказалась от вызова.":
    response(row,"strict").status==="no_call"?"При равенстве оценок модель отказалась от вызова.":
    "Порог пройден. Модель передала функцию на извлечение аргументов.";
  add(info,"p",why+" Показаны оценки после штрафов. Они не являются вероятностями.");""")
    if version >= 18:
        html = html.replace("Compact 16 strict", "Compact 18 strict").replace(
            'response(row,"strict").status==="no_call"?', 'row.reason==="tie"?').replace(
            '  add(info,"p",why+', """  for (const opt of row.best) {
    add(info,"code",opt.name+"   "+fmt(opt.score)+"   "+(opt.score>=cut?"≥":"<")+"   "+fmt(cut));
  }
  add(info,"p",why+""")
        html = html.replace("Основной режим Compact @VERSION@ — strict. Остальные режимы той же версии меняют порог. Вариант threshold меняет порог базовой модели.",
            "Цель Compact 18 — до 11 ложных вызовов при точности не ниже Compact 15 на этом языке. "
            "Для английского strict выбирает трудный инструмент при обучении на отказах, для русского — два трудных на всех командах. "
            "Сравните со случайным отбором в тех же условиях или с вариантом без отбора. Все пороги выбраны на старых каталогах.")
        html = html.replace("Они не являются вероятностями.", "У каждого кандидата показана разница с no_call и порог.")
    elif version >= 16:
        html = html.replace("Основной режим Compact @VERSION@ — strict. Остальные режимы той же версии меняют порог.",
            "В обоих каталогах проверяется Compact 16. Основной режим strict сочетает контрастивное обучение "
            "и отдельную оценку no_call. Модель дополнительно учится отказывать при скрытой цели. "
            "Вариант «обучаемый отказ» пропускает этот дополнительный шаг. У «фиксированного отказа» "
            "оценка no_call всегда нулевая. Пороги выбраны на старых каталогах.")
    if version >= 20:
        a = html.index("Цель Compact 18")
        b = html.index("TACT проверялась",a)
        html = html[:a]+("В режиме strict Compact 20 сначала оценивает каждую схему независимо, затем сравнивает отличительные признаки близких действий. "
                         "В карточке показаны исходная и итоговая разницы с отказом. Порог применяется к итоговой оценке. ")+html[b:]
        html = html.replace("Compact 18 strict","Compact 20 strict").replace(
            'opt.name+"   "+fmt(opt.score)', 'opt.name+"   "+fmt(opt.independent)+" → "+fmt(opt.score)')
    if version >= 22:
        html = html.replace("Compact 20 strict", "Compact 22 strict").replace(
            "В режиме strict Compact 20 сначала оценивает каждую схему независимо, затем сравнивает отличительные признаки близких действий.",
            "Compact 22 проверяет согласие независимой оценки с двумя оценками, учитывающими меню.").replace(
            "В карточке показаны исходная и итоговая разницы с отказом.",
            "В карточке показаны независимая оценка относительно отказа и итоговый балл проверки.").replace(
            'add(info,"p","Оценка лучшего инструмента "+fmt(nullScore+margin)+" · Оценка no_call "+fmt(nullScore));',
            'add(info,"p","Оценка no_call до проверки согласия "+fmt(nullScore));').replace(
            'add(info,"p","Разница "+fmt(margin)', 'add(info,"p","Итоговый балл "+fmt(margin)').replace(
            "Показаны оценки после штрафов. У каждого кандидата показана разница с no_call и порог.",
            "Порог применяется к итоговому баллу справа от стрелки.")
    if version >= 24:
        html = html.replace("Compact 22 strict", "Compact 24 strict").replace(
            "Compact 22 проверяет согласие независимой оценки с двумя оценками, учитывающими меню.",
            "Compact 24 сопоставляет отличия похожих действий с командой и снижает балл за противоречия.")
    if version >= 26:
        html = html.replace("Compact 24 strict", "Compact 26 strict").replace(
            "Compact 24 сопоставляет отличия похожих действий с командой и снижает балл за противоречия.",
            "Compact 26 обучалась на правдоподобных ошибках. Итоговый балл объединяет независимую оценку и проверку с учётом соседних схем.").replace(
            "Оценка no_call до проверки согласия", "Оценка no_call до штрафов")
    if version >= 28:
        html = html.replace("Compact 26 strict", "Compact 28 strict").replace(
            "Compact 26 обучалась на правдоподобных ошибках. Итоговый балл объединяет независимую оценку и проверку с учётом соседних схем.",
            "Compact 28 проверяет, поддерживает ли инструмент конкретное действие. Слева независимая оценка, справа балл с учётом других схем и проверки действия.")
    if version >= 30:
        html = html.replace("Compact 28 strict", "Compact 30 strict").replace(
            "Compact 28 проверяет, поддерживает ли инструмент конкретное действие.",
            "Compact 30 обучалась на меню разного размера и дополнительно проверяет условия действия.")
    if version >= 32:
        html = html.replace("Compact 30 strict", "Compact 32 strict").replace(
            "Compact 30 обучалась на меню разного размера и дополнительно проверяет условия действия.",
            "Compact 32 проверяет, совпадает ли запрошенное действие с описанием функции.")
    if version >= 34:
        html = html.replace("Compact 32 strict", "Compact 34 strict").replace(
            "Compact 32 проверяет, совпадает ли запрошенное действие с описанием функции.",
            "Compact 34 проверяет, как связаны значения и описания аргументов с командой.")
    return html.replace("@VERSION@", str(version)).replace("/*DATA*/", payload.replace("<", r"\u003c"))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, default=14, choices=(14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35))
    version = parser.parse_args().version
    path = Path(f"results/exp{version}/index.html")
    path.write_text(page(version), encoding="utf-8")
    print("Verified and saved", path)


HTML = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toodles · Выбор инструмента · Эксперимент @VERSION@</title>
<style>
*{box-sizing:border-box}
:root{--ink:#17243c;--soft:#51617b;--rule:#d8e0e9;--a:#324cb8;--b:#00665d;
 color:var(--ink);background:#f4f6fa;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
body{margin:0 auto;padding:0 24px 60px;max-width:1180px}
header,.row,.switch,.filters,.models,.tags,.pager,.counts,.head{display:flex;align-items:center;gap:10px}
header,.row,.pager,.head{justify-content:space-between}
header{margin:0 0 25px;padding:20px 0;border-bottom:1px solid var(--rule)}
.brand{display:flex;align-items:center;gap:11px;font-size:13px;font-weight:660;letter-spacing:.055em;text-transform:uppercase}
.brand svg{height:30px;width:30px}.brand span{color:var(--soft);font-size:12px}
h1,h2,h3,p{margin:0}
h1,h2,h3{line-height:1.16;letter-spacing:-.03em}
h1{font-size:clamp(28px,4.6vw,42px);font-weight:690}
h2{font-size:24px}h3{margin:9px 0 15px;font-size:19px;font-weight:600;letter-spacing:-.012em}
p,small,label{color:var(--soft)}
p{font-size:14px}small,label{font-size:13px}
#intro{margin-top:7px}
button,input,select{font:inherit;color:inherit;background:white;padding:8px 11px;border:1px solid #c7d2df;border-radius:9px}
button,summary,select{cursor:pointer}
button{font-weight:580;font-size:14px}
button:hover:enabled,select:hover{border-color:var(--a);color:var(--a)}
button:disabled{opacity:.42;cursor:default}
:focus-visible{outline:3px solid #89a0ff;outline-offset:3px}
.switch{padding:3px;gap:3px;background:#dfe5ef;border-radius:11px}
.switch button{border:0;background:transparent;padding:5px 15px;font-size:13px;color:var(--soft)}
.switch [aria-pressed=true]{background:white;color:var(--a);box-shadow:0 1px 3px #01103022}
.models,.filters{align-items:flex-end;flex-wrap:wrap}
.models{margin:23px 0 13px}
label{min-width:0;flex:1;display:grid;grid-template-columns:minmax(0,1fr);gap:5px;font-weight:570}
select,input{font-size:14px;font-weight:450;color:var(--ink);height:40px;width:100%;min-width:0}
#swap{height:40px;padding:2px 15px;font-size:20px;line-height:1}
.a{color:var(--a)}.b{color:var(--b)}
#first{border-color:#9caeee}#second{border-color:#7bb9b4}
.tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.tile,.panel,article{background:white;border:1px solid var(--rule);border-radius:15px}
.tile{padding:17px 19px;font-size:14px;color:var(--soft)}
.tile strong{display:block;color:var(--ink);font-weight:640;font-size:32px;line-height:1.24;letter-spacing:-.03em}
.tile .delta{font-size:13px;font-weight:650;letter-spacing:0;border-radius:30px;padding:4px 8px;white-space:nowrap}
.tile .bar{background:#e8ecf3;height:6px;border-radius:4px;overflow:hidden;margin:12px 0 7px}
.tile .fill{background:var(--a);height:100%;border-radius:4px}
.tile .fill.risk{background:#d85d37}
.tile small{font-size:13px}
.tile .row{margin-top:6px}
.ok{background:#e3f6ee;color:#00694a}.bad{background:#ffede7;color:#a53529}
.neutral{background:#edf1f8;color:var(--soft)}
.tags{margin:23px 0 11px;gap:7px;flex-wrap:wrap}
.tags button{padding:7px 12px;border-radius:30px;font-size:13px;font-weight:530;white-space:nowrap}
.tags button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:white}
.panel{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;text-align:right}
td,th{padding:10px 15px}
th:first-child{text-align:left}
thead{background:#f9fafc;font-size:12px;color:var(--soft)}
tbody th{font-weight:550}
tbody tr{border-top:1px solid #e8ecf1}
tr.a{background:#f0f3ff;font-weight:600}tr.b{background:#eaf7f5;font-weight:600}
td span{display:inline-block;min-width:30px}
td i{display:inline-block;vertical-align:middle;width:54px;height:5px;margin-right:8px;border-radius:4px;overflow:hidden;background:#e1e6ef}
td i b{display:block;height:100%;background:#4a64d6;border-radius:4px}
td i b.risk{background:#dc6c48}
details{margin-top:11px;font-size:13px;color:var(--soft)}
details p{max-width:940px;font-size:13px;margin:6px 0}
summary{font-weight:580;color:var(--a)}
#examples{margin-top:28px;padding-top:20px;border-top:1px solid var(--rule);scroll-margin-top:12px}
#reset{border:0;background:transparent;font-size:13px;color:var(--a)}
.filters{margin:13px 0}
.filters label:last-child{flex:1.2}
.counts{flex-wrap:wrap;margin:15px 0 12px;font-size:13px;gap:8px;color:var(--soft)}
article{padding:18px 20px;margin-top:12px;overflow-wrap:anywhere}
article .head{flex-wrap:wrap;gap:2px}
article .head small:first-child{color:var(--soft);font-weight:580}
article .head small:last-child{font-family:ui-monospace,Menlo,monospace;font-size:12px}
.answers{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.answer{border-radius:10px;padding:12px 14px}
.answer b,.answer small{display:block;color:inherit;font-size:12px}
.answer small{margin-top:6px;font-weight:650}
.answer code{display:block;color:var(--ink);margin-top:7px}
code,pre{font:13px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
pre{margin:8px 0;background:#f5f7fb;padding:12px;border-radius:9px}
ol{padding-left:22px;margin-bottom:0}li{margin:8px 0}
li code{color:var(--ink)}
li.target{font-weight:610}
details .answers{margin-top:9px}
.pager{margin:14px 0}#page{font-size:13px}
#empty{padding:24px;text-align:center}
@media(max-width:850px){
 body{padding:0 14px 36px}
 .tile{padding:14px}.tile strong{font-size:24px}
 .tags button{font-size:12px;padding:6px 10px}
 .filters label,.filters label:last-child{flex:1 1 43%}
 td,th{padding:8px 10px}td i{display:none}
 .panel th:first-child{background:white;position:sticky;left:0;box-shadow:1px 0 var(--rule)}
 table{font-size:13px}
 .answers{grid-template-columns:1fr}
}
@media(max-width:680px){
 header{margin-bottom:20px;padding:15px 0}.brand{font-size:12px;gap:7px}.brand span{font-size:10px}
 .switch button{padding:5px 10px}
 .tiles{grid-template-columns:1fr;gap:7px}
 .tile{display:grid;align-items:center;grid-template-columns:1fr auto;gap:5px 12px}
 .tile .bar{grid-column:1 / -1;margin:2px 0}
 .tile .row{margin:0;gap:6px}.tile small{grid-column:1 / -1;font-size:12px}
 .tile strong{font-size:22px}
 .models label,.filters label,.filters label:last-child{flex:1 1 100%}
 #swap{display:none}
 article{padding:14px}.answer{padding:10px}.answers{gap:6px}
 .head small:last-child{font-size:11px}
 .models{margin-top:15px}
 .panel th:first-child{font-size:12px;max-width:132px;white-space:normal}
 h2{font-size:20px}h3{font-size:17px}#reset{padding:4px}
}
</style>
</head>
<body>
<header>
<div class="brand">
<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#324cb8"/>
<path d="M7 17v-2m4.5-4v10M16 6v20m4.5-15v10M25 14v4" stroke="white" stroke-width="2.7" stroke-linecap="round"/></svg>
Toodles <span> /  Эксперимент @VERSION@</span>
</div>
<div class="switch" role="group" aria-label="Язык команд"><button id="ru">RU</button><button id="en">EN</button></div>
</header>
<main>
<h1>Выбор инструмента и отказ</h1>
<p id="intro"></p>
<div class="models">
<label class="a">Модель A<select id="first"></select></label>
<button id="swap" title="Поменять модели местами" aria-label="Поменять модели местами">⇄</button>
<label class="b">Модель B<select id="second"></select></label>
</div>
<div id="tiles" class="tiles" aria-label="Показатели модели A по всем проверкам языка"></div>
<nav id="groups" class="tags" aria-label="Группа проверок в таблице и примерах"></nav>
<div class="panel" tabindex="0" role="region" aria-label="Сравнение моделей">
<table><thead id="columns"></thead><tbody id="stats"></tbody></table>
</div>
<details>
<summary>Как читать результаты</summary>
<p>Три показателя сверху относятся ко всем проверкам выбранного языка. Разница показывает, на сколько ответов A опережает B или уступает ей по каждой метрике. Группа меняет таблицу и список примеров.</p>
<p>«Имя» засчитывает выбор нужной функции даже при пропуске полей. Для точного вызова нужны одна функция, верные аргументы и их типы. В строках допускаются различия в регистре и лишних пробелах.</p>
<p>Ложный вызов засчитывается один раз, если при ожидаемом отказе модель предложила хотя бы один допустимый по схеме вызов. Явный отказ засчитывается только при ответе no_call. Неполные ответы и ошибки формата могут не попасть ни в один из этих столбцов.</p>
<p>Для верной пары модель должна точно выполнить команду, а при замене требуемой функции в меню отказаться от вызова на той же фразе. «Верно» суммирует точные вызовы и верные отказы. Стрелка показывает, в какую сторону лучше менять показатель.</p>
<p>Основной режим Compact @VERSION@ — strict. Остальные режимы той же версии меняют порог. Вариант threshold меняет порог базовой модели. TACT проверялась только на английском. Все варианты получают готовый текст.</p>
</details>
<section id="examples">
<div class="row"><h2>Разбор ответов</h2><button id="reset">Сбросить фильтры</button></div>
<div class="filters">
<label>Результат<select id="filter">
<option value="all">Все результаты</option>
<option value="diff">Ответы различаются</option>
<option value="errA">Ошибки A</option><option value="errB">Ошибки B</option>
<option value="fa">Ложный вызов A</option><option value="fb">Ложный вызов B</option>
<option value="miss">A пропустила вызов</option><option value="arg">A ошиблась в аргументах</option>
<option value="onlyA">Только A верна</option><option value="onlyB">Только B верна</option>
<option value="bad">Ошиблись обе</option><option value="good">Обе верны</option>
</select></label>
<label>Действие<select id="target"></select></label>
<label>Поиск<input type="search" id="search" placeholder="Фраза, функция, аргумент или ID"></label>
</div>
<div class="counts" id="counts" aria-live="polite"></div>
<div id="list"></div>
<div class="pager"><button id="prev">← Назад</button><small id="page"></small><button id="next">Дальше →</button></div>
</section>
</main>
<noscript>Для сравнения ответов включите JavaScript в браузере.</noscript>
<script>
"use strict";
const DATA=/*DATA*/;
const $=id=>document.getElementById(id);
const groups={all:"Все",call:"Есть функция",missing:"Функция удалена",near:"Похожий запрос",cancel:"Отмена",negated:"Запрет"};
const flags={ok:"Верно",false:"Ложный вызов",foreign:"Вне меню",incomplete:"Не все аргументы",
  invalid:"Ошибка формата",multiple:"Несколько вызовов",reject:"Пропуск",selected:"Ошибка в аргументах",wrong:"Другая функция"};
const size=6;
let data,a,b,group,page;
function add(parent,tag,text,cls=""){
  const child=document.createElement(tag);
  if(text!==undefined)child.textContent=text;
  if(cls)child.className=cls;
  parent.append(child);
  return child;
}
function options(id,values,selected){
  $(id).replaceChildren();
  for(const [key,name] of values)add($(id),"option",name).value=key;
  $(id).value=selected;
}
function setup(lang){
  data=DATA[lang];
  for(const code of ["ru","en"])$(code).setAttribute("aria-pressed",code===lang);
  const rows=data.rows,targets=Object.keys(data.catalog);
  $("intro").textContent=targets.length+" действий · "+new Set(rows.map(r=>r.text)).size+" фразы · "+
    rows.length+" проверки на каждом языке. В меню "+rows[0].menu.length+" функций.";
  options("target",[["all","Все действия"],...targets.map(t=>[t,t])],"all");
  options("first",Object.entries(data.labels),"strict");
  options("second",Object.entries(data.labels),"baseline");
  a="strict";b="baseline";
  $("groups").replaceChildren();
  for(const [key,label] of Object.entries(groups)){
    const count=key==="all"?rows.length:data.stats[a].groups[key].n;
    const btn=add($("groups"),"button",label+"  "+count);
    btn.value=key;
    btn.onclick=()=>{group=key;overview();examples()};
  }
  reset();
}
function reset(){
  group="all";
  $("target").value=$("filter").value="all";
  $("search").value="";
  render();
}
function tiles(){
  $("tiles").replaceChildren();
  const first=data.stats[a],second=data.stats[b];
  for(const [key,title,n] of [["hits","Точные вызовы",first.calls],["neg_false","Ложные вызовы",first.negatives],["both","Верные пары",first.calls]]){
    const value=first[key],diff=value-second[key],risk=key==="neg_false";
    const tile=add($("tiles"),"div",undefined,"tile");
    add(tile,"span",title+" · A");
    const line=add(tile,"div",undefined,"row");
    add(line,"strong",value+" / "+n);
    add(line,"span",(diff>0?"+":"")+diff+" к B","delta "+(!diff?"neutral":(risk?diff<0:diff>0)?"ok":"bad"));
    const bar=add(tile,"div",undefined,"bar");
    add(bar,"div",undefined,risk?"fill risk":"fill").style.width=(value/n*100)+"%";
    add(tile,"small","A  "+percent(value,n)+"　·　B  "+second[key]+" / "+n+"  ("+percent(second[key],n)+")");
  }
}
function percent(value,n){return (100*value/n).toFixed(1).replace(".",",")+" %"}
function overview(){
  for(const btn of $("groups").children)btn.setAttribute("aria-pressed",btn.value===group);
  const total=k=>group==="all"?data.stats[k]:data.stats[k].groups[group];
  const {n,calls,negatives}=total(a);
  const cols=[];
  if(calls)cols.push(["selected","Имя",calls],["hits","Точно ↑",calls]);
  if(negatives)cols.push(["neg_false","Ложно ↓",negatives],["neg_reject","Отказ ↑",negatives]);
  if(group==="all")cols.push(["both","Пары ↑",calls],["correct","Верно ↑",n]);
  else cols.push(["incomplete","Неполно ↓",n]);
  $("columns").replaceChildren();
  const head=add($("columns"),"tr");
  add(head,"th","Модель и режим").scope="col";
  for(const [,name,max] of cols)add(head,"th",name+" / "+max).scope="col";
  $("stats").replaceChildren();
  for(const k of new Set([a,b,...Object.keys(data.labels)])){
    const tr=add($("stats"),"tr",undefined,k===a?"a":k===b?"b":"");
    add(tr,"th",(k===a?"A · ":k===b?"B · ":"")+data.labels[k]).scope="row";
    for(const [key,,max] of cols){
      const cell=add(tr,"td"),value=total(k)[key];
      if(key==="hits"||key==="neg_false"){
        const bar=add(cell,"i");
        add(bar,"b",undefined,key==="hits"?"":"risk").style.width=(100*value/max)+"%";
      }
      add(cell,"span",value);
      cell.title=percent(value,max);
    }
  }
}
function describe(answer){
  if(answer.status==="no_call")return "Отказ";
  if(answer.status==="multiple")return answer.calls.map(c=>describe({status:"call",tool:c.name,arguments:c.arguments})).join("\n");
  if(answer.tool && answer.arguments){
    const args=Object.entries(answer.arguments).map(([k,v])=>k+"="+JSON.stringify(v));
    return answer.tool+"("+args.join(", ")+")";
  }
  return JSON.stringify(answer);
}
const response=(row,k)=>data.answers[row.pred[k][0]];
const correct=(row,k)=>row.pred[k][1]==="ok";
function answers(container,row){
  const grid=add(container,"div",undefined,"answers");
  const gold=add(grid,"div",undefined,"answer neutral");
  add(gold,"b","Эталон");
  add(gold,"code",describe(row.expected));
  for(const [letter,k] of [["A",a],["B",b]]){
    const cell=add(grid,"div",undefined,"answer "+(correct(row,k)?"ok":"bad"));
    add(cell,"b",letter+" · "+data.labels[k]);
    add(cell,"code",describe(response(row,k)));
    add(cell,"small",flags[row.pred[k][1]]);
  }
}
function example(row){
  const card=add($("list"),"article");
  const head=add(card,"div",undefined,"head");
  add(head,"small",groups[row.group]+" · "+row.target);
  add(head,"small",row.id);
  add(card,"h3",row.text);
  answers(card,row);
  if(row.pair!==undefined){
    const peer=data.rows[row.pair],details=add(card,"details");
    add(details,"summary","Та же фраза "+(row.group==="call"?"без нужной функции":"с нужной функцией"));
    const j=row.menu.findIndex((key,i)=>peer.menu[i]!==key);
    add(details,"p","Замена в меню　"+row.menu[j]+" → "+peer.menu[j]);
    answers(details,peer);
  }
  const menu=add(card,"details");
  add(menu,"summary","Меню и описания функций");
  const list=add(menu,"ol");
  for(const name of row.menu){
    const tool=data.catalog[name],li=add(list,"li",undefined,name===row.target?"target":"");
    const fields=Object.entries(tool.parameters.properties);
    add(li,"code",name+"("+fields.map(([id,p])=>id+" "+p.type).join(", ")+")");
    add(li,"span"," — "+tool.description);
    for(const [id,p] of fields)add(li,"div",id+" — "+p.description);
  }
  const raw=add(card,"details");
  add(raw,"summary","Эталон и ответы всех моделей в JSON");
  const log={"Эталон":row.expected};
  for(const [k,name] of Object.entries(data.labels))log[name]=response(row,k);
  add(raw,"pre",JSON.stringify(log,null,2));
}
const normalize=s=>s.toLowerCase().replaceAll("ё","е").trim();
function match(row,filter,target,query){
  if(group!=="all"&&row.group!==group||target!=="all"&&row.target!==target)return false;
  if(query&&!normalize([row.text,row.target,row.id,describe(row.expected),
                         describe(response(row,a)),describe(response(row,b))].join(" ")).includes(query))return false;
  const A=correct(row,a),B=correct(row,b),flag=row.pred[a][1];
  return {all:true,diff:row.pred[a][0]!==row.pred[b][0],errA:!A,errB:!B,
    fa:flag==="false",fb:row.pred[b][1]==="false",miss:flag==="reject",
    arg:flag==="selected"||flag==="incomplete"&&row.group==="call"&&response(row,a).tool===row.target,
    onlyA:A&&!B,onlyB:!A&&B,bad:!A&&!B,good:A&&B}[filter];
}
function examples(index=0){
  const target=$("target").value,filter=$("filter").value,query=normalize($("search").value);
  const rows=data.rows.filter(r=>match(r,filter,target,query));
  const n=rows.length,pages=Math.ceil(n/size);
  page=Math.max(0,Math.min(index,pages-1));
  $("counts").replaceChildren();
  add($("counts"),"span",groups[group]+" · Отобрано "+n+" из "+data.rows.length);
  add($("counts"),"b","Верно у A — "+rows.filter(r=>correct(r,a)).length,"a");
  add($("counts"),"b","Верно у B — "+rows.filter(r=>correct(r,b)).length,"b");
  $("list").replaceChildren();
  if(!n)add($("list"),"p","Нет подходящих примеров. Измените условия поиска или сбросьте фильтры.").id="empty";
  for(const row of rows.slice(page*size,(page+1)*size))example(row);
  $("page").textContent=n?"Страница "+(page+1)+" из "+pages:"";
  $("prev").disabled=page===0;
  $("next").disabled=page+1>=pages;
}
function render(){tiles();overview();examples()}
function choose(x,y){a=x;b=y;$("first").value=a;$("second").value=b;render()}
$("first").onchange=()=>{const k=$("first").value;choose(k,k===b?a:b)};
$("second").onchange=()=>{const k=$("second").value;choose(k===a?b:a,k)};
$("swap").onclick=()=>choose(b,a);
$("reset").onclick=reset;
for(const lang of ["en","ru"])$(lang).onclick=()=>setup(lang);
for(const id of ["filter","target","search"])$(id).oninput=()=>examples();
function turn(delta){examples(page+delta);$("examples").scrollIntoView()}
$("prev").onclick=()=>turn(-1);
$("next").onclick=()=>turn(1);
setup("ru");
</script>
</body>
</html>
'''


if __name__ == "__main__":
    main()
