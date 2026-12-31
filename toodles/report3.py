"""Build the standalone decoder comparison with python -m toodles.report3."""
import csv
import json
from pathlib import Path


SIZES = (1, 4, 8, 16, 32)
SPLITS = ("test", "unseen", "domains", *(f"size{k}" for k in SIZES), "speech_text", "speech_ctc")
COST = ("params", "train_s", "p50_ms", "p95_ms")
RATES = ("exact", "tool", "call_exact", "args", "fpr", "draft", "rename")
COUNTS = ("n", "calls", "negative", "selected", "hits")


def number(row, field):
    value = row[field]
    if value is None or not str(value).strip():
        return None
    if field in COUNTS or field == "params":
        return int(value)
    return float(value)


def group_rows(rows):
    """Keep cost once per trained model. Missing metrics stay missing."""
    runs = {}
    for row in rows:
        lang, arch = row["lang"], row["arch"]
        width, seed, split = int(row["width"]), int(row["seed"]), row["split"]
        key = lang, arch, width, seed
        if (lang not in ("ru", "en") or arch not in ("gen", "slots", "hybrid")
                or width not in (256, 512) or split not in SPLITS):
            raise ValueError(f"Unknown configuration {key}, {split}")
        run = runs.setdefault(key, dict(lang=lang, arch=arch, width=width, seed=seed, scores={}))
        if split in run["scores"]:
            raise ValueError(f"Duplicate row for {key}, {split}")
        for field in COST:
            value = number(row, field)
            if value is not None and (value < 0 or run.setdefault(field, value) != value):
                raise ValueError(f"Inconsistent {field} for {key}")
        values = {k: number(row, k) for k in (*RATES, *COUNTS)}
        for k, v in values.items():
            if v is not None and (v < 0 or (k in RATES and v > 1)):
                raise ValueError(f"Invalid {k} for {key}, {split}")
        run["scores"][split] = values
    if not runs:
        raise ValueError("No experiment 3 results")
    return list(runs.values())


def attach_routing(runs, rows):
    """Partition positive requests on unseen tools. The oracle is a separate trial."""
    pending = {f"{r['lang']}-{r['arch']}-{r['width']}-{r['seed']}": r for r in runs}
    for row in rows:
        if row["split"] != "unseen":
            continue
        key = row["run"]
        if key not in pending:
            raise ValueError(f"Unknown or duplicate routing result for {key}")
        run = pending.pop(key)
        unseen = run["scores"]["unseen"]
        n = int(row["positives"])
        rejected, wrong, oracle = (int(row[k]) for k in ("rejected", "wrong", "oracle_args"))
        selected, hits = unseen["selected"], unseen["hits"]
        if (n != unseen["calls"] or n <= 0 or min(rejected, wrong, hits) < 0
                or rejected + wrong + selected != n or not hits <= selected <= n
                or round(unseen["call_exact"] * n) != hits or not 0 <= oracle <= n):
            raise ValueError(f"Inconsistent routing counts for {key}")
        run["routing"] = dict(rejected=rejected / n, wrong=wrong / n,
                              arguments=(selected - hits) / n, oracle_args=oracle / n)
    if pending:
        raise ValueError(f"Missing routing data for {list(pending)}")


def render(rows, routing):
    runs = group_rows(rows)
    attach_routing(runs, routing)
    data = {"runs": runs, "sizes": SIZES}
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return PAGE.replace("DATA_JSON", encoded.replace("<", r"\u003c"))


