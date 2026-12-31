"""Build the offline report from the two main evaluation files."""
import csv
import json
from pathlib import Path


def load(directory):
    with (directory / "runs.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    speech = json.loads((directory / "speech.json").read_text(encoding="utf-8"))
    variants = "base slots recurrent recent local dynamic adaptive free anchor".split()
    runs = {}
    for row in rows:
        key = row["name"]
        if key in runs or key != f"{row['lang']}-{row['variant']}-{row['seed']}":
            raise ValueError(f"Incorrect or duplicate run {key}")
        examples = speech[key]
        pos = [s for s in examples if s["expected"]["status"] == "call"]
        neg = [s for s in examples if s["expected"]["status"] != "call"]
        checks = {"real_n": len(pos), "real_neg": len(neg),
                  "real_false": sum(s["ctc"]["status"] == "call" for s in neg)}
        for mode in ("ctc", "greedy", "reference_prediction"):
            checks["real_" + mode] = sum(s[mode] == s["expected"] for s in pos)
        if any(int(row[k]) != v for k, v in checks.items()):
            raise ValueError(f"Inconsistent recording scores for {key}")
        runs[key] = dict(row, examples=examples)
    expected = {f"{lang}-{v}-{seed}" for lang in ("ru", "en")
                for v in variants for seed in (41, 42)}
    if set(runs) != expected or set(speech) != expected:
        raise ValueError("Expected the complete main series, 9 variants × 2 languages × 2 seeds")
    return {"runs": runs, "variants": variants}


PAGE = r"""<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Toodles · Опыт с памятью полей</title>
<style>
:root{--ink:#172e37;--muted:#526773;--teal:#086760;--mist:#e1f3ed;--rule:#d8e2e4;--rust:#9b4026}
*{box-sizing:border-box}
body{margin:0;background:#f5f8f8;color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{width:min(1130px,94%);margin:0 auto 54px}
header,.flex,.switch{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{padding:22px 0;border-bottom:1px solid var(--rule)}
.brand{font-size:21px;letter-spacing:-.7px;font-weight:760}
.brand span,.tag{font-size:12px;letter-spacing:1.6px;text-transform:uppercase;color:var(--teal);font-weight:700}
.brand span{margin-left:14px}
button,select{font:inherit;color:inherit;cursor:pointer;background:white;border:1px solid #becbce;border-radius:8px;padding:7px 13px}
button:hover,select:hover{border-color:var(--teal)}
button[aria-pressed=true]{color:white;background:var(--teal);border-color:var(--teal)}
.switch{gap:4px;font-size:14px;font-weight:600}
h1,h2,h3{letter-spacing:-.035em;line-height:1.13}
h1{font-size:clamp(31px,4vw,47px);margin:32px 0 8px}
h2{font-size:25px;margin:6px 0}
h3{font-size:19px;margin:0}
p{margin:8px 0 14px;color:var(--muted)}
small,footer{font-size:13px;color:var(--muted)}
section,.card{background:white;border:1px solid var(--rule);border-radius:16px;padding:22px;margin-top:18px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.card{margin-top:5px}
.card b{display:block;font-size:33px;font-weight:660;letter-spacing:-1px;margin:6px 0 0}
.card:first-child{background:var(--mist);border-color:#bcdfd5}
.card:last-child b,.warn{color:var(--rust)}
.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}
th,td{text-align:right;border-bottom:1px solid var(--rule);padding:9px 10px;white-space:nowrap}
th{font-size:13px;font-weight:600;color:var(--muted)}
th:first-child,td:first-child,.trace td,.trace th{text-align:left}
tbody tr:last-child td{border-bottom:0}
.chosen{background:#edf8f4}
.cell{background:transparent;padding:3px 7px;font-size:14px;border:1px solid transparent;border-radius:5px;font-weight:650}
.bar{min-width:115px;position:relative}
.bar:before{content:"";position:absolute;inset:10px auto 10px 0;width:var(--w);border-radius:4px;background:#d6e5f5}
.bar span{position:relative}
.details{margin:14px 0 0;font-size:14px}
.modes{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin-top:12px}
.modes span{font-size:14px}
.modes strong{float:right;font-variant-numeric:tabular-nums}
.track{background:#e2ebec;border-radius:4px;overflow:hidden;height:8px;margin-top:8px}
.track div{background:#148275;height:100%}
.modes>div:nth-child(n+3) .track div{background:#4975a3}
details{margin:18px 0;font-size:14px;color:var(--muted)}
summary{cursor:pointer;color:var(--teal);font-weight:600}
select{max-width:100%;min-width:0;font-size:15px}
.callout{padding:13px 15px;background:#f3f6f7;border-radius:10px;margin:16px 0}
code{font:14px/1.45 ui-monospace,monospace;overflow-wrap:anywhere}
.good{color:var(--teal)}
.trace td{white-space:normal;vertical-align:top}
.trace td:nth-child(2){min-width:170px;width:40%}
.trace td:first-child{white-space:nowrap;color:var(--muted)}
footer{margin-top:22px}
@media(max-width:680px){section,.card{padding:14px}.cards{grid-template-columns:1fr;gap:4px}.modes{grid-template-columns:repeat(2,1fr)}.card b{font-size:26px}.brand span{display:block;margin:4px 0}.trace{min-width:580px}}
</style></head>
<body><main>
<header><div class="brand">Toodles <span>Эксперимент 01</span></div>
<div class="switch" aria-label="Языковой трек">
<button id="ru" lang="ru">Русский</button><button id="en">Английский</button>
</div></header>
<h1>Как память влияет на разбор команд</h1>
<p>Девять вариантов трансформера, два запуска на каждом языке. В симуляции проверяем целый вызов или его отсутствие. На записях отдельно считаем правильные команды и ложные срабатывания.</p>
<div class="callout" id="finding"></div>
<div class="flex"><strong id="active"></strong><small>По умолчанию выбран первый в таблице запуск с лучшей оценкой на валидации</small></div>
<div class="cards" id="cards" aria-live="polite"></div>

<section>
<div class="tag">01 · Симуляция</div>
<h2>Что получает трансформер</h2>
<p>Каждый запуск проверен на 512 фразах. «Текст» содержит исходные слова, Soft передаёт вероятности искусственно искажённых слов, Hard оставляет только самое вероятное слово. Все три режима используют три фрагмента.</p>
<p>Single подаёт весь мягкий вход сразу. Shifted использует те же данные, но проводит границы после первого слова и перед последним.</p>
<div id="modes" class="modes"></div>
<p class="details" id="difference"></p>
<details><summary>Чем отличаются варианты</summary>
<p><b>base</b> разбирает каждый префикс без памяти полей. <b>slots</b> строит ячейки полей заново, <b>recurrent</b> переносит их между фрагментами. <b>recent</b> при обновлении ячеек читает только новые позиции энкодера.</p>
<p><b>local</b> дополняет recent уточнением по ячейкам, <b>dynamic</b> перечитывает доступную речь. <b>adaptive</b> выбирает до двух уточнений. У <b>free</b> ячейки инициализируются без привязки к полям. <b>anchor</b> подмешивает исходный вход энкодера к повторным проходам.</p></details>
<small>Выберите номер запуска в таблице. Числа 41 и 42 обозначают две инициализации каждого варианта.</small>
<div class="scroll"><table>
<thead><tr><th>Вариант</th><th>Запуск</th><th>Текст</th><th>Hard</th><th>Soft</th><th>Single</th><th>Shifted</th><th>p95, мс</th></tr></thead>
<tbody id="table"></tbody></table></div>
<p class="details">p95 измеряет только обработку последнего фрагмента Soft на M1 Pro. Сюда не входят STT и ожидание конца речи.</p>
</section>
<section>
<div class="tag">02 · Записи речи</div>
<h2 id="audioTitle"></h2>
<p id="source"></p>
<div class="scroll"><table>
<thead><tr><th>Вариант</th><th>Запуск</th><th>Вызовы CTC</th><th>Текст STT</th><th>Эталонный текст</th><th>Ложные вызовы CTC</th></tr></thead>
<tbody id="real"></tbody></table></div>
<p class="details">В первых трёх столбцах с результатами считаем совпадение инструмента и всех аргументов на поддерживаемых командах. CTC и текст STT идут по фрагментам, эталонный текст подаётся целиком. Последний столбец показывает полные вызовы для остальных фраз. Чем их меньше, тем лучше. Небольшие выборки служат для разбора ошибок.</p>
</section>
<section>
<div class="tag">03 · Разбор по фрагментам</div>
<div class="flex"><h2 id="modelTitle"></h2><select id="models" aria-label="Вариант и запуск"></select></div>
<p>Выберите запись. В списке отмечены правильные решения, ошибки и ложные вызовы.</p>
<select id="clip" aria-label="Запись"></select>
<div id="summary" class="callout"></div>
<div class="scroll"><table class="trace">
<thead><tr><th>Аудио, с</th><th>Текст STT</th><th>Черновик по CTC</th></tr></thead>
<tbody id="trace"></tbody></table></div>
<p class="details">Показаны только изменения расшифровки. Время указывает, сколько аудио уже поступило. Завершение фразы задано вручную концом файла. Задержка автоматического обнаружения конца речи не измерялась.</p>
</section>
<footer>Toodles · Основная серия · 36 запусков · Apple M1 Pro · Данные встроены из results/main/runs.csv и speech.json. Сетевое подключение не требуется.</footer>
</main>
<script type="application/json" id="data">DATA_JSON</script>
<script>
"use strict";
const $=id=>document.getElementById(id);
const {runs,variants}=JSON.parse($("data").textContent);
const num=(n,d=1)=>Number(n).toFixed(d).replace(".",",");
const pct=n=>num(100*n/512)+" %";
const escapeHTML=x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const title=r=>r.variant+" · "+r.seed;
const pair=(n,d)=>n+" / "+d;
const pressed=b=>' aria-pressed="'+b+'"';
const label=p=>{
  if(!p) return "нет разметки";
  if(p.status==="no_call") return "без вызова";
  if(p.status==="invalid") return "недопустимые аргументы";
  return p.tool+"("+Object.entries(p.arguments).map(([k,v])=>k+"="+(v??"?")).join(", ")+")";
};
function verdict(c){
  if(c.expected.status==="call") return label(c.ctc)===label(c.expected)?"верно":"ошибка";
  return c.ctc.status==="call"?"ложный вызов":"без вызова";
}
let selected, rows;
function showClip(){
  const c=selected.examples[$("clip").value], status=verdict(c);
  const match=status==="верно"||status==="без вызова";
  $("summary").innerHTML='<p>Эталонная фраза · '+escapeHTML(c.reference??"нет расшифровки")+'</p>'+
    '<p>Ожидалось · <code>'+escapeHTML(label(c.expected))+'</code></p>'+
    '<strong class="'+(match?"good":"warn")+'">Итог CTC · '+escapeHTML(label(c.ctc))+'</strong>'+
    '<p>По тексту STT · <code>'+escapeHTML(label(c.greedy))+'</code></p>'+
    '<p>По эталонному тексту · <code>'+escapeHTML(label(c.reference_prediction))+'</code></p>';
  $("trace").innerHTML=c.trace.map(s=>'<tr><td>'+num(s.t,3)+'</td><td>'+escapeHTML(s.text)+
    '</td><td><code>'+escapeHTML(label(s.prediction))+'</code></td></tr>').join("");
}
function selectRun(key, keep=false){
  const before=keep?selected.examples[$("clip").value].name:null;
  selected=runs[key];
  $("models").value=key;
  $("active").textContent="Выбранный запуск · "+title(selected);
  $("modelTitle").textContent="Черновики · "+title(selected);
  $("cards").innerHTML=[
    ["Симуляция · Soft",pct(selected.ctc),selected.ctc+" из 512 решений"],
    ["Речь · верно",pair(selected.real_ctc,selected.real_n),"Поддерживаемые команды"],
    ["Речь · ложные вызовы",pair(selected.real_false,selected.real_neg),"Фразы за пределами каталога"]
  ].map(([tag,n,caption])=>'<div class="card"><span class="tag">'+tag+'</span><b>'+n+'</b><small>'+caption+'</small></div>').join("");
  for(const id of ["table","real"]){
    $(id).innerHTML=rows.map(r=>{
      const active=r.name===key;
      const button='<button class="cell" data-run="'+r.name+'"'+pressed(active)+' aria-label="Выбрать '+title(r)+'">'+r.seed+'</button>';
      const metrics=id==="table"?[pct(r.text),pct(r.hard),pct(r.ctc),pct(r.single),pct(r.shifted),num(r.last_p95_ms,2)]:
        [pair(r.real_ctc,r.real_n),pair(r.real_greedy,r.real_n),pair(r.real_reference_prediction,r.real_n),pair(r.real_false,r.real_neg)];
      return '<tr class="'+(active?"chosen":"")+'"><td>'+r.variant+'</td><td>'+button+'</td>'+
        metrics.map((v,i)=>id==="table"&&i===2?'<td class="bar" style="--w:'+r.ctc*100/512+'%"><span>'+v+'</span></td>':'<td>'+v+'</td>').join("")+'</tr>';
    }).join("");
  }
  const delta=v=>(v>0?"+":"")+num(100*v/512,2)+" п.п.";
  $("modes").innerHTML=[["Hard","hard"],["Soft","ctc"],["Single","single"],["Shifted","shifted"]].map(
    ([tag,k])=>'<div><span>'+tag+'</span><strong>'+pct(selected[k])+'</strong><div class="track"><div style="width:'+
      selected[k]*100/512+'%"></div></div></div>').join("");
  $("difference").textContent=title(selected)+" · Soft минус Hard "+delta(selected.ctc-selected.hard)+
    " · Shifted минус Soft "+delta(selected.shifted-selected.ctc)+" · Верно после поправки "+pair(selected.corrected,selected.corrections)+
    " · Ложные вызовы после отмены "+pair(selected.cancel_calls,selected.cancels);
  const cases=selected.examples;
  $("clip").innerHTML=cases.map((c,i)=>'<option value="'+i+'">'+escapeHTML(verdict(c)+" · "+c.name+" · "+(c.reference||c.transcript))+'</option>').join("");
  let index=cases.findIndex(c=>c.name===before);
  if(index<0) index=cases.findIndex(c=>verdict(c)==="ошибка");
  if(index<0) index=cases.findIndex(c=>c.expected.status==="call");
  $("clip").value=String(Math.max(0,index));
  showClip();
}
function language(lang){
  for(const id of ["ru","en"]) $(id).setAttribute("aria-pressed",id===lang);
  rows=variants.flatMap(v=>[41,42].map(s=>runs[lang+"-"+v+"-"+s]));
  const mean=(variant,field)=>pct((+runs[lang+"-"+variant+"-41"][field]+ +runs[lang+"-"+variant+"-42"][field])/2);
  $("finding").textContent="Когда меняются только границы фрагментов, точность recurrent падает с "+
    mean("recurrent","ctc")+" до "+mean("recurrent","shifted")+". У base точность сохраняется на уровне "+
    mean("base","ctc")+". Это средние по двум запускам в симуляции.";
  $("audioTitle").textContent=lang==="ru"?"Русская речь · GigaAM-v4":"Английская речь · Zipformer";
  $("source").textContent=lang==="ru"?"Golos содержит восемь таймеров и одну команду освещения. Десять примеров ruSLUn проверяют ложные вызовы.":"Из SLURP отобраны восемь поддерживаемых команд освещения и четыре запроса вне каталога.";
  $("models").innerHTML=rows.map(r=>'<option value="'+r.name+'">'+title(r)+'</option>').join("");
  selectRun(rows.reduce((a,b)=>+a.best_dev>=+b.best_dev?a:b).name);
}
for(const id of ["ru","en"]) $(id).onclick=()=>language(id);
for(const id of ["table","real"]) $(id).onclick=e=>{
  if(e.target.dataset.run) selectRun(e.target.dataset.run,true);
};
$("models").onchange=()=>selectRun($("models").value,true);
$("clip").onchange=showClip;
language("ru");
</script></body></html>
"""


def main():
    directory = Path(__file__).resolve().parents[1] / "results"
    data = json.dumps(load(directory / "main"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    html = PAGE.replace("DATA_JSON", data.replace("<", r"\u003c"))
    (directory / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
