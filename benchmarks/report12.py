"""One offline explorer for the complete held-out sets, with original menus."""
from collections import Counter
from importlib import import_module
import json
from pathlib import Path

from benchmarks.compare8 import assess, metrics, percentiles
from benchmarks.report9 import both_correct, read
from benchmarks.tact10 import fingerprint


OUT = Path("results/exp12")
MODES = ("mid", "low", "high", "zero", "open")


def models(number, lang):
    """Compact 12 trained on set 11."""
    if number == "13":
        yield "fixed", "Compact 12.1 · balanced"
        if lang == "en":
            yield "TACT", "TACT"
        yield "balanced", "Compact 12 · balanced"
        yield "old-mid", "Compact 11 · mid"
        for policy in ("low", "mid", "zero"):
            yield policy, f"Compact 12.1 · {policy}"
        return
    if number == "12":
        yield "balanced", "Compact 12 · balanced"
    if lang == "en":
        yield "TACT", "TACT"
    for policy in MODES:
        key = ("old-" if number == "12" else "") + policy
        yield key, f"Compact 11 · {policy}"
    if number == "12":
        for policy in MODES:
            yield policy, f"Compact 12 · {policy}"
        if (OUT / f"{lang}-fixed.json").is_file():
            yield "fixed", "Compact 12.1 · после теста"


def source(number, lang, key):
    name = "tact-en.json" if key == "TACT" else f"{lang}-{key}.json"
    return Path("results") / ("exp" + number) / name


def available_sets():
    # Do not import an unfinished test module or expose only some of its runs.
    if all(source("13", lang, key).is_file()
           for lang in ("en", "ru") for key, _ in models("13", lang)):
        return ("11", "12", "13")
    return ("11", "12")


def check(ok, where):
    if not ok:
        raise ValueError(f"Inconsistent benchmark data in {where}")


def validate(path, truth, expected_hash, summary):
    report = read(path)
    check(report["input_hash"] == expected_hash, path)
    rows = report["results"]
    by_id = {r["id"]: r for r in rows}
    check(len(rows) == len(by_id) and by_id.keys() == truth.keys(), path)
    for uid, row in by_id.items():
        case = truth[uid]
        flags = assess(case, row["prediction"])
        check(row["group"] == case["group"] and row["target"] == case["target"]
              and all(row[k] is v for k, v in flags.items()), f"{path} / {uid}")
    actual = dict(**metrics(rows), both=both_correct(rows),
                  query_ms=percentiles([r["ms"] for r in rows]))
    saved = report["summary"]
    if "groups" in saved:
        actual["groups"] = {group: metrics([r for r in rows if r["group"] == group])
                            for group in {r["group"] for r in rows}}
    check(all(saved[k] == v for k, v in actual.items()), path)
    if summary is not None:
        check(saved == summary, f"{path} / summary.json")
    return by_id, {k: actual[k] for k in ("selected", "hits", "neg_false", "neg_reject", "both")}


def verdict(entry):
    if entry["hit"] or (not entry["positive"] and entry["reject"]):
        return "ok"
    for key in ("false", "foreign", "incomplete", "invalid", "multiple", "reject", "selected"):
        if entry[key]:
            return key
    return "wrong"


