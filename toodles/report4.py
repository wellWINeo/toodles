"""Generate results/exp4/index.html from saved routing counts, without MLX."""
import json
from pathlib import Path
from statistics import median, quantiles


SPLITS = ("challenge", "calibration", "known", "unseen", "domains", "real_dev")
METHODS = {
    "lexical": ("Лексика", "Сопоставляет фрагменты слов команды и описания без нейросетевого энкодера."),
    "bi": ("Два вектора", "Кодирует команду и описание по отдельности и сравнивает их по косинусу."),
    "late": ("Сопоставление токенов", "Учитывает близость слов и фрагментов команды к отдельным частям описания."),
    "cross": ("Совместный проход", "Дополняет признаки токенов результатом совместного кодирования команды и описания."),
    "rerank": ("Повторная оценка четырёх", "Выбирает четыре ближайших описания по двум векторам и уточняет их оценки совместным проходом."),
    "mmarco": ("mMARCO", "Готовый кросс-энкодер оценивает каждую пару команды и описания. Обучался на поисковых запросах."),
    "trim": ("Очистка команды", "Убирает обращения и хвосты фраз, выделяет действие до поправки и учитывает отмены."),
    "roles": ("Роли полей", "Сверяет числа, единицы, комнаты и переключатели с ожидаемыми полями функции."),
    "fields": ("Описания полей", "Дополняет оценку ролей сравнением с текстом описания вместе с названиями ролей."),
    "agreement": ("Согласование оценок", "Суммирует оценки токенов, описания, полей и совместимости ролей."),
    "margin": ("Отрыв от второго места", "Добавляет к согласованной оценке часть отрыва лидера от следующей функции."),
    "constrained": ("Ограничения", "Усиливает штраф, когда для упомянутых в команде значений нет подходящих полей."),
    "prefix": ("Начало команды", "Уточняет оценку с ограничениями по началу фразы, где обычно указано действие."),
    "examples": ("Ближайший пример", "Корректирует оценку ролей по похожему учебному примеру, в том числе по отказам."),
    "combined": ("Начало и примеры", "Совмещает ограничения, оценку начала команды и поиск ближайшего примера."),
    "guard": ("Отказ по примеру", "Учитывает только примеры со сходством выше 0,80. Близкий пример без вызова блокирует выбор."),
    "strict": ("Строгий отбор примеров", "Повышает порог сходства с примером до 0,87. Сохраняет отказ при почти точном совпадении с отсутствующей функцией."),
    "contrast": ("Направление действия", "К отказу по примеру добавляет штраф за противоположное действие, если у функции нет переключателя."),
    "anchored": ("Совпадение начала", "При строгом отборе примеров даёт приоритет точному совпадению начала команды с описанием из двух и более слов."),
    "balanced": ("Без бонуса за поля", "Сохраняет приоритет совпадения начала и убирает прибавку за совместимые поля. Штрафы остаются."),
    "evidence": ("Сходство начала", "Дополняет вариант без бонуса за поля оценкой смысловой близости начала команды к описанию."),
    "precise": ("Половина бонуса за поля", "Сохраняет приоритет совпадения начала и уменьшает вдвое прибавку за совместимые поля."),
}


def timing(ms):
    if not ms:
        return None
    if len(ms) < 2 or min(ms) < 0:
        raise ValueError("Invalid latency samples")
    return [median(ms), quantiles(ms, n=100, method="inclusive")[94]]


def collect(root):
    def read(rel):
        return json.loads((root / rel).read_text())

    rerank = read("exp4/mmarco.json")
    result = {}
    for lang in ("ru", "en"):
        runs, sizes = [], {}

        def add(group, method, scores, latency=None):
            for split, counts in scores.items():
                p, n = counts["pos"], counts["neg"]
                if not (p > 0 and n > 0 and 0 <= counts["hits"] <= p - counts["reject"] <= p
                        and 0 <= counts["false"] <= n and sizes.setdefault(split, (p, n)) == (p, n)):
                    raise ValueError((lang, group, method, split, counts))
            runs.append(dict(group=group, method=method, scores=scores, ms=latency))

        for group in ("4", "8", "16", "typed", "router"):
            path = f"exp5/{lang}-router.json" if group == "router" else f"exp4/{lang}-{group}.json"
            source = read(path)
            stats, ms = source["stats"], source.get("ms")
            if group == "typed":
                joint = timing(ms)
            methods = dict.fromkeys(k for s in SPLITS for k in stats.get(s, {}))
            for key in methods:
                scores = {s: stats[s][key] for s in SPLITS if key in stats.get(s, {})}
                # The same control can occur in two experiments. Only merge it
                # when the actual results agree and no extra timings are lost.
                latency = timing(ms.get(key)) if isinstance(ms, dict) else None
                if group == "router" and key == "roles" and latency is None and any(
                        r["method"] == key and r["scores"] == scores for r in runs):
                    continue
                add(group, key, scores, latency)
        model = rerank[lang]
        add("mmarco", "mmarco", {s: model["stats"][s] for s in SPLITS if s in model["stats"]},
            timing(model["ms"]))
        result[lang] = dict(runs=runs, joint=joint)
    return dict(tracks=result, methods=METHODS)


