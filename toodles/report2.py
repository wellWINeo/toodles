"""Build the standalone experiment 2 report with python -m toodles.report2."""
import csv
import json
from pathlib import Path


# Keep the report runnable without MLX, model files or a local server.
ARMS = ("base", "reset", "carry", "reset_new", "carry_new",
        "reset1", "carry1", "reset2", "carry2", "reset4", "carry4",
        "reset_auto", "carry_auto", "base_final", "reset_final", "carry_final", "carry_half")
SEEDS = (71, 72)
SCHEDULES = ("aligned", "single", "two", "random3", "five", "word")
TEST = {
    "n": (*SCHEDULES, "robust", "changed", "drafts", "text", "hard"),
    "corrections": ("corrected", "robust_corrected"),
    "cancels": ("cancel_calls",),
    "negatives": ("false_calls", "any_false_calls"),
    "transfer_n": tuple("transfer_" + k for k in (*SCHEDULES, "robust", "changed", "text", "hard")),
}
VOICE = {
    "n": ("exact", "double_exact", "single_exact", "greedy_exact"),
    "negatives": ("false_calls", "double_false_calls", "single_false_calls", "greedy_false_calls"),
    "total": ("double_changed", "single_changed"),
}


def read_scores(rows, voice=False):
    """Check that means can be formed over the same examples in both runs."""
    schema = VOICE if voice else TEST
    data, sizes = {}, {}
    for row in rows:
        lang = row["lang"]
        key = f"{lang}-{row['arm']}-{int(row['seed'])}"
        if key in data:
            raise ValueError(f"Duplicate row for {key}")
        counts = {k: int(row[k]) for k in schema if k != "total"}
        if voice:
            counts["total"] = counts["n"] + counts["negatives"]
        if counts != sizes.setdefault(lang, counts.copy()) or min(counts.values()) <= 0:
            raise ValueError(f"Inconsistent sample sizes for {key}")
        for denominator, fields in schema.items():
            for field in fields:
                counts[field] = int(row[field])
                if not 0 <= counts[field] <= counts[denominator]:
                    raise ValueError(f"Invalid {field} for {key}")
        if not voice:
            for prefix in ("", "transfer_"):
                if counts[prefix + "robust"] > min(counts[prefix + k] for k in SCHEDULES):
                    raise ValueError(f"Impossible robustness score for {key}")
            for field in ("depth", "p50_ms", "p95_ms", "params", "seconds"):
                counts[field] = float(row[field])
        data[key] = counts
    expected = {f"{lang}-{arm}-{seed}" for lang in ("ru", "en") for arm in ARMS for seed in SEEDS}
    if set(data) != expected:
        raise ValueError(f"Expected 68 runs. Missing {expected - set(data)}, extra {set(data) - expected}")
    return data


def render(runs, voice):
    data = {"arms": ARMS, "seeds": SEEDS,
            "test": read_scores(runs), "voice": read_scores(voice, voice=True)}
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return PAGE.replace("DATA_JSON", encoded.replace("<", r"\u003c"))