def build(number, lang):
    module = import_module("benchmarks.novel" + number)
    folder = Path("results") / ("exp" + number)
    # Each input has its own audited summary. The combined report for 13
    # may not have been written yet when the individual predictions arrive.
    summaries = (read(folder / "summary.json").get(lang, {}).get("stats", {})
                 if (folder / "summary.json").is_file() else {})
    cases = module.cases(lang)
    truth = {r["id"]: r for r in cases}
    counts = Counter(r["group"] for r in cases)
    check(len(cases) == len(truth) and counts == dict(call=128, missing=128, near=64,
                                                        negated=16, cancel=16), number)
    catalog = {t["name"]: t for t in module.catalog(lang)}
    labels = dict(models(number, lang))
    inputs = fingerprint(cases)
    logs, stats = {}, {}
    for key in labels:
        summary = summaries.get(key) if number == "13" or key == "fixed" else summaries[key]
        logs[key], stats[key] = validate(source(number, lang, key), truth, inputs, summary)

    # Deduplicate identical JSON answers without conflating true with 1 or
    # depending on the order of object fields in model output.
    pool, answers, rows = {}, [], []
    for case in cases:
        row = {k: case[k] for k in ("id", "group", "target", "text", "expected")}
        row["menu"] = [t["name"] for t in case["tools"]]
        check([catalog[n] for n in row["menu"]] == case["tools"], row["id"])
        row["pred"] = {}
        for key in labels:
            entry = logs[key][case["id"]]
            response = entry["prediction"]
            encoded = json.dumps(response, ensure_ascii=False, sort_keys=True, allow_nan=False)
            if encoded not in pool:
                pool[encoded] = len(answers)
                answers.append(response)
            row["pred"][key] = [pool[encoded], verdict(entry)]
        rows.append(row)

    positions = {r["id"]: i for i, r in enumerate(rows)}
    for row in rows:
        if row["group"] in ("call", "missing"):
            other = "call" if row["group"] == "missing" else "missing"
            row["pair"] = positions[row["id"].rsplit("-", 1)[0] + "-" + other]
            partner = rows[row["pair"]]
            check(partner["text"] == row["text"] and partner["target"] == row["target"]
                  and sum(a != b for a, b in zip(row["menu"], partner["menu"], strict=True)) == 1
                  and (row["target"] in row["menu"]) == (row["group"] == "call"), row["id"])
    for key, stat in stats.items():
        # Check the compact representation read by the UI.
        recovered = []
        for r in rows:
            index, flag = r["pred"][key]
            result = assess(truth[r["id"]], answers[index])
            check(result["hit"] == (r["group"] == "call" and flag == "ok")
                  and result["false"] == (flag == "false")
                  and (result["reject"] and not result["positive"]) ==
                  (r["group"] != "call" and flag == "ok"), r["id"])
            recovered.append(dict(id=r["id"], group=r["group"], **result))
        totals = dict(**metrics(recovered), both=both_correct(recovered))
        check(all(totals[k] == v for k, v in stat.items()), key)
    return dict(labels=labels, stats=stats, catalog=catalog, rows=rows, answers=answers)


def main():
    data = {n: {lang: build(n, lang) for lang in ("en", "ru")} for n in available_sets()}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    template = Path("benchmarks/explorer9.html").read_text()
    head = template.split("</style>", 1)[0].replace("Новые инструменты", "Перенос на новые инструменты")
    buttons = "".join(f'<button id="set{n}">Набор {n}</button>' for n in data)
    template = HTML.replace("<!--LAST-->", max(data)).replace("<!--SETS-->", buttons)
    page = head + template.replace("/*DATA*/", payload.replace("<", "\\u003c"))
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print("Verified", sum(len(d["rows"]) * len(d["labels"]) for pair in data.values()
                          for d in pair.values()), "answers in", OUT / "index.html")