PAGE = r"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toodles · Выбор инструмента</title>
<style>
:root{--ink:#172e42;--sub:#506578;--line:#dce5eb;--ok:#007564;--err:#af441c}
*{box-sizing:border-box}
body{margin:0;background:#f4f7f9;color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main,nav{width:min(1110px,94%);margin:auto}
header{background:#fff;border-bottom:1px solid var(--line)}
nav,form,.context,.value{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav{padding:14px 0;font-weight:750;font-size:21px;letter-spacing:-.7px}
nav span{padding-left:12px;border-left:1px solid var(--line);font-size:13px;font-weight:500;letter-spacing:0;color:var(--sub)}
h1{font-size:clamp(26px,4vw,36px);line-height:1.15;letter-spacing:-1px;margin:26px 0 7px}
p{margin:0 0 14px;color:var(--sub)}
form{gap:12px;margin:22px 0 16px}
label{display:grid;gap:5px;font-weight:600;color:var(--sub);font-size:12px;flex:1}
select{appearance:auto;width:100%;font-weight:500;line-height:1.3;font-family:inherit;font-size:14px;color:var(--ink);height:40px;border-radius:8px;padding:0 10px;border:1px solid #bcccd6;background:white}
select,summary{cursor:pointer}
select:focus-visible,summary:focus-visible{outline:3px solid #4285b3;outline-offset:3px}
.context{justify-content:space-between;font-size:14px;margin-bottom:12px;gap:7px}
.context span{color:var(--sub)}
section{border:1px solid var(--line);border-radius:13px;overflow:hidden;background:white}
table{width:100%;border-collapse:collapse;table-layout:fixed;text-align:left;font-size:14px}
th,td{font-weight:400;padding:9px 16px;border-bottom:1px solid #e7edf1;vertical-align:top}
thead th{font-weight:600;vertical-align:bottom;padding:13px 16px;background:#edf3f7}
thead th:first-child{width:30%}
thead th:last-child{width:17%}
tr:last-child td,tbody tr:last-child th{border-bottom:0}
tbody tr:hover,tbody tr:focus-within{background:#f8fafc}
summary{font-weight:640;overflow-wrap:anywhere}
summary::marker{font-size:11px;color:#62788a}
small{display:block;font-size:12px;font-weight:400;color:var(--sub)}
details small{margin-left:15px;overflow-wrap:anywhere}
details p{font-size:13px;margin:9px 0 2px 15px}
.value{justify-content:space-between;gap:6px}
.value span{font-size:12px;color:var(--sub)}
.ok{color:var(--ok)}
.err{color:var(--err)}
.bar{height:6px;border-radius:5px;background:#eaf0f3;overflow:hidden;margin:6px 0}
.bar i{display:block;height:100%;background:currentColor;border-radius:inherit}
.latency{white-space:nowrap;line-height:2.4}
.note{padding:14px 16px;background:#f8fafc;border-top:1px solid var(--line);font-size:13px;color:var(--sub)}
footer{margin:18px 0 32px;font-size:13px;max-width:950px}
footer b{color:var(--ink)}
@media(max-width:990px){form{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}label,select{min-width:0}th,td,thead th{padding:10px}thead th:last-child{width:20%}}
@media(max-width:660px){
body{font-size:14px}form{gap:9px}select{font-size:13px;padding:0 4px}
thead{position:absolute;clip-path:inset(100%);height:1px;width:1px;overflow:hidden}
table,tbody{display:block}tr{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line);padding:11px 12px;gap:6px 12px}
th,td{padding:0;border:0}tbody th{grid-column:1/-1}
td::before{display:block;color:var(--sub);font-size:12px;content:attr(data-caption)}
.latency{grid-column:1/-1;line-height:1.4;font-size:13px}.latency::before{display:inline;margin-right:6px}
}
@media(max-width:480px){form{grid-template-columns:minmax(0,1fr)}}
</style></head>
<body><header><nav>Toodles <span>Этапы 4 и 5 · Исследование</span></nav></header>
<main><h1>Выбор инструмента</h1>
<p>Как часто модель выбирает нужную функцию по тексту и когда предлагает лишнее действие. Проверяем только выбор функции, без аргументов.</p>
<form id="filters">
<label>Язык<select id="lang"><option value="ru">Русский</option><option value="en">Английский</option></select></label>
<label>Выборка<select id="split"><option value="challenge">Новые функции · challenge</option>
<option value="calibration">Калибровка</option><option value="known">Знакомые функции</option>
<option value="unseen">Новые функции · этап 3</option><option value="domains">Новые области · этап 3</option>
<option value="real_dev">MASSIVE · dev</option></select></label>
<label>Базовый MiniLM<select id="bits"><option value="4">4 бита</option><option value="8">8 бит</option>
<option value="16">16 бит</option><option value="all">Все разрядности</option></select></label>
<label>Сортировка<select id="sort"><option value="hits">Сначала больше верных</option>
<option value="false">Сначала меньше ложных</option><option value="speed">Сначала быстрее</option></select></label>
</form>
<div class="context" aria-live="polite"><b id="counts"></b><span id="hint"></span></div>
<section><table aria-label="Сравнение маршрутизаторов">
<thead><tr><th>Метод<small>Нажмите для пояснения</small></th>
<th class="ok">Верный выбор ↑<small>Среди команд с вызовом</small></th>
<th class="err">Ложный выбор ↓<small>Среди команд без вызова</small></th>
<th>p50 / p95, мс<small>32 инструмента</small></th></tr></thead>
<tbody id="body"></tbody></table>
<div id="joint" class="note"></div></section>
<footer><p><b>Порог отказа.</b> Для каждого метода и языка его подбирали так, чтобы на калибровке доля ложных выборов не превышала 5%. На других выборках это ограничение не гарантируется. Обе шкалы показывают от 0 до 100%.</p>
<p><b>Задержка.</b> Медиана и 95-й процентиль по 40 запросам после разогрева на Apple M1 Pro. Замер сделан отдельно от выбранной выборки, без STT. Прочерк означает отсутствие отдельного замера.</p>
<p><b>Серии.</b> Переключатель разрядности меняет только базовую серию. У лексического метода нет весов энкодера. Варианты с полями и индексом используют MiniLM 4 бит. Совпадающий контроль «Роли полей» показан один раз. В таблице только методы, проверенные на выбранной выборке.</p></footer>
</main>
<script id="data" type="application/json">DATA_JSON</script>
<script>
'use strict';
const byId=id=>document.getElementById(id);
const data=JSON.parse(byId('data').textContent);
const hints={
 challenge:'Сравнение методов на новых функциях этапа 4.',
 calibration:'Здесь подбирали порог с ограничением ложных выборов до 5%.',
 known:'Синтетические команды для знакомых функций этапа 3.',
 unseen:'Новые инструменты в знакомых областях этапа 3.',
 domains:'Отложенные области команд этапа 3.',
 real_dev:'Тексты MASSIVE для проверки при разработке. Распознавание речи исключено.'
};
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const num=n=>n.toFixed(1).replace('.',',');
const timing=ms=>ms?ms.map(num).join(' / '):'—';
function bar(value,total,style,caption){
 const rate=100*value/total;
 return '<td class="'+style+'" data-caption="'+caption+'"><div class="value"><b>'+num(rate)+'%</b><span>'+value+' / '+total+'</span></div><div class="bar"><i style="width:'+rate+'%"></i></div></td>';
}
function row(entry,split){
 const s=entry.scores[split], m=entry.method, group=entry.group;
 const label=({typed:'Поля',router:'Этап 5',mmarco:'16 бит'})[group]||('База · '+group+(group==='4'?' бита':' бит'));
 const [title,about]=Object.hasOwn(data.methods,m)?data.methods[m]:[m,'Дополнительный вариант из серии маршрутизации.'];
 return '<tr><th scope="row"><details><summary>'+esc(title)+'<small>'+esc(label)+' · '+esc(m)+'</small></summary><p>'+esc(about)+'</p><p>На командах с вызовом отказов '+s.reject+', других функций выбрано '+(s.pos-s.reject-s.hits)+'.</p></details></th>'+
 bar(s.hits,s.pos,'ok','Верный выбор')+bar(s.false,s.neg,'err','Ложный выбор')+
 '<td class="latency" data-caption="p50 / p95, мс">'+timing(entry.ms)+'</td></tr>';
}
function render(){
 const track=data.tracks[byId('lang').value],split=byId('split').value,bits=byId('bits').value,sort=byId('sort').value;
 const runs=track.runs.filter(r=>r.scores[split]&&(bits==='all'||!['4','8','16'].includes(r.group)||bits===r.group));
 const counts=r=>r.scores[split];
 runs.sort((a,b)=>{
   const hits=counts(b).hits-counts(a).hits, errors=counts(a).false-counts(b).false;
   if(sort==='speed')return ((a.ms?.[0]??Infinity)-(b.ms?.[0]??Infinity))||hits||errors;
   return sort==='false' ? errors||hits : hits||errors;
 });
 const s=counts(runs[0]);
 byId('counts').textContent=s.pos+' с вызовом · '+s.neg+' без вызова';
 byId('hint').textContent=hints[split];
 byId('body').innerHTML=runs.map(r=>row(r,split)).join('');
 byId('bits').disabled=!runs.some(r=>r.group==='4'||r.group==='8'||r.group==='16');
 byId('joint').textContent='Для группы «Поля» измерено совместное время расчёта всех вариантов. p50 / p95 — '+timing(track.joint)+' мс.';
}
byId('filters').addEventListener('change',render);
render();
</script></body></html>
"""


def main():
    root = Path("results")
    encoded = json.dumps(collect(root), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (root / "exp4/index.html").write_text(PAGE.replace("DATA_JSON", encoded.replace("<", r"\u003c")))


if __name__ == "__main__":
    main()