PAGE = r"""<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toodles · Три декодера</title>
<style>
:root{--ink:#172e42;--sub:#4c6275;--line:#dee6ec;--rule:#edf0f4;--gen:#007565;--slots:#6351b8;--hybrid:#ac5015}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:#f5f7fa;font:15px/1.53 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main,nav{width:min(1170px,94%);margin:auto}
header{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:3}
nav,.flex,.controls,.group,.brand,label{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav,.flex{justify-content:space-between}
nav{padding:12px 0}
.brand{font-weight:750;font-size:21px;letter-spacing:-.7px;gap:9px}
.brand small{border-left:1px solid var(--line);padding-left:12px;margin-left:4px}
small,.small,footer,summary,label{font-size:13px;letter-spacing:normal;color:var(--sub)}
button,select{font:inherit;color:inherit;cursor:pointer;background:none;border:0}
button:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #2b86cb;outline-offset:2px}
.controls{gap:20px;font-size:13px;font-weight:600;color:var(--sub)}
.group{background:#edf1f6;padding:3px;gap:1px;border-radius:9px}
.group button,select{border-radius:7px;padding:7px 12px;font-size:14px;font-weight:600;line-height:1.32}
.group button[aria-pressed=true]{background:var(--ink);color:#fff}
.group button:hover:not([aria-pressed=true]){background:white}
select{max-width:100%;border:1px solid #b7c5d0;background:#fff;color:var(--ink)}
h1,h2,h3{letter-spacing:-.036em;line-height:1.14;margin:0;text-wrap:balance}
h1{font-size:clamp(29px,4vw,47px);margin-top:32px}
h2{font-size:24px}
h3{font-size:19px}
p{margin:8px 0 14px;color:var(--sub)}
.intro{font-size:17px;max-width:970px}
.panels,.charts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px;margin-top:16px}
.charts{grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
.charts article{padding:14px 14px 10px;background:#f7f9fc;border-radius:12px}
.charts h3{font-size:16px}
.panels article,section{background:white;border:1px solid var(--line);border-radius:16px}
.panels article{border-top:3px solid var(--color);padding:18px 17px 10px}
.gen{--color:var(--gen);--tint:#e1f3f0}
.slots{--color:var(--slots);--tint:#edebfa}
.hybrid{--color:var(--hybrid);--tint:#fff0e4}
.panels h3,.model{color:var(--color)}
.panels p{min-height:3em;margin-bottom:0}
.model{font-weight:600;white-space:nowrap}
.mark{vertical-align:-1px;margin-right:6px;color:var(--color)}
section{margin:18px 0;padding:23px}
.scroll{overflow:auto}
table{width:100%;border-spacing:0;font-size:14px}
th,td{text-align:right;border-bottom:1px solid var(--rule);padding:10px 8px;white-space:nowrap}
th{font-size:13px;color:var(--sub);font-weight:600}
th:first-child,td:first-child{text-align:left}
tbody tr:last-child td{border-bottom:0}
.scroll th:first-child,.scroll td:first-child{position:sticky;left:0;background:#fff;z-index:1}
.scroll tbody tr:hover td{background:#f5f8fc}
.scroll tbody tr:nth-child(odd):not(:first-child) td{border-top:1px solid var(--line)}
.panels th,.panels td,.charts th,.charts td{padding:6px 3px}
.panels th{padding-top:17px}
.panels td:first-child{color:var(--sub);font-size:13px}
.panels tbody tr:first-child td:not(:first-child){color:var(--color);font-weight:bold;font-size:18px}
.panels tbody tr:last-child td{padding-top:10px}
.chart{width:100%;display:block}
.chart text{font-size:12px;fill:var(--sub)}
.charts table{font-size:13px}
.charts th,.charts td{border-color:var(--line)}
.charts .model{font-size:12px}
.outcomes{display:flex;width:clamp(150px,18vw,220px);height:13px;border-radius:4px;overflow:hidden}
.reject{background:#8294a8}.wrong{background:#c85739}.arguments{background:#d3981d}.hit{background:#128371}
.chip{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}
.routing th:nth-child(3){text-align:left}
.routing th:last-child,.routing td:last-child{border-left:2px solid #d6e0e9;background:#f4f7fb}
.routing td:nth-child(7){color:#006454;font-weight:650}
.note{padding:12px 15px;border-left:3px solid #89a0b9;background:#f5f8fc;font-size:14px;color:#354c64;margin-top:15px}
summary{cursor:pointer;font-weight:650;color:var(--ink)}
details{margin-top:12px}
dl{display:grid;grid-template-columns:auto 1fr;gap:8px 14px;font-size:14px}
dt{font-weight:600}
dd{color:var(--sub);margin:0}
.meter{display:inline-block;width:clamp(55px,12vw,165px);background:#e8eef3;vertical-align:middle;border-radius:3px;overflow:hidden;height:9px}
.meter i{display:block;background:var(--color);height:100%}
.audio th:nth-child(3),.audio td:nth-child(3),.audio th:nth-child(6),.audio td:nth-child(6){border-left:1px solid var(--line)}
.audio th:nth-child(n+3){background:#f2f6fa}
.audio th:nth-child(n+6){background:#e7f2ef}
footer{padding:6px 0 36px}
[hidden]{display:none}
@media(max-width:980px){
 .panels{gap:8px}.panels article{padding:12px}.panels table{font-size:13px}
 .panels tbody tr:first-child td:not(:first-child){font-size:15px}
 .charts{grid-template-columns:1fr}
}
@media(max-width:870px){
 header{position:static}.panels{grid-template-columns:1fr}.panels p{min-height:auto}
 .controls{gap:10px}.group button,select{font-size:13px;padding:6px 9px}
 section{padding:15px}th,td{font-size:13px;padding:9px 6px}
 .charts table{font-size:12px}.charts article{padding:10px 8px}
 .charts .model{font-size:11px}.charts td,.charts th{padding:6px 2px}
 h2{font-size:21px}.intro{font-size:16px}
 label{max-width:100%;gap:6px}dl{grid-template-columns:1fr;gap:4px}dd{margin-bottom:6px}
}
</style></head>
<body>
<header><nav>
<div class="brand"><svg width="30" height="28" viewBox="0 0 30 28" aria-hidden="true">
<path d="M3 11v6 M9 5v18 M15 2v24 M21 8v12 M27 11v6" stroke="#08776c" stroke-width="3.6" stroke-linecap="round" fill="none"/></svg>
Toodles <small>Эксперимент 03</small></div>
<div class="controls">
<div class="group" role="group" aria-label="Язык команд"><button id="ru">Русский</button><button id="en">Английский</button></div>
<label>Инициализация <select id="seed"></select></label>
</div></nav></header>
<main>
<h1>Три способа собрать вызов</h1>
<p class="intro">Главная проверка — сможет ли декодер выбрать новую функцию в знакомой области и верно заполнить все аргументы. Для обучения на синтетических запросах использовали 44 функции. Для проверки оставили 8 новых функций в знакомых областях и 8 в новых.</p>
<div id="summary" class="panels" aria-live="polite"></div>
<p class="small" id="selection"></p>
<section>
<h2>Где теряются вызовы новых функций</h2>
<p id="routeNote"></p>
<div class="scroll" tabindex="0"><table class="routing" aria-label="Исходы на запросах с ожидаемым вызовом новой функции">
<thead><tr><th>Декодер</th><th>Ширина</th><th>Доли исходов · 100 %</th>
<th><i class="chip reject"></i>Отказ</th><th><i class="chip wrong"></i>Другая<br>функция</th>
<th><i class="chip arguments"></i>Ошибка в<br>аргументах</th><th><i class="chip hit"></i>Верный<br>вызов</th>
<th>Диагностика<br>с подсказкой</th></tr></thead>
<tbody id="routing"></tbody></table></div>
<div class="note">Последний столбец показывает отдельный опыт <code>oracle_args</code>. Модели дают только схему правильной функции и отключают отказ. Доля верно восстановленных аргументов в этих условиях нужна только для диагностики и не отражает сквозную точность.</div>
</section>
<section>
<div class="flex">
<h2>Как влияет размер каталога</h2>
<label>Показатель <select id="metric"></select></label>
</div>
<p>Для каждого размера каталога берём одни и те же фразы из проверки новых функций. Остальные инструменты в каталоге взяты из обучающей выборки.</p>
<p class="small" id="metricNote"></p>
<div class="charts" id="charts"></div>
</section>
<section>
<div class="flex">
<h2>Результаты по выборкам</h2>
<label>Выборка <select id="split"></select></label>
</div>
<p id="samples"></p>
<div class="scroll" tabindex="0"><table aria-label="Качество по модели и ширине"><thead id="columns"></thead><tbody id="results"></tbody></table></div>
<div class="note">Имена функций и ключей копируются из схемы по выбранным позициям. Они не поступают в модель как признаки. Проверка переименования показывает, сохраняется ли выбор при одновременной замене идентификаторов.</div>
<details><summary>Как читать показатели</summary><dl id="glossary"></dl></details>
</section>
<section>
<h2>Реальные записи речи</h2>
<p id="source"></p>
<div class="scroll" tabindex="0">
<table class="audio" aria-label="Число верных ответов и ложных вызовов на записях"><thead><tr>
<th>Декодер</th><th>Ширина</th>
<th>Текст<br>все</th><th>Текст<br>команды</th><th>Текст<br>ложные</th>
<th>CTC<br>все</th><th>CTC<br>команды</th><th>CTC<br>ложные</th>
</tr></thead><tbody id="voice"></tbody></table></div>
<p class="small">«Все» учитывает полные совпадения на всей выборке. «Команды» учитывает верную функцию со всеми аргументами на поддерживаемых запросах. «Ложные» показывает, сколько вызовов модель предложила на остальных записях. В обоих режимах источником значений служит наиболее вероятный текст STT. Конец файла задаёт конец реплики.</p>
</section>
<section>
<h2>Время и размер моделей</h2>
<p>Задержка прогретых энкодера и декодера измерена на каталоге из 32 инструментов без распознавания речи, подготовки кандидатов и сборки JSON. p50 обозначает медиану, p95 — 95-й процентиль. В режиме «Среднее» показано среднее двух значений каждого процентиля.</p>
<div class="scroll" tabindex="0"><table aria-label="Время декодирования"><thead><tr>
<th>Декодер</th><th>Ширина</th><th>Параметры</th><th>Обучение, с</th><th>p50, мс</th><th>p95, мс</th><th>Сравнение p95</th>
</tr></thead><tbody id="cost"></tbody></table></div>
</section>
<footer>Toodles · Эксперимент 03 · Данные встроены из results/exp3/metrics.csv и routing.csv. Страница работает без подключения к сети.</footer>
</main>
<script type="application/json" id="data">DATA_JSON</script>
<script>
"use strict";
const $=id=>document.getElementById(id);
const {runs,sizes}=JSON.parse($("data").textContent);
const names={gen:"Генеративный",slots:"Параллельный",hybrid:"Гибридный"};
const methods={
  gen:"Выбирает аргументы по очереди с учётом уже выданных значений.",
  slots:"Для всех полей сразу выбирает источник значения и операцию над ним.",
  hybrid:"Параллельно находит источники значений, затем выбирает операции."
};
const splits={test:"Знакомые функции",unseen:"Новые функции",domains:"Новые области"};
for(const k of sizes) splits["size"+k]="Размер каталога · "+k;
splits.speech_text="Записи · текст STT";
splits.speech_ctc="Записи · распределения CTC";
const metrics={
  exact:["Полное<br>совпадение","Полное совпадение","Верная функция со всеми аргументами или правильный отказ на всех запросах."],
  tool:["Выбор<br>функции","Выбор функции","Правильно выбрана функция или решение об отсутствии вызова. Аргументы здесь не учитываются."],
  call_exact:["Верные<br>вызовы","Верные вызовы","Доля запросов с ожидаемым вызовом, где совпали и функция, и все аргументы."],
  args:["Аргументы","Аргументы","Все аргументы верны среди запросов с ожидаемым вызовом, где модель правильно выбрала функцию."],
  fpr:["Ложные<br>вызовы","Ложные вызовы","Доля фраз без ожидаемого вызова, для которых модель всё же предложила вызов. Здесь лучше меньше."],
  draft:["Черновики","Черновики","Доля фраз, где оба черновика полностью совпали с разметкой для своего префикса."],
  rename:["Без смены<br>решения","Переименование","Доля решений, сохранившихся при замене имён функций и ключей. Стабильное решение может быть ошибочным."]
};
const missing="—";
const fmt=(x,d=0)=>x==null?missing:x.toLocaleString("ru-RU",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=x=>x==null?missing:fmt(100*x,2)+" %";
const ms=x=>x==null?missing:fmt(x,2)+" мс";
const mean=values=>values.length&&values.every(Number.isFinite)?
  values.reduce((a,b)=>a+b,0)/values.length:null;
const unique=values=>[...new Set(values)];
const options=entries=>entries.map(([key,label])=>`<option value="${key}">${label}</option>`).join("");
const widths=[256,512];
let lang, models, seeds;

function symbol(arch,x,y){
  if(arch==="gen") return `<circle cx="${x}" cy="${y}" r="4.3" />`;
  if(arch==="slots") return `<rect x="${x-3.7}" y="${y-3.7}" width="7.4" height="7.4" />`;
  return `<path d="M${x} ${y-5}l5 9h-10z" />`;
}
const label=arch=>`<span class="model ${arch}"><svg width="12" height="12" class="mark" aria-hidden="true" fill="currentColor">${symbol(arch,6,6)}</svg>${names[arch]}</span>`;
const modelCells=m=>`<td>${label(m.arch)}</td><td>${m.width}</td>`;
const score=(m,split,key)=>mean(m.group.map(r=>r?.scores[split]?.[key]));
const cost=(m,key)=>mean(m.group.map(r=>r?.[key]));

function summary(){
  const measures=[
    ["Новые функции",m=>pct(score(m,"unseen","call_exact"))],
    ["Знакомые функции",m=>pct(score(m,"test","call_exact"))],
    ["Новые области",m=>pct(score(m,"domains","call_exact"))],
    ["Ложные на новых",m=>pct(score(m,"unseen","fpr"))],
    ["Задержка p95",m=>ms(cost(m,"p95_ms"))]
  ];
  $("summary").innerHTML=Object.keys(names).map(arch=>{
    const pair=models.filter(m=>m.arch===arch);
    return `<article class="${arch}"><h3>${label(arch)}</h3><p class="small">${methods[arch]}</p>
      <div class="scroll"><table aria-label="${names[arch]}"><thead><tr><th>Ширина</th><th>256</th><th>512</th></tr></thead>
      <tbody>${measures.map(([title,f])=>`<tr><td>${title}</td>${pair.map(m=>`<td>${f(m)}</td>`).join("")}</tr>`).join("")}</tbody>
      </table></div></article>`;
  }).join("");
  const choice=seeds.length>1?"Среднее по инициализациям "+seeds.join(" и "):"Инициализация "+seeds[0];
  $("selection").textContent=choice+". В первых трёх строках учитываются только запросы с ожидаемым вызовом. Ложные вызовы считаем на фразах без ожидаемого действия из выборки новых функций. p95 измеряет время прогретых энкодера и декодера с 32 инструментами без STT. Прочерк означает, что данных нет для одного или нескольких запусков.";
}

function routing(){
  const classes=["reject","wrong","arguments","hit"];
  const outcomes=models.map(m=>["rejected","wrong","arguments"].map(k=>mean(m.group.map(r=>r?.routing[k])))
    .concat(score(m,"unseen","call_exact")));
  const rejects=outcomes.map(row=>row[0]).filter(Number.isFinite);
  const range=rejects.length?
    ` Доля отказов в зависимости от модели и ширины — от ${pct(Math.min(...rejects))} до ${pct(Math.max(...rejects))}.`:"";
  $("routeNote").textContent=`Для ${sampleSizes("unseen")[1]} запросов ожидался вызов новой функции. Каждый запрос относится к одному из четырёх исходов.`+range;
  $("routing").innerHTML=models.map((m,i)=>{
    const values=outcomes[i];
    const stack=values.every(Number.isFinite)?values.map((v,j)=>
      `<i class="${classes[j]}" style="width:${v*100}%"></i>`).join(""):"";
    const oracle=mean(m.group.map(r=>r?.routing.oracle_args));
    return `<tr>${modelCells(m)}<td><div class="outcomes" aria-hidden="true">${stack}</div></td>
      ${values.map(v=>`<td>${pct(v)}</td>`).join("")}<td>${pct(oracle)}</td></tr>`;
  }).join("");
}

function chart(width,metric,ceiling){
  const series=models.filter(m=>m.width===width).map(m=>({
    arch:m.arch, values:sizes.map(size=>score(m,"size"+size,metric))
  }));
  const x=i=>50+i*98, y=value=>193-172*value*100/ceiling;
  const grid=[0,1,2,3,4,5].map(i=>{
    const tick=i*ceiling/5, height=y(tick/100);
    return `<line x1="50" y1="${height}" x2="442" y2="${height}" stroke="#d7e1eb"/>
      <text x="40" y="${height+4}" text-anchor="end">${tick} %</text>`;
  }).join("");
  const ticks=sizes.map((k,i)=>`<text x="${x(i)}" y="215" text-anchor="middle">${k}</text>`).join("");
  const lines=series.map(({arch,values})=>{
    const points=values.map((v,i)=>{
      if(v==null) return "";
      const line=i>0&&values[i-1]!=null?
        `<line x1="${x(i-1)}" y1="${y(values[i-1])}" x2="${x(i)}" y2="${y(v)}" stroke-width="2.1"/>`:"";
      return line+`<g stroke="white" stroke-width="1.1"><title>${names[arch]} · ${sizes[i]} · ${pct(v)}</title>${symbol(arch,x(i),y(v))}</g>`;
    });
    return `<g stroke="var(--${arch})" fill="var(--${arch})">${points.join("")}</g>`;
  }).join("");
  const title=`${metrics[metric][1]} при ширине ${width}`;
  return `<article><h3>Ширина ${width}</h3>
    <svg class="chart" viewBox="0 0 463 226" role="img" aria-label="${title}">${grid}${ticks}${lines}</svg>
    <div class="scroll"><table aria-label="${title}, проценты"><thead><tr><th>Каталог</th>${sizes.map(s=>`<th>${s}</th>`).join("")}</tr></thead>
    <tbody>${series.map(({arch,values})=>`<tr><td>${label(arch)}</td>${values.map(v=>
      `<td>${v==null?missing:fmt(v*100,2)}</td>`).join("")}</tr>`).join("")}</tbody></table></div></article>`;
}
function drawCharts(){
  const metric=$("metric").value;
  const values=models.flatMap(m=>sizes.map(k=>score(m,"size"+k,metric))).filter(Number.isFinite);
  const ceiling=5*Math.ceil(20*Math.max(.05,...values));
  $("metricNote").textContent=metrics[metric][2]+` По горизонтали показано число функций. Шкала по вертикали общая для обоих графиков, от 0 до ${ceiling} %. Значения в таблицах указаны в процентах.`;
  $("charts").innerHTML=widths.map(width=>chart(width,metric,ceiling)).join("");
}

function sampleSizes(split){
  const records=models.flatMap(m=>m.group.map(r=>r?.scores[split])).filter(Boolean);
  return ["n","calls","negative"].map(k=>{
    const values=unique(records.map(r=>r[k]).filter(Number.isFinite));
    if(!values.length) return missing;
    if(values.length===1) return fmt(values[0]);
    return fmt(Math.min(...values))+"–"+fmt(Math.max(...values));
  });
}
function details(){
  const split=$("split").value;
  const [n,calls,neg]=sampleSizes(split);
  $("samples").textContent=`Фраз в выборке — ${n}. С ожидаемым вызовом — ${calls}, без вызова — ${neg}.`;
  $("columns").innerHTML="<tr><th>Декодер</th><th>Ширина</th>"+
    Object.values(metrics).map(([short,title,info])=>`<th title="${info}">${short}</th>`).join("")+"</tr>";
  $("results").innerHTML=models.map(m=>`<tr>${modelCells(m)}${Object.keys(metrics).map(k=>
    `<td>${pct(score(m,split,k))}</td>`).join("")}</tr>`).join("");
}

function audioCell(m,split,rate,den){
  const rows=m.group.map(r=>r?.scores[split]);
  if(!rows.every(row=>row?.[rate]!=null&&row[den]>0)) return missing;
  if(unique(rows.map(row=>row[den])).length>1) return pct(score(m,split,rate));
  const hits=mean(rows.map(row=>Math.round(row[rate]*row[den])));
  return fmt(hits,Number.isInteger(hits)?0:1)+" / "+rows[0][den];
}
function speech(){
  const origin=lang==="ru"?"19 русских записей и GigaAM-v4":"12 английских записей и Zipformer";
  $("source").textContent=`Повторно используем ${origin} из предыдущих экспериментов. В каталоге восемь функций. На тех же записях сравниваем наиболее вероятный текст распознавателя и распределения CTC. Набор слишком мал для оценки качества на живой речи.`+
    (seeds.length>1?" Дробные числа получаются при усреднении запусков.":"");
  $("voice").innerHTML=models.map(m=>`<tr>${modelCells(m)}${["speech_text","speech_ctc"].map(split=>
    `<td>${audioCell(m,split,"exact","n")}</td><td>${audioCell(m,split,"call_exact","calls")}</td>
     <td>${audioCell(m,split,"fpr","negative")}</td>`).join("")}</tr>`).join("");
}
function timings(){
  const max=Math.max(.001,...models.map(m=>cost(m,"p95_ms")??0));
  $("cost").innerHTML=models.map(m=>{
    const p95=cost(m,"p95_ms");
    const bar=p95==null?"":`<span class="meter" aria-hidden="true"><i class="${m.arch}" style="width:${100*p95/max}%"></i></span>`;
    return `<tr>${modelCells(m)}<td>${fmt(cost(m,"params"))}</td><td>${fmt(cost(m,"train_s"),1)}</td>
      <td>${fmt(cost(m,"p50_ms"),3)}</td><td>${fmt(p95,3)}</td><td>${bar}</td></tr>`;
  }).join("");
}

const available=()=>unique(runs.filter(r=>r.lang===lang).map(r=>r.seed)).sort((a,b)=>a-b);
function draw(){
  seeds=$("seed").value==="mean"?available():[Number($("seed").value)];
  models=Object.keys(names).flatMap(arch=>widths.map(width=>({
    arch,width,group:seeds.map(seed=>runs.find(r=>r.lang===lang&&r.seed===seed&&r.arch===arch&&r.width===width))
  })));
  summary();
  routing();
  drawCharts();
  details();
  speech();
  timings();
}
function language(next){
  lang=next;
  for(const id of ["ru","en"]) $(id).setAttribute("aria-pressed",id===lang);
  const old=$("seed").value;
  const groups=available().map(seed=>[String(seed),seed]);
  if(groups.length>1) groups.unshift(["mean","Среднее"]);
  $("seed").innerHTML=options(groups);
  $("seed").value=groups.some(([key])=>key===old)?old:groups[0][0];
  draw();
}
for(const id of ["ru","en"]){
  $(id).hidden=!runs.some(r=>r.lang===id);
  $(id).onclick=()=>language(id);
}
$("metric").innerHTML=options(Object.entries(metrics)
  .filter(([k])=>runs.some(r=>sizes.some(size=>r.scores["size"+size]?.[k]!=null)))
  .map(([k,[,title]])=>[k,title]));
if(!$("metric").innerHTML) $("metric").innerHTML=options([["call_exact","Верные вызовы"]]);
if($("metric").innerHTML.includes('"call_exact"')) $("metric").value="call_exact";
$("split").innerHTML=options(Object.entries(splits));
$("split").value="unseen";
$("glossary").innerHTML=Object.values(metrics).map(([,title,info])=>`<dt>${title}</dt><dd>${info}</dd>`).join("");
$("metric").onchange=drawCharts;
$("split").onchange=details;
$("seed").onchange=draw;
language($("ru").hidden?"en":"ru");
</script></body></html>
"""


def main():
    directory = Path(__file__).resolve().parents[1] / "results" / "exp3"
    with ((directory / "metrics.csv").open(encoding="utf-8", newline="") as stream,
          (directory / "routing.csv").open(encoding="utf-8", newline="") as routing):
        page = render(csv.DictReader(stream), csv.DictReader(routing))
    (directory / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()