HTML = r'''
body{padding-top:25px;max-width:1130px}
.switch{display:flex;gap:4px;padding:3px;background:#ece9f0;border-radius:12px}
.switch button{border:0;background:transparent;padding:5px 13px;font-size:14px}
.switch button[aria-pressed=true]{background:white;color:var(--violet);box-shadow:0 1px 3px #24144924}
.meta{font-size:14px}.controls{margin:16px 0 10px}
label{min-width:0}#first{border-color:#9c85dd}#second{border-color:#70a79f}
.a,.b{font-weight:650}.a{color:var(--violet)}.b{color:#086c61}
.box{margin:10px 0}.box button{font-size:13px;font-weight:600}
th,td{padding:9px 13px}tbody th{font-weight:550}tr.a{background:#f6f3ff}tr.b{background:#eff9f7}
#more{border:0;border-top:1px solid var(--line);border-radius:0;width:100%;color:var(--violet)}
button:hover:enabled,select:hover{border-color:var(--violet)}#more:hover{background:#faf9ff}
.notice{font-size:13px;margin:8px 0 4px}summary{color:var(--violet);font-weight:570}
details p{max-width:940px;margin-top:7px}.section{margin-top:24px}
article{overflow-wrap:anywhere}article details .answers{margin-top:9px}
ol{padding-left:22px;margin-bottom:0}li{margin:4px 0}li code{color:#262333}
#clear{font-size:13px;color:var(--violet);background:none;border:none;padding:3px}
#warning{margin:8px 0;padding:9px 12px;background:#fff1d7;color:#814610;border-radius:8px;font-size:14px}
@media(max-width:850px){.answers{grid-template-columns:1fr}label{flex:1 1 43%}nav b{width:100%}
  th,td{padding:8px}article{padding:15px}table{font-size:13px}
  th:first-child{position:sticky;left:0;background:#fff;box-shadow:1px 0 var(--line)}.switch button{padding:6px 9px}}
@media(max-width:510px){.models label{flex:1 1 100%}.models button{display:none}.switch button{font-size:13px}
  meter{display:none}nav,.row{gap:7px}.answers{gap:6px}h3{font-size:17px}}
</style>
<nav><b>TOODLES　/　ОПЫТЫ 11–<!--LAST--></b>
<div class="row"><div class="switch" role="group" aria-label="Контрольный набор">
<!--SETS--></div>
<div class="switch" role="group" aria-label="Язык запросов"><button id="en">EN</button><button id="ru">RU</button></div></div></nav>
<h1>Выбор инструмента и отказ</h1>
<p class="meta" id="intro"></p>
<div class="controls models">
<label><span class="a">Вариант A</span><select id="first"></select></label>
<button id="swap" title="Поменять варианты местами" aria-label="Поменять варианты местами">⇄</button>
<label><span class="b">Вариант B</span><select id="second"></select></label>
</div>
<p id="warning" hidden>Для Compact 12.1 поправку полей внесли после открытия набора 12. Здесь она показана для разбора ошибок на известных примерах.</p>
<div class="box">
<table aria-label="Все запросы выбранного набора">
<thead><tr><th>Модель и режим</th><th>Имя / 128</th><th>Точно / 128 ↑</th>
<th>Ложно / 224 ↓</th><th>Отказ / 224 ↑</th><th>Верная пара / 128 ↑</th></tr></thead>
<tbody id="stats"></tbody></table>
<button id="more" aria-controls="stats" aria-expanded="false"></button></div>
<p class="notice">Верная пара требует точного вызова и явного отказа на той же фразе после удаления функции.</p>
<details><summary>Как читать показатели и режимы</summary>
<p>Во всех меню по 10 функций. Для 128 запросов нужен вызов. «Имя» учитывает выбор правильного инструмента даже без всех аргументов. «Точно» требует одного правильного вызова со всеми аргументами и их типами. В строках игнорируются регистр и лишние пробелы.</p>
<p>Ещё в 224 случаях требуется отказ. «Ложно» означает, что предложен хотя бы один допустимый по схеме вызов. Учитывается весь запрос один раз. В «Отказ» входит только явный отказ. Неполные ответы и функции за пределами меню сами по себе не попадают ни в один из этих столбцов.</p>
<p>Основные режимы Compact 11 и Compact 12 — mid и balanced соответственно. Режимы low, mid и high различаются допустимой частотой ложных срабатываний при настройке. В zero порог равен нулю, в open числового порога нет. TACT проверялась только на английском.</p>
<p>Compact 12 училась на наборе 11, поэтому на нём показаны только более ранние модели. В таблице приведены все запросы выбранного языка и набора. Фильтры ниже меняют только список примеров.</p></details>
<div class="row section"><h2>Сравнение ответов</h2><button id="clear">Сбросить фильтры</button></div>
<div class="controls">
<label>Тип запроса<select id="group"></select></label>
<label>Результат<select id="filter"><option value="diff">Ответы различаются</option>
<option value="all">Все ответы</option><option value="a">Только A верен</option><option value="b">Только B верен</option>
<option value="bad">Ошиблись оба</option><option value="good">Оба верны</option>
<option value="fa">Ложный вызов A</option><option value="fb">Ложный вызов B</option></select></label>
<label>Действие<select id="target"></select></label>
<label>Поиск<input type="search" id="search" placeholder="Фраза или функция"></label>
</div>
<p id="summary" aria-live="polite"></p>
<div class="box" id="examples"></div>
<div class="row"><button id="back">← Назад</button><small id="page"></small><button id="next">Дальше →</button></div>
<script>
"use strict";
const DATA=/*DATA*/;
const sets=Object.keys(DATA);
const primary={
  "11":["mid","TACT"],
  "12":["balanced","old-mid","TACT"],
  "13":["fixed","balanced","old-mid","TACT"]
};
const descriptions={
  "11":"Compact 12 училась на этом наборе, поэтому её результаты исключены.",
  "12":"Второй набор проверяет голосовые команды для устройств по готовому тексту.",
  "13":"Независимые команды для приложений телефона и компьютера. Compact 12.1 зафиксировали до открытия набора 13."
};
const $=id=>document.getElementById(id);
const groups={all:"Все запросы",call:"Есть функция",missing:"Функция удалена",near:"Похожий запрос",cancel:"Отмена",negated:"Запрет"};
const verdicts={ok:"✓ Верно",false:"Ложный вызов",foreign:"Вне меню",incomplete:"Не все поля",invalid:"Ошибка формата",
  multiple:"Несколько вызовов",reject:"Пропуск",selected:"Ошибка в полях",wrong:"Другая функция"};
const size=6;
let data,lang,number,a,b,page,expanded=false;
function add(parent,tag,text,cls=""){
  const node=document.createElement(tag);
  node.className=cls;
  if(text!==undefined) node.textContent=text;
  parent.append(node);
  return node;
}
function options(id,items,selected){
  $(id).replaceChildren();
  for(const [key,value] of items) add($(id),"option",value).value=key;
  $(id).value=selected;
}
function reset(filter="all"){
  $("search").value="";
  $("group").value=$("target").value="all";
  $("filter").value=filter;
  render();
}
function setup(n,l){
  number=n;lang=l;data=DATA[n][l];expanded=false;
  for(const id of ["en","ru",...sets.map(key=>"set"+key)]) $(id).setAttribute("aria-pressed",String(id===l||id==="set"+n));
  $("intro").textContent="16 действий · 224 фразы · 352 проверки. "+descriptions[n];
  a=primary[n][0];
  b=l==="en"?"TACT":n==="11"?"low":"old-mid";
  options("first",Object.entries(data.labels),a);
  options("second",Object.entries(data.labels),b);
  options("target",[["all","Все действия"],...Object.keys(data.catalog).map(k=>[k,k])],"all");
  reset("diff");
}
function bar(tr,count,max,color){
  const td=add(tr,"td"),m=add(td,"meter");
  m.style.setProperty("--fill",color);m.max=max;m.value=count;
  m.setAttribute("aria-hidden","true");add(td,"span",count);
}
function table(){
  $("stats").replaceChildren();
  const keys=Object.keys(data.labels);
  const order=[...new Set([a,b,...primary[number],...(expanded?keys:[])])].filter(k=>data.labels[k]);
  for(const k of order){
    const s=data.stats[k];
    const tr=add($("stats"),"tr",undefined,k===a?"a":k===b?"b":"");
    add(tr,"th",(k===a?"A · ":k===b?"B · ":"")+data.labels[k]);
    add(tr,"td",s.selected);
    bar(tr,s.hits,128,"#228566");bar(tr,s.neg_false,224,"#da6846");
    add(tr,"td",s.neg_reject);add(tr,"td",s.both);
  }
  $("warning").hidden=number!=="12"||!order.includes("fixed");
  $("more").textContent=expanded?"Свернуть таблицу":"Показать все варианты ("+keys.length+")";
  $("more").setAttribute("aria-expanded",String(expanded));
}
function describe(pred){
  if(pred.status==="no_call")return "Отказ";
  if(pred.status==="call"&&pred.arguments&&typeof pred.arguments==="object")
    return pred.tool+"("+Object.entries(pred.arguments).map(([k,v])=>k+"="+JSON.stringify(v)).join(", ")+")";
  return JSON.stringify(pred);
}
function answers(parent,r){
  const grid=add(parent,"div",undefined,"answers");
  const gold=add(grid,"div");
  add(gold,"b","Эталон");add(gold,"code",describe(r.expected));
  for(const [side,k] of [["A",a],["B",b]]){
    const [index,flag]=r.pred[k];
    const cell=add(grid,"div",undefined,flag==="ok"?"hit":"miss");
    add(cell,"b",side+" · "+data.labels[k]+" · "+verdicts[flag]);
    add(cell,"code",describe(data.answers[index]));
  }
}
function example(r){
  const el=add($("examples"),"article");
  add(el,"small",groups[r.group]+"　·　"+r.target);add(el,"h3",r.text);
  answers(el,r);
  if(r.pair!==undefined){
    const alt=data.rows[r.pair],detail=add(el,"details");
    add(detail,"summary","Та же фраза "+(r.group==="call"?"без нужной функции":"с нужной функцией"));
    const j=r.menu.findIndex((k,i)=>alt.menu[i]!==k);
    add(detail,"p","Замена в меню　"+r.menu[j]+" → "+alt.menu[j]);
    answers(detail,alt);
  }
  const detail=add(el,"details");add(detail,"summary","Меню и описания функций");
  const list=add(detail,"ol");
  for(const k of r.menu){
    const tool=data.catalog[k],li=add(list,"li");
    const params=Object.entries(tool.parameters.properties);
    add(li,"code",k+"("+params.map(([key,p])=>key+" "+p.type).join(", ")+")");
    add(li,"span"," — "+tool.description);
    for(const [key,p] of params) add(li,"div",key+" — "+p.description);
  }
}
const ok=(r,k)=>r.pred[k][1]==="ok";
const normalize=s=>s.toLowerCase().replaceAll("ё","е").trim();
function match(r,filter,group,target,query){
  if(group!=="all"&&r.group!==group||target!=="all"&&r.target!==target)return false;
  if(query&&!normalize(r.text+" "+r.target+" "+[a,b].map(k=>describe(data.answers[r.pred[k][0]])).join(" ")).includes(query))return false;
  const A=ok(r,a),B=ok(r,b);
  return {all:true,diff:r.pred[a][0]!==r.pred[b][0],a:A&&!B,b:!A&&B,bad:!A&&!B,good:A&&B,
          fa:r.pred[a][1]==="false",fb:r.pred[b][1]==="false"}[filter];
}
function render(index=0){
  table();
  const g=$("group").value,f=$("filter").value,t=$("target").value,q=normalize($("search").value);
  const rows=data.rows.filter(r=>match(r,f,g,t,q));
  const n=rows.length,pages=Math.ceil(n/size);
  page=Math.max(0,Math.min(index,pages-1));
  $("summary").textContent="Проверок в выборке — "+n+" из "+data.rows.length+". Верных ответов у A — "+
    rows.filter(r=>ok(r,a)).length+", у B — "+rows.filter(r=>ok(r,b)).length+".";
  $("examples").replaceChildren();
  if(!n){
    const same=f==="diff"&&data.rows.every(r=>r.pred[a][0]===r.pred[b][0]);
    add($("examples"),"p",same
      ?"Ответы совпадают на всех проверках. Выберите «Все ответы», чтобы посмотреть примеры."
      :"Нет подходящих примеров. Измените условия поиска.").id="empty";
  }
  for(const r of rows.slice(page*size,(page+1)*size))example(r);
  $("page").textContent=n?"Страница "+(page+1)+" из "+pages:"";
  $("back").disabled=page===0;$("next").disabled=page+1>=pages;
}
function choose(x,y){
  a=x;b=y;$("first").value=a;$("second").value=b;render();
}
$("first").onchange=()=>{const k=$("first").value;choose(k,k===b?a:b)};
$("second").onchange=()=>{const k=$("second").value;choose(k===a?b:a,k)};
$("swap").onclick=()=>choose(b,a);
$("more").onclick=()=>{expanded=!expanded;table()};
$("clear").onclick=()=>reset();
for(const id of ["en","ru"])$(id).onclick=()=>setup(number,id);
for(const n of sets)$("set"+n).onclick=()=>setup(n,lang);
for(const id of ["group","filter","target","search"])$(id).oninput=()=>render();
options("group",Object.entries(groups),"all");
function turn(n){render(page+n);$("summary").scrollIntoView()}
$("back").onclick=()=>turn(-1);$("next").onclick=()=>turn(1);
setup(sets[sets.length-1],"en");
</script>
</html>
'''


if __name__ == "__main__":
    main()