PAGE = r"""<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toodles · Устойчивость разбора команд</title>
<style>
:root{--ink:#172e42;--sub:#506479;--line:#dce4ec;--sim:#08776c;--held:#6055af;--real:#a34a15}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:#f5f7fa;font:15px/1.53 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main,nav{width:min(1200px,94%);margin:auto}
header{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:4}
nav,.flex,.controls,.group,.brand{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
nav,.flex{justify-content:space-between}
nav{padding:13px 0}
.brand{font-weight:760;font-size:21px;letter-spacing:-.7px;gap:9px}
.brand small{border-left:1px solid var(--line);padding-left:12px;margin-left:4px}
small,.small,footer,summary{font-size:13px;letter-spacing:normal;color:var(--sub)}
button,select{font:inherit;color:inherit;cursor:pointer;background:none;border:0}
button:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #2b86cb;outline-offset:2px}
.controls{gap:20px;font-size:13px;font-weight:600;color:var(--sub)}
.group{background:#edf1f6;padding:3px;gap:1px;border-radius:9px}
.group button,select{border-radius:7px;padding:7px 12px;font-size:14px;font-weight:600;line-height:1.32}
.group button[aria-pressed=true]{background:var(--ink);color:white}
.group button:hover:not([aria-pressed=true]){background:white}
select{max-width:100%;border:1px solid #b7c5d0;background:#fff}
h1,h2,h3{letter-spacing:-.036em;line-height:1.14;margin:0}
h1{font-size:clamp(29px,4vw,47px);max-width:950px;margin-top:32px;text-wrap:balance}
h2{font-size:24px}
h3{font-size:18px}
p{margin:8px 0 14px;color:var(--sub)}
.intro{font-size:17px;max-width:940px}
.sets{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:22px 0}
.sets article{background:var(--tint);border-radius:12px;padding:17px 19px}
.sets p{font-size:14px;margin-bottom:0}
.sets h3,.metric{color:var(--color)}
.sim{--color:var(--sim);--tint:#e1f3f0}
.held{--color:var(--held);--tint:#edebfa}
.real{--color:var(--real);--tint:#fff0e4}
section{margin:20px 0;padding:24px;background:white;border-radius:16px;border:1px solid var(--line)}
#custom{margin:12px 0}
.scroll{overflow:auto}
table{width:100%;border-spacing:0;font-size:14px}
th,td{text-align:right;border-bottom:1px solid #e8edf2;padding:9px 10px}
th{font-weight:600;font-size:13px;color:var(--sub)}
th:first-child,td:first-child{text-align:left;white-space:nowrap;position:sticky;left:0;z-index:2;background:white}
tbody tr:hover td{background:#f0f5fa}
tbody tr:last-child td{border-bottom:0}
code{font:13px ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--ink)}
.arrow{margin:0 7px;color:#8395a7}
.chart{margin-top:7px}
.chart th,.chart td{padding:10px 12px}
.chart button{padding:0;text-align:left;width:100%}
.chart button[aria-pressed=true] code{font-weight:bold}
.chart button:hover code{text-decoration:underline}
.chart td:first-child:has([aria-pressed=true]){box-shadow:inset 3px 0 var(--ink);background:#f5f8fc}
.chart th:not(:first-child){color:var(--color);text-align:left;background:var(--tint)}
.chart td:not(:first-child){width:25%;min-width:220px}
.measure,.scale{display:grid;grid-template-columns:1fr 62px;align-items:center;gap:7px}
.scale{font-size:11px;color:var(--sub);margin-top:3px}
.scale span{display:flex;justify-content:space-between;font-weight:400}
.scale i{font-style:normal}
.measure b{color:var(--color);white-space:nowrap}
.axis{position:relative;height:20px;background:linear-gradient(to right,#d1dce6,#d1dce6) center/100% 1px no-repeat;margin:0 3px}
.axis:before{content:"";position:absolute;background:#93a5b7;left:50%;height:100%;width:1px}
.bar{position:absolute;background:var(--color);opacity:.77;height:8px;top:6px;border-radius:2px}
.dot{display:inline-block;width:8px;height:8px;border:1.5px solid var(--ink);border-radius:50%;background:white}
.axis .dot{position:absolute;transform:translate(-50%,6px)}
.fill{background:var(--ink)}
.legend{margin-top:12px}
.legend .dot{margin-left:7px}
.hint{padding:11px 15px;border-left:3px solid #89a0b9;background:#f5f8fc;font-size:14px;color:#354c64}
#grid th button{font:inherit;color:inherit;padding:0;white-space:nowrap;text-align:inherit}
#grid th button:hover{text-decoration:underline}
#grid th.metric{background:var(--tint,#f6f8fb)}
#grid td{white-space:nowrap}
#grid td.sorted{font-weight:700;background:var(--tint,#eff4fa)}
#grid td.metric{border-left:1px solid #eef2f6}
#grid td span{font-size:12px;color:var(--sub)}
details{margin-top:16px}
summary{font-weight:650;cursor:pointer;color:var(--ink)}
details p{font-size:14px;margin-bottom:0}
footer{padding:6px 0 38px}
[hidden]{display:none}
@media(max-width:870px){
 header{position:static}.sets{grid-template-columns:1fr;gap:7px}.sets article{padding:12px 15px}
 .sets p{margin-top:4px}.controls{gap:8px}.group button{font-size:13px;padding:6px 9px}
 section{padding:16px}
 .chart td:first-child,.chart th:first-child{padding:6px;white-space:normal}
 .chart th:first-child{min-width:106px}
 .chart td:first-child code{font-size:12px}
 .chart td:first-child code{display:block}.chart td:first-child .arrow{display:none}
 .chart td:first-child code:last-child:before{content:"→ "}
 .chart td:not(:first-child){min-width:202px}
}
</style></head>
<body>
<header><nav>
<div class="brand"><svg width="30" height="28" viewBox="0 0 30 28" aria-hidden="true">
<path d="M3 11v6 M9 5v18 M15 2v24 M21 8v12 M27 11v6" stroke="#08776c" stroke-width="3.6" stroke-linecap="round" fill="none"/></svg>
Toodles <small>Эксперимент 02</small></div>
<div class="controls">
<div class="group" role="group" aria-label="Язык команд"><button id="ru">Русский</button><button id="en">Английский</button></div>
<div class="group" role="group" aria-label="Инициализация"><button id="both">Среднее</button><button id="s71">71</button><button id="s72">72</button></div>
</div></nav></header>
<main>
<h1>Как границы пакетов влияют на разбор команд</h1>
<p class="intro">Одну фразу подаём модели разными порциями. Проверяем, правильно ли она выбирает инструмент и все аргументы, учитывает исправления и отказывается от лишних вызовов.</p>
<div class="sets" id="sets"></div>
<section>
<div class="flex"><h2>Что даёт одно изменение</h2>
<select id="factor" aria-label="Какое изменение проверить"></select></div>
<div class="flex" id="custom" hidden><div>
<select id="before" aria-label="Исходный вариант"></select> → <select id="after" aria-label="Новый вариант"></select>
</div></div>
<p id="hypothesis"></p>
<div class="scroll" tabindex="0"><table class="chart" aria-label="Разницы между вариантами"><thead id="axes"></thead><tbody id="effects"></tbody></table></div>
<p class="small legend" id="legend"></p>
<div id="observation" class="hint" aria-live="polite"></div>
<details><summary>Как устроены 17 вариантов</summary>
<p><code>base</code> обрабатывает накопленный вход без памяти полей. <code>reset</code> создаёт состояние полей заново на каждом пакете, <code>carry</code> сохраняет его до следующего пакета.</p>
<p>По умолчанию поля читают весь префикс один раз. Варианты <code>_new</code> при первом обновлении читают только новые позиции. Цифры 1, 2 и 4 обозначают дополнительные уточнения. У <code>_auto</code> модель выбирает от нуля до двух уточнений. Порог настроен на валидационной выборке с целью приблизиться к одному уточнению в среднем.</p>
<p><code>_final</code> обучается только на итоговых решениях. Остальные варианты учатся также на размеченных черновиках. У <code>carry_half</code> доля сохраняемого состояния всегда равна 0,5.</p>
</details>
</section>
<section>
<div class="flex"><h2>Результаты по вариантам</h2>
<div id="tabs" class="group" role="group" aria-label="Показатели">
<button id="overview">Обзор</button><button id="packets">Разбиения</button><button id="transfer">Перенос</button>
<button id="input">Вход</button><button id="cases">Сценарии</button><button id="speech">Записи</button><button id="cost">Вычисления</button>
</div></div>
<p id="description"></p>
<div class="scroll" tabindex="0"><table id="grid" aria-label="Значения по вариантам"><thead id="head"></thead><tbody id="body"></tbody></table></div>
<p class="small" id="note"></p>
</section>
<footer>Toodles · 17 вариантов × 2 языка × 2 инициализации · Данные встроены из results/exp2/runs.csv и voice.csv. Конец записи служит сигналом завершения речи. Автоматическое определение конца фразы здесь не проверялось.</footer>
</main>
<script type="application/json" id="data">DATA_JSON</script>
<script>
"use strict";
const $=id=>document.getElementById(id);
const {arms,seeds,test,voice}=JSON.parse($("data").textContent);
const number=(n,d=0)=>n.toLocaleString("ru-RU",{minimumFractionDigits:d,maximumFractionDigits:d});
const count=n=>number(n, Number.isInteger(n)?0:1);
const percent=(n,total)=>number(100*n/total,2)+" %";
const signed=(n,speech)=>(n>0?"+":"")+(speech?count(n):number(n,2));
const average=values=>values.reduce((a,b)=>a+b,0)/values.length;
const options=values=>values.map(v=>`<option value="${v}">${v}</option>`).join("");
const pressed=(ids,active)=>ids.forEach(id=>$(id).setAttribute("aria-pressed",id===active));
let lang="ru", start="both", tab="overview", sortKey="", descending=true;
let selected, run, audio, pairIndex=0;

const factors=[
  ["Перенос памяти между пакетами",
    "Слева поля создаются заново. Справа модель сохраняет их состояние. В каждой паре способ чтения и число доступных уточнений совпадают.",
    ["","1","2","4","_auto","_new","_final"].map(s=>["reset"+s,"carry"+s])],
  ["Добавление полей",
    "Сравниваем модель без полей и модель, которая заново заполняет поля инструмента и аргументов при каждом обновлении.",
    [["base","reset"],["base_final","reset_final"]]],
  ["Чтение новых позиций",
    "После изменения поля читают только новые позиции. Энкодер по-прежнему видит всю доступную часть фразы.",
    [["reset","reset_new"],["carry","carry_new"]]],
  ["Дополнительные уточнения",
    "К одному обязательному обновлению добавляем 1, 2 или 4 уточнения с теми же весами. Каждый раз поля заново читают весь префикс.",
    ["reset","carry"].flatMap(m=>[1,2,4].map(d=>[m,m+d]))],
  ["Адаптивная остановка",
    "Слева всегда одно уточнение. Справа модель выбирает от нуля до двух. Фактическое число уточнений и время обновления приведены во вкладке «Вычисления».",
    [["reset1","reset_auto"],["carry1","carry_auto"]]],
  ["Обучение на черновиках",
    "Справа добавляем обучение на двух промежуточных ответах для фраз с размеченными границами. Данные и схема разбиения сохраняются.",
    ["base","reset","carry"].map(m=>[m+"_final",m])],
  ["Обучаемая доля памяти",
    "Сравниваем постоянную долю сохраняемого состояния 0,5 с долей, которую модель учится выбирать.",
    [["carry_half","carry"]]],
  ["Своя пара","Выберите исходный и новый варианты. Если меняются несколько условий, выделить вклад каждого по этой паре нельзя."]
];

function meanRows(source){
  return Object.fromEntries(arms.map(arm=>{
    const rows=selected.map(seed=>source[lang+"-"+arm+"-"+seed]);
    return [arm,Object.fromEntries(Object.keys(rows[0]).map(k=>[k,average(rows.map(row=>row[k]))]))];
  }));
}

function drawEffects(){
  const [,description,presets]=factors[Number($("factor").value)];
  const pairs=presets??[[$("before").value,$("after").value]];
  $("custom").hidden=Boolean(presets);
  $("hypothesis").textContent=description;
  const metrics=[
    ["sim","Симуляция","п. п.",(t,v)=>100*t.robust/t.n],
    ["held","Новые шаблоны","п. п.",(t,v)=>100*t.transfer_robust/t.transfer_n],
    ["real","Команды по CTC","шт.",(t,v)=>v.exact]
  ];
  const effects=pairs.map(([a,b])=>metrics.map(([,,,value])=>selected.map(seed=>{
    const score=arm=>{
      const key=lang+"-"+arm+"-"+seed;
      return value(test[key],voice[key]);
    };
    return score(b)-score(a);
  })));
  const limit=indices=>Math.ceil(Math.max(1,...effects.flatMap(row=>indices.flatMap(i=>row[i])).map(Math.abs)));
  const pp=limit([0,1]), bounds=[pp,pp,limit([2])];
  $("axes").innerHTML=`<tr><th>Исходный → новый</th>`+metrics.map(([cls,label,unit],i)=>
    `<th class="${cls}">${label}<div class="scale"><span>−${bounds[i]}<i>0</i>+${bounds[i]}</span>${unit}</div></th>`
  ).join("")+"</tr>";
  function chart(values,i){
    const shift=v=>50*v/bounds[i], center=shift(average(values));
    const label=v=>signed(v,i===2);
    const title=values.map((v,k)=>selected[k]+" · "+label(v)).join(" / ");
    const marks=values.length===1?"":values.map((v,k)=>
      `<i class="dot ${k?"fill":""}" style="left:${50+shift(v)}%"></i>`).join("");
    return `<td class="${metrics[i][0]}" title="${title}">
      <div class="measure"><div class="axis" aria-hidden="true">
      <span class="bar" style="left:${Math.min(50,50+center)}%;width:${Math.abs(center)}%"></span>${marks}
      </div><b>${label(average(values))}</b></div></td>`;
  }
  $("effects").innerHTML=pairs.map(([a,b],i)=>
    `<tr><td><button data-index="${i}" aria-pressed="${i===pairIndex}"><code>${a}</code><span class="arrow">→</span><code>${b}</code></button></td>${effects[i].map(chart).join("")}</tr>`
  ).join("");
  const key=selected.length===2?
    'Полоса показывает среднее. Точки показывают разницу для каждой инициализации <span class="dot"></span> 71 <span class="dot fill"></span> 72.':
    "Инициализация "+selected[0]+".";
  $("legend").innerHTML="Положительная разница означает больше верных ответов. "+key+
    " В первых двух столбцах учитываются фразы с верным ответом при всех шести разбиениях. На записях считаем верные команды при исходной подаче."+
    (pairs.length>1?" Выберите пару в первом столбце, чтобы увидеть исходные значения.":"");
  const [a,b]=pairs[pairIndex], row=arm=>run[arm], v=arm=>audio[arm];
  const change=fn=>fn(a)+" → "+fn(b);
  $("observation").innerHTML=`<code>${a} → ${b}</code> · Верно при всех разбиениях
    <b>${change(x=>percent(row(x).robust,row(x).n))}</b> на знакомых шаблонах и
    <b>${change(x=>percent(row(x).transfer_robust,row(x).transfer_n))}</b> на новых.
    На записях верных команд <b>${change(x=>count(v(x).exact))}</b> из ${v(a).n},
    ложных вызовов <b>${change(x=>count(v(x).false_calls))}</b> из ${v(a).negatives}.`;
}

// A column identifies its source, denominator and unit. Only the two
// synthetic sets use percentages. Audio columns retain the raw counts.
const sim=(key,title,den="n")=>({key,title,den,cls:"sim"});
const held=(key,title)=>({key:"transfer_"+key,title,den:"transfer_n",cls:"held"});
const real=(key,title,den="n")=>({key:"voice_"+key,field:key,title,den,cls:"real"});
const cost=(key,title,precision)=>({key,title,precision,cls:""});
const robust=sim("robust","Верно<br>во всех 6");
const aligned=sim("aligned","По<br>разметке");
const changed=sim("changed","Итог<br>менялся");
const exact=real("exact","Верно<br>CTC");
const falseCalls=real("false_calls","Ложные<br>CTC","negatives");
const p95=cost("p95_ms","p95<br>мс",3);
const schedules=[aligned,sim("single","Всё<br>сразу"),sim("two","2<br>случайных"),
  sim("random3","3<br>случайных"),sim("five","До 5<br>равномерно"),sim("word","По<br>слову"),robust,changed];
const tabs={
  overview:[aligned,robust,changed,held("aligned","Новые<br>разметка"),
    held("robust","Новые<br>во всех 6"),exact,falseCalls,p95],
  packets:schedules,
  transfer:schedules.map(c=>held(c.key,c.title)),
  input:[sim("text","Текст"),sim("hard","Одно слово"),sim("aligned","Распределение"),
    held("text","Новые<br>текст"),held("hard","Новые<br>одно слово"),held("aligned","Новые<br>распределение")],
  cases:[sim("drafts","Оба черновика<br>верны"),sim("corrected","Верно после<br>поправки","corrections"),
    sim("robust_corrected","Поправка<br>во всех 6","corrections"),sim("cancel_calls","Вызов после<br>отмены","cancels"),
    sim("false_calls","Ложные<br>вызовы","negatives"),sim("any_false_calls","Ложный хотя<br>бы в 1 из 6","negatives")],
  speech:[exact,real("double_exact","Верно<br>парами"),real("single_exact","Верно<br>сразу"),real("greedy_exact","Верно<br>текст"),
    falseCalls,real("double_false_calls","Ложные<br>парами","negatives"),real("single_false_calls","Ложные<br>сразу","negatives"),
    real("greedy_false_calls","Ложные<br>текст","negatives"),real("double_changed","Смена<br>парами","total"),
    real("single_changed","Смена<br>сразу","total")],
  cost:[cost("params","Параметры",0),cost("depth","Уточнения",2),cost("p50_ms","p50<br>мс",3),p95,cost("seconds","Обучение<br>с",1)]
};
function drawTable(){
  const t=run.base, v=audio.base;
  const breakdown="Во время обучения модель получала максимум три пакета. В колонке «Верно во всех 6» каждая фраза засчитывается только при шести верных решениях.";
  const descriptions={
    overview:"В симуляции и на новых шаблонах сравниваем разметку из трёх частей с требованием верного решения при всех шести разбиениях. Отдельно считаем случаи, когда итог менялся хотя бы раз. Даже постоянное решение бывает ошибочным.",
    packets:"Знакомые шаблоны. Во всех режимах одинаковые слова, шум и эталон. "+breakdown,
    transfer:"Отложенные шаблоны. Только симуляция на новых сочетаниях слов. "+breakdown,
    input:"Вход на трёх размеченных частях. Сравниваем исходный текст, одно наиболее вероятное слово на каждой позиции и полное распределение вероятностей. Вторая тройка столбцов относится к новым шаблонам.",
    cases:`В тесте ${t.n} фраз, из них ${t.corrections} с поправкой и ${t.negatives} без ожидаемого вызова, включая ${t.cancels} отмены. Если число разбиений не указано, используем три размеченные части.`,
    speech:"CTC передаёт распределения от распознавателя. Затем те же пакеты объединяем попарно или подаём все сразу. В режиме «Текст» используем текущую расшифровку. «Смена» означает отличие ответа от исходного CTC на любой записи.",
    cost:"Время одного обновления модели для одной фразы, без распознавания речи и определения её конца. p50 обозначает медиану, p95 — 95-й процентиль. Уточнения усреднены по обновлениям на тесте с размеченными границами."
  };
  $("description").textContent=descriptions[tab];
  pressed(Object.keys(tabs),tab);
  const columns=[{key:"arm",title:"Вариант",cls:""},...tabs[tab]];
  const sorted=columns.find(c=>c.key===sortKey);
  const value=(c,arm)=>{
    const data=c.field?audio[arm]:run[arm];
    const raw=data[c.field??c.key];
    return c.den&&!c.field?100*raw/data[c.den]:raw;
  };
  const names=[...arms];
  if(sorted) names.sort((a,b)=>(descending?-1:1)*(sortKey==="arm"?a.localeCompare(b):value(sorted,a)-value(sorted,b)));
  $("head").innerHTML="<tr>"+columns.map(c=>{
    const active=c===sorted;
    return `<th class="${c.cls} metric" aria-sort="${active?(descending?"descending":"ascending"):"none"}">
      <button data-key="${c.key}">${c.title}${active?(descending?" ↓":" ↑"):""}</button></th>`;
  }).join("")+"</tr>";
  $("body").innerHTML=names.map(arm=>"<tr>"+columns.map(c=>{
    if(c.key==="arm") return `<td><code>${arm}</code></td>`;
    const raw=value(c,arm);
    const text=c.field?count(raw)+"<span> / "+v[c.den]+"</span>":
      c.den?number(raw,2)+" %":number(raw,c.precision);
    const title=c.den&&!c.field?` title="${count(run[arm][c.key])} из ${t[c.den]}"`:"";
    return `<td class="${c.cls} ${c.cls?"metric":""} ${c===sorted?"sorted":""}"${title}>${text}</td>`;
  }).join("")+"</tr>").join("");
  const source=selected.length===2?
    "Среднее двух запусков на одних и тех же фразах. Две инициализации дают лишь предварительную оценку.":
    "Инициализация "+selected[0]+".";
  $("note").textContent=source+" Нажмите на заголовок, чтобы отсортировать строки. Третье нажатие восстановит исходный порядок.";
}
function draw(){
  selected=start==="both"?seeds:[Number(start.slice(1))];
  run=meanRows(test);
  audio=meanRows(voice);
  pressed(["ru","en"],lang);
  pressed(["both","s71","s72"],start);
  const t=run.base,v=audio.base;
  const recognition=lang==="ru"?"GigaAM-v4":"Zipformer";
  $("sets").innerHTML=`<article class="sim"><h3>Симуляция · ${t.n} фраз</h3>
    <p>Новые фразы из знакомых шаблонов. Модель получает искусственные распределения вероятностей слов. Считаем долю верных итогов.</p></article>
    <article class="held"><h3>Новые шаблоны · ${t.transfer_n} фраз</h3>
    <p>Та же симуляция на отложенных семействах фраз. Проверяем, переносится ли навык на новые сочетания знакомых слов.</p></article>
    <article class="real"><h3>Записи речи · ${v.total} фраз</h3>
    <p>${recognition} передаёт вероятности по CTC. Поддерживаемых команд — ${v.n}, остальных фраз — ${v.negatives}. Выборка мала для обобщений.</p></article>`;
  drawEffects();
  drawTable();
}
$("factor").innerHTML=factors.map(([title],i)=>`<option value="${i}">${title}</option>`).join("");
$("factor").value="0";
$("before").innerHTML=$("after").innerHTML=options(arms);
$("before").value="reset";
$("after").value="carry";
for(const id of ["factor","before","after"]) $(id).onchange=()=>{pairIndex=0; drawEffects()};
$("effects").onclick=e=>{
  const button=e.target.closest("button");
  if(!button) return;
  pairIndex=Number(button.dataset.index);
  drawEffects();
  $("effects").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
};
for(const id of ["ru","en"]) $(id).onclick=()=>{lang=id; draw()};
for(const id of ["both","s71","s72"]) $(id).onclick=()=>{start=id; draw()};
for(const id of Object.keys(tabs)) $(id).onclick=()=>{tab=id; sortKey=""; drawTable()};
$("head").onclick=e=>{
  const key=e.target.closest("button")?.dataset.key;
  if(!key) return;
  if(sortKey!==key){sortKey=key;descending=true}
  else if(descending) descending=false;
  else sortKey="";
  drawTable();
};
draw();
</script></body></html>
"""


def main():
    directory = Path(__file__).resolve().parents[1] / "results" / "exp2"
    with ((directory / "runs.csv").open(encoding="utf-8", newline="") as runs,
          (directory / "voice.csv").open(encoding="utf-8", newline="") as voice):
        html = render(csv.DictReader(runs), csv.DictReader(voice))
    (directory / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()

