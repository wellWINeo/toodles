"""Assemble the offline v0.2 dashboard from the frozen evaluation outputs."""
import csv
import json
from pathlib import Path
from statistics import median, quantiles


def speech_counts(records, mode):
    positive = [s for s in records if s["expected"]["status"] == "call"]
    negative = [s for s in records if s["expected"]["status"] == "no_call"]
    if len(positive) + len(negative) != len(records):
        raise ValueError("Missing or incomplete speech reference")
    return dict(n=len(records), calls=len(positive), negative=len(negative),
                selected=sum(s[mode].get("tool") == s["expected"]["tool"] for s in positive),
                hits=sum(s[mode] == s["expected"] for s in positive),
                false_calls=sum(s[mode]["status"] == "call" for s in negative),
                incomplete_neg=sum(s[mode]["status"] == "incomplete" for s in negative))


def new_recordings(lang, report):
    ru = lang == "ru"
    records = report["rows" if ru else "samples"]
    reference = "reference_prediction" if ru else "text"
    stats = {}
    for mode in ("ctc", "greedy", reference):
        values = speech_counts(records, mode)
        if ru:
            src = report["metrics"][mode]
            src = dict(src, selected=src["correct_route"], calls=src["positive"],
                       incomplete_neg=src["negative_status"].get("incomplete", 0))
        else:
            src = report["stats"][mode]
        if any(src[k] != v for k, v in values.items()):
            raise ValueError(f"Incorrect additional speech counts for {lang}/{mode}")
        stats["reference" if mode == reference else mode] = values
    errors = [dict(uid=r["uid"], expected=r["expected"], ctc=r["ctc"], baseline=r[reference])
              for r in records if r["ctc"] != r["expected"]]
    lost = sum(e["expected"]["status"] == "call" and e["ctc"]["status"] == "no_call"
               and e["baseline"] == e["expected"] for e in errors)
    return dict(**stats, errors=errors, lost=lost, wer=report.get("wer"),
                identical=sum(r["ctc"] == r["greedy"] for r in records))


def endpoint_summary(lang, records):
    runs = [r for r in records if r["lang"] == lang]
    if not runs or len({r["run"] for r in runs}) != len(runs):
        raise ValueError(f"Missing or repeated endpoint measurements for {lang}")
    times = {key: median(r[key] for r in runs)
             for key in ("first_text_ms", "after_voice_ms", "after_end_ms")}
    return dict(**times, n=len(runs), streamed=sum(r["streaming"] for r in runs),
                hits=sum(r["hit"] for r in runs))


def demo_changes(root):
    """Keep these post-selection measurements separate from the frozen run."""
    alternate = json.loads((root / "alt_en.json").read_text(encoding="utf-8"))
    duration = json.loads((root / "duration.json").read_text(encoding="utf-8"))
    endpoint = json.loads((root / "endpoint-kroko.json").read_text(encoding="utf-8"))
    stats, matched = {}, {}
    for model in ("ctc", "kroko"):
        records = alternate["records"][model]
        counts = speech_counts(records, "predicted")
        values = alternate["stats"][model]["all"]
        if any(values[k] != v for k, v in counts.items()):
            raise ValueError(f"Inconsistent STT comparison for {model}")
        stats[model] = values
        matched[model] = {(r["key"], r["pcm_sha256"]): r["expected"] for r in records}
    if matched["ctc"] != matched["kroko"]:
        raise ValueError("The two recognizers must use the same recordings and labels")

    transcripts = duration["rows"]["new_transcript"]
    timers = [r for r in transcripts if r["expected"].get("tool") == "set_timer"]
    comparison = {}
    for mode in ("before", "after"):
        counts = speech_counts(transcripts, mode)
        expected = duration["summary"]["new_transcript"][mode]
        counts["correct"] = sum(r[mode] == r["expected"] for r in transcripts)
        if (counts["correct"] != expected["exact"] or counts["hits"] != expected["hits"]
                or counts["false_calls"] != expected["false_calls"]):
            raise ValueError("Inconsistent duration comparison")
        counts["timers"] = sum(r[mode] == r["expected"] for r in timers)
        comparison[mode] = counts
    return dict(stt=stats, duration=comparison, timer_count=len(timers),
                endpoint={lang: endpoint_summary(lang, endpoint) for lang in ("ru", "en")})


def load(root):
    def read(name):
        return json.loads((root / name).read_text(encoding="utf-8"))

    results = {"ru": {}, "en": {}}
    with (root / "final.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            lang, split = row["lang"], row["split"]
            if split in results[lang]:
                raise ValueError(f"Duplicate row for {lang}/{split}")
            fields = ("n", "calls", "selected", "hits", "negative", "false_calls", "incomplete_neg")
            stats = {key: int(row[key]) for key in fields}
            if (stats["n"] != stats["calls"] + stats["negative"]
                    or not 0 <= stats["hits"] <= stats["selected"] <= stats["calls"]
                    or not 0 <= stats["false_calls"] + stats["incomplete_neg"] <= stats["negative"]):
                raise ValueError(f"Incorrect counts for {lang}/{split}")
            stats["drafts"] = round(float(row["draft"]) * stats["n"]) if row["draft"] else None
            results[lang][split] = stats

    latency, recordings, demos = read("latency.json"), read("voice.json"), read("demo.json")
    endpoint = read("endpoint.json")
    data = {}
    for lang, rows in results.items():
        required = {"known", "challenge", "blind", "real_test", "unseen", "domains", "timer", "greedy", "ctc"}
        if not required <= rows.keys():
            raise ValueError(f"Missing splits for {lang}")
        timings = [item["ms"] for item in latency[lang]]
        speech = [s for s in recordings if s["lang"] == lang]
        for mode in ("greedy", "ctc"):
            checks = speech_counts(speech, mode)
            if any(rows[mode][key] != value for key, value in checks.items()):
                raise ValueError(f"Speech counts disagree for {lang}/{mode}")
        examples = [d for d in demos if d["lang"] == lang]
        for demo in examples:
            events = demo["events"]
            if len(events) != demo["n"] or not events[-1]["final"] or any(e["final"] for e in events[:-1]):
                raise ValueError(f"Incorrect demo events for {lang}")
        errors = [s for s in speech if s["ctc"] != s["expected"]]
        data[lang] = dict(rows=rows, errors=errors, examples=examples,
                          endpoint=endpoint_summary(lang, endpoint),
                          new=new_recordings(lang, read("golos.json" if lang == "ru" else "slurp.json")),
                          speed=dict(n=len(timings), p50=median(timings),
                                     p95=quantiles(timings, n=100, method="inclusive")[94]))
    return data


PAGE = r"""<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toodles v0.2 · Перенос на новые действия</title>
<style>
:root{--ink:#1d263b;--muted:#586477;--line:#e4e6ed;--purple:#6645bc;--teal:#007362;--rust:#a44423}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:#f6f7fa;font:15px/1.49 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main{width:min(1110px,94%);margin:0 auto 32px}
header,.flex,.switch,.logo{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{padding:18px 0;border-bottom:1px solid var(--line)}
.logo{font-size:21px;font-weight:760;letter-spacing:-.7px;gap:8px}
.logo span{font-size:13px;font-weight:650;letter-spacing:0;border-radius:6px;padding:2px 6px;background:#ece7fb;color:var(--purple)}
small,footer,summary,.small{font-size:13px;color:var(--muted)}
h1,h2,h3{letter-spacing:-.037em;line-height:1.13;margin:0;text-wrap:balance}
h1{font-size:clamp(29px,4.2vw,45px);margin:25px 0 10px}
h2{font-size:23px}
h3{font-size:17px}
p{margin:8px 0 14px;color:var(--muted)}
.intro{font-size:16px;max-width:950px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}
article,section{border-radius:16px;padding:20px 22px;background:#fff;border:1px solid var(--line)}
section{margin-top:16px}
article b.big{font-weight:700;font-size:34px;color:var(--teal);letter-spacing:-1.3px;line-height:1.2}
article p{font-size:14px;margin:6px 0 0}
.track{height:13px;overflow:hidden;border-radius:4px;background:#e8ebf1;display:flex;margin:14px 0 10px}
.ok{background:#129481}.partial{background:#a690ea}.miss{background:#e8ebf1}
.parts{font-size:13px;gap:6px}
.parts i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}
.parts b{font-size:15px;margin-left:4px}
.attention{color:var(--rust)}
a{color:#5234a7;text-underline-offset:3px}
a:hover{color:#25105d}
.recordings{border:1px solid var(--line);border-radius:11px;padding:15px;display:flex;flex-direction:column;gap:8px}
.recordings p{font-size:14px;margin:0}
.recordings p:last-child{margin-top:auto}
.recordings .bars{display:grid;grid-template-columns:125px 1fr 72px;gap:5px 8px;align-items:center;font-size:13px;margin:5px 0}
.bars .track{height:9px;margin:0}
.bars b{text-align:right;font-size:14px}
.poor{background:#bd5431}
.voice-issues td:last-child{white-space:normal;min-width:175px}
.voice-issues{max-height:350px}
.voice-issues thead{position:sticky;top:0;background:#f6f7fa}
.endpoint td:nth-child(4){color:var(--purple);font-weight:680}
#current{border:2px solid #b5a2e8;scroll-margin-top:12px}
#current .recordings{background:#f9f8fe}
#current .change{font-size:27px;font-weight:720;line-height:1.26;letter-spacing:-.7px;color:var(--purple)}
#current .change span{font-weight:550;color:var(--muted)}
#current h3{margin-top:5px}
#current .timing{margin-top:22px}
.hint{background:#f5f2fd;color:#493b65;border-radius:10px;padding:12px 15px;font-size:14px;margin-top:12px}
button,select{cursor:pointer;border:none;color:inherit;font:inherit;background:none}
button:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #247aa7;outline-offset:3px}
.switch{border-radius:10px;background:#eff1f7;padding:3px;font-size:14px;font-weight:600;gap:3px}
button{border-radius:7px;padding:6px 14px}
button:hover{background:#fff}
button[aria-pressed=true]{background:var(--ink);color:#fff}
select{max-width:100%;border:1px solid #c5cbdb;padding:6px 10px;border-radius:8px;font-size:14px;background:white}
.scroll{overflow:auto}
table{width:100%;font-size:14px;border-spacing:0}
th,td{text-align:right;white-space:nowrap;padding:8px 10px;border-bottom:1px solid var(--line)}
th{font-size:13px;font-weight:580;color:var(--muted);vertical-align:bottom}
td:first-child,th:first-child{text-align:left}
.scores td:first-child,.scores th:first-child{position:sticky;left:0;background:#fff}
.scores td:nth-child(3){font-weight:680;color:var(--teal)}
.scores td:nth-child(2){color:var(--purple)}
.scores td:nth-child(4),.scores th:nth-child(4){border-left:1px solid var(--line);color:var(--rust)}
.scores .focus td{background:#eff8f6}
.scores td small{display:block;font-size:12px}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover td{background:#f8f9fc}
summary{cursor:pointer;font-weight:620;color:var(--ink)}
details{margin-top:12px}
.trace td,.trace th{text-align:left;white-space:normal;vertical-align:top}
.trace td:first-child,.trace td:last-child{white-space:nowrap}
.trace td:nth-child(2){min-width:190px}
.trace td:nth-child(3){min-width:200px}
.trace .final td{background:#ecf7f2;color:#006250}
code{font:13px/1.4 ui-monospace,SFMono-Regular,Consolas,monospace;overflow-wrap:anywhere}
.speed{margin-top:14px;display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.speed div{padding:10px 12px;background:#f2f5f9;border-radius:9px}
.speed strong{font-size:21px;display:block}
footer{padding-top:18px}
@media(max-width:850px){.grid{grid-template-columns:1fr;gap:10px}article,section{padding:14px}th,td{font-size:13px;padding:7px 8px}article b.big{font-size:29px}.parts{font-size:12px}h2{font-size:21px}}
</style></head>
<body><main>
<header><div class="logo"><svg width="26" height="27" viewBox="0 0 30 28" aria-hidden="true">
<path d="M3 11v6 M9 5v18 M15 2v24 M21 8v12 M27 11v6" stroke="#6743cb" stroke-width="3.5" stroke-linecap="round"/></svg>Toodles <span>v0.2</span></div>
<small>Исходная v0.2 · <a href="#current">Что изменилось в текущем демо ↓</a></small></header>
<h1>Как модель справляется с новыми действиями</h1>
<p class="intro">В независимой проверке нужно выбрать незнакомую функцию по описанию и заполнить все её поля. Сначала показаны результаты зафиксированной v0.2 с GigaAM v4 и Zipformer CTC Small. Изменения после проверки собраны <a href="#current">в отдельном разделе</a>.</p>
<div class="grid" id="cards"></div>
<section>
<h2>Что изменилось на новых записях</h2>
<p>Проверили исходные распознаватели v0.2 на новых аудиофайлах. Для каждой команды сравнили полные вызовы по эталонному тексту, расшифровке распознавателя и потоку CTC.</p>
<div class="grid" id="newSamples"></div>
<p class="small">Вероятности CTC помогают заполнять поля только после выбора функции. При отказе на этапе выбора они уже не могут вернуть потерянный вызов.</p>
<p class="small">Выборки небольшие и различаются по задачам. В Golos неизвестно, повторяются ли дикторы. Английские тексты уже входят в MASSIVE test, поэтому эти результаты нельзя складывать. При проверке качества конец файла задавал конец фразы.</p>
<div id="issues"></div>
</section>
<section>
<div class="flex"><h2>От выбора функции до полного вызова</h2>
<div class="switch" role="group" aria-label="Язык данных"><button id="ru">Русский</button><button id="en">Английский</button></div></div>
<p class="small">В двух первых столбцах с результатами знаменатель — запросы с ожидаемым вызовом. В следующих двух — фразы, где нужен отказ. Неполный ответ означает, что функция выбрана, но обязательных значений не хватает.</p>
<div class="scroll" tabindex="0"><table class="scores" aria-label="Качество по наборам данных">
<thead><tr><th>Выборка</th><th>Верная<br>функция</th><th>Верны и функция,<br>и все поля</th><th>Ложный<br>готовый вызов</th><th>Ложный<br>неполный ответ</th><th>Оба черновика<br>верны</th></tr></thead>
<tbody id="scores"></tbody></table></div>
<div class="hint" id="difference" aria-live="polite"></div>
<details><summary>Чем отличаются выборки</summary>
<p>Синтетический набор challenge использовали при выборе архитектуры. Независимый blind открыли после фиксации модели. В обоих наборах проверяются и запросы с нужной функцией, и отказы. Последний столбец проверяет два черновика одновременно на всех фразах, включая отказы.</p>
<p>Знакомые действия, новые функции и новые области из третьего опыта уже изучали при разработке. Это вспомогательные проверки. В MASSIVE test использованы текстовые команды без положительных примеров таймера, абсолютной громкости и переключения света. Таймеры проверены отдельным набором.</p>
</details>
</section>
<section>
<div class="grid">
<div><h2>Прежние записи</h2><p id="voice"></p><small>Одни и те же файлы использовались в предыдущих опытах. Такой набор слишком мал для вывода о качестве на новых дикторах.</small></div>
<div><h2>Скорость разбора</h2><div class="speed" id="speed"></div><p class="small" id="speedNote"></p></div>
</div>
<details><summary id="mistakes"></summary><div class="scroll" tabindex="0"><table class="trace">
<thead><tr><th>Запись</th><th>Эталон</th><th>Ответ по CTC</th><th>Пакеты</th></tr></thead>
<tbody id="errors"></tbody></table></div></details>
</section>
<section>
<h2>Ожидание после речи · исходная v0.2</h2>
<p>Повторили по одной записи на язык с добавленной тишиной. Код AudioWorklet и детектора паузы запускали в Node.js, аудио передавали по WebSocket в реальном времени. Живой микрофон не использовали.</p>
<div class="scroll" tabindex="0"><table class="endpoint" aria-label="Медианы времени обработки и число успешных повторов">
<thead><tr><th>Запись</th><th>Первый текст<br>от начала</th><th>Итог после<br>сигнала конца</th>
<th>Итог после<br>последнего кадра речи</th><th>Текст до<br>сигнала конца</th><th>Верный<br>итог</th></tr></thead>
<tbody id="endpoint"></tbody></table></div>
<p class="small">Показаны медианы времени. Отсчёт от последнего кадра с обнаруженной речью включает ожидание паузы около 900 мс. В двух последних столбцах считаем повторы тех же файлов. <a href="endpoint.json">Все замеры</a></p>
</section>
<section>
<div class="flex"><h2>От черновика к итогу · исходная v0.2</h2><select id="demo" aria-label="Сценарий демо"></select></div>
<p class="small">Сохранённые события демо. Время отсчитано от начала подачи фразы. Примеры с аудио используют готовые записи. Программа только предлагает вызов.</p>
<div class="scroll" tabindex="0"><table class="trace"><thead><tr><th>Время, с</th><th>Доступный текст</th><th>Ответ модели</th><th>Этап</th></tr></thead><tbody id="events"></tbody></table></div>
</section>
<section id="current">
<h2>Текущее демо · изменения после фиксации v0.2</h2>
<p>Английские команды теперь распознаёт Kroko Transducer. Русская ветка сохраняет GigaAM v4. На обоих языках действует новое правило для таймеров. Веса и пороги модели вызовов остались прежними.</p>
<div class="grid" id="changes"></div>
<div class="hint">Эти же записи использовали при выборе распознавателя и уточнении правила. Сравнение показывает, какие известные ошибки удалось исправить. По нему нельзя оценить выигрыш на независимой выборке.</div>
<h3 class="timing">Ожидание после речи в текущем демо</h3>
<p class="small">Повторили проверку на тех же двух WAV с детектором паузы и добавленной тишиной, без живого микрофона. Время дано по медиане повторов. Отсчёт от последнего кадра речи включает ожидание паузы.</p>
<div class="scroll" tabindex="0"><table class="endpoint" aria-label="Задержка обновлённого демо">
<thead><tr><th>Распознаватель</th><th>Первый текст<br>от начала</th><th>Итог после<br>сигнала конца</th>
<th>Итог после<br>последнего кадра речи</th><th>Текст до<br>сигнала конца</th><th>Верный<br>итог</th></tr></thead>
<tbody id="liveTimes"></tbody></table></div>
<p class="small" id="delay"></p>
<a href="endpoint-kroko.json">Все замеры текущего демо</a>
</section>
<footer>Toodles · Данные исходной v0.2 встроены из final.csv, voice.json, golos.json, slurp.json, endpoint.json, latency.json и demo.json. Изменения в демо — из alt_en.json, duration.json и endpoint-kroko.json. Подключение к сети не требуется.</footer>
</main>
<script type="application/json" id="data">DATA_JSON</script>
<script type="application/json" id="updates">UPDATES_JSON</script>
<script>
"use strict";
const $=id=>document.getElementById(id);
const data=JSON.parse($("data").textContent);
const num=(n,d=1)=>n.toFixed(d).replace(".",",");
const pct=(n,total)=>total?num(n*100/total)+" %":"—";
const fraction=(n,total)=>n+" / "+total;
const esc=text=>String(text).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const subsets=[
 ["challenge","Настройка · challenge"],["blind","Независимый тест · blind"],
 ["real_test","Текст · MASSIVE test"],["known","Знакомые действия"],
 ["unseen","Новые функции · опыт 3"],["domains","Новые области · опыт 3"],["timer","Таймеры"],
 ["greedy","Прежние записи · текст STT"],["ctc","Прежние записи · CTC"]
];
function card(lang){
  const {blind:b,known:k}=data[lang].rows;
  const args=b.selected-b.hits,miss=b.calls-b.selected;
  return `<article><div class="flex"><h3>${lang==="ru"?"Русский":"Английский"} · blind</h3>
    <b class="big">${pct(b.hits,b.calls)}</b></div>
    <div class="track" aria-hidden="true"><i class="ok" style="width:${100*b.hits/b.calls}%"></i>
    <i class="partial" style="width:${100*args/b.calls}%"></i></div>
    <div class="parts flex"><span><i class="ok"></i>Всё верно <b>${b.hits}</b></span>
    <span><i class="partial"></i>Ошибка полей <b>${args}</b></span>
    <span><i class="miss"></i>Промах или отказ <b>${miss}</b></span></div>
    <p>Нужная функция выбрана в ${b.selected} из ${b.calls} случаев. На знакомых действиях полное совпадение достигает ${pct(k.hits,k.calls)}.</p>
    <p class="attention">Ложных готовых вызовов — ${b.false_calls} из ${b.negative} (${pct(b.false_calls,b.negative)}).</p>
  </article>`;
}
const call=p=>{
  if(p.status==="no_call") return "Без вызова";
  const args=Object.entries(p.arguments).map(([k,v])=>k+"="+JSON.stringify(v)).join(", ");
  return "<code>"+esc(p.tool+"("+args+")")+"</code>"+(p.status==="incomplete"?" · неполный":"");
};
function recordingCard(lang){
  const {ctc:c,greedy:g,reference:r,wer,lost,identical}=data[lang].new;
  const ru=lang==="ru", file=ru?"golos":"slurp";
  const title=ru?"RU · Golos · GigaAM v4":"EN · SLURP · Zipformer CTC Small";
  const bars=[["Эталонный текст",r,"partial"],["Текст STT",g,"ok"],["Речь с CTC",c,ru?"ok":"poor"]]
    .map(([label,row,style])=>`<span>${label}</span>
      <div class="track" aria-hidden="true"><i class="${style}" style="width:${100*row.hits/row.calls}%"></i></div>
      <b>${fraction(row.hits,row.calls)}</b>`).join("");
  const issue=ru?
    "При просьбе продлить таймер модель предложила завести новый. Дважды вместо отключения одной зоны подсветки она предложила погасить свет во всей комнате.":
    `<b class="attention">Верных вызовов по речи всего ${c.hits} из ${c.calls}.</b> В ${lost} случаях модель правильно обработала эталонный текст, но после распознавания отказалась от вызова. Доля ошибок в словах (WER) — ${pct(wer,1)}.`;
  return `<div class="recordings">
    <h3>${title}</h3><small>Записей — ${c.n} · Верных вызовов на поддерживаемых командах</small>
    <div class="bars">${bars}</div><p>${issue}</p>
    <p>По CTC нужная функция выбрана в ${c.selected} из ${c.calls} случаев. На ${c.negative} записях без ожидаемого вызова ложных готовых вызовов — ${c.false_calls}, неполных предложений — ${c.incomplete_neg}.</p>
    <small>Решения по тексту STT и CTC совпали в ${identical} из ${c.n} случаев.</small>
    <p><a href="${file}.md">Методика и ошибки · ${ru?"Golos":"SLURP"}</a> · <a href="${file}.json">Данные</a></p>
  </div>`;
}
function issues(lang){
  const {errors}=data[lang].new;
  const rows=errors.map(r=>`<tr><td>${esc(r.uid)}</td><td>${call(r.expected)}</td>
    <td>${call(r.baseline)}</td><td>${call(r.ctc)}</td></tr>`).join("");
  return `<details><summary>${lang==="ru"?"Golos":"SLURP"} · ошибки на новых записях по CTC · ${errors.length}</summary>
    <div class="scroll voice-issues" tabindex="0"><table class="trace">
    <thead><tr><th>Запись</th><th>Ожидалось</th><th>По эталонному тексту</th><th>По речи с CTC</th></tr></thead>
    <tbody>${rows}</tbody></table></div></details>`;
}
function timingRow(t,title){
  return `<tr><td>${title}</td>
    <td>${num(t.first_text_ms,0)} мс</td><td>${num(t.after_end_ms,0)} мс</td>
    <td>${num(t.after_voice_ms,0)} мс</td><td>${fraction(t.streamed,t.n)}</td>
    <td>${fraction(t.hits,t.n)}</td></tr>`;
}
function updates({stt,duration,timer_count,endpoint}){
  const {ctc:old,kroko:now}=stt, {before,after}=duration;
  const change=(a,b,total)=>`<div class="change"><span>${fraction(a,total)} →</span> ${fraction(b,total)}</div>`;
  $("changes").innerHTML=`<div class="recordings">
    <h3>EN · Kroko вместо Zipformer CTC Small</h3>
    <small>Полные вызовы на поддерживаемых командах SLURP</small>
    ${change(old.hits,now.hits,now.calls)}
    <p>Оба распознавателя проверили на тех же ${now.n} записях из двух предыдущих наборов. На вход модели подавали только финальный текст. Доля ошибок в словах снизилась с ${pct(old.wer,1)} до ${pct(now.wer,1)}.</p>
    <p>Даже с Kroko неверно обработаны ${now.calls-now.hits} из ${now.calls} команд. Ложных готовых вызовов — ${now.false_calls} из ${now.negative}.</p>
    <p>Первый непустой черновик до конца звука появился в ${now.before_end} из ${now.n} записей, у исходной модели — в ${old.before_end} из ${old.n}.</p>
    <p><a href="alt_en.md">Сравнение распознавателей</a> · <a href="alt_en.json">Данные</a></p>
  </div>
  <div class="recordings">
    <h3>RU и EN · разбор часов и составных длительностей</h3>
    <small>Точные вызовы таймера на расшифровках Golos · RU</small>
    ${change(before.timers,after.timers,timer_count)}
    <p>До выбора функции правило переводит одну явно заданную длительность в секунды. Например, час и пятнадцать минут превращаются в 4500 секунд. Фразы с самопоправками правило пропускает.</p>
    <p>На сохранённых текстах GigaAM правильных вызовов стало ${after.hits} из ${after.calls} вместо ${before.hits}. С учётом верных отказов точных решений стало ${after.correct} из ${after.n} вместо ${before.correct}.</p>
    <p class="attention">Ложных готовых вызовов осталось ${after.false_calls} из ${after.negative}.</p>
    <p><a href="duration.md">Правило и разбор ошибок</a> · <a href="duration.json">Данные</a></p>
  </div>`;
  $("liveTimes").innerHTML=timingRow(endpoint.ru,"RU · GigaAM v4")+timingRow(endpoint.en,"EN · Kroko");
  $("delay").textContent=`На английском примере от последнего кадра речи до итога прошло ${num(endpoint.en.after_voice_ms,0)} мс с Kroko и ${num(data.en.endpoint.after_voice_ms,0)} мс с исходным Zipformer CTC Small. Это время для одной команды, повторённой несколько раз.`;
}
function cell(n,total){
  if(n==null||!total) return "<td>—</td>";
  return `<td>${pct(n,total)}<small>${fraction(n,total)}</small></td>`;
}
function table(rows){
  $("scores").innerHTML=subsets.map(([id,label])=>{
    const r=rows[id];
    return `<tr class="${id==="blind"?"focus":""}"><td>${label}</td>
      ${cell(r.selected,r.calls)}${cell(r.hits,r.calls)}${cell(r.false_calls,r.negative)}
      ${cell(r.incomplete_neg,r.negative)}${cell(r.drafts,r.n)}</tr>`;
  }).join("");
  const a=rows.challenge,b=rows.blind;
  $("difference").innerHTML=`На наборе для выбора архитектуры модель дала <b>${a.hits} из ${a.calls}</b> верных вызовов, на независимом тесте — <b>${b.hits} из ${b.calls}</b>. Доля ложных готовых вызовов изменилась с <b>${pct(a.false_calls,a.negative)}</b> до <b>${pct(b.false_calls,b.negative)}</b>. Наборы содержат разные действия.`;
}
function sound(lang,{rows,errors,speed}){
  const c=rows.ctc,g=rows.greedy;
  const source=lang==="ru"?"GigaAM v4":"Zipformer CTC Small";
  $("voice").innerHTML=`${source} · ${c.n} записей. По вероятностям CTC верны <b>${c.hits} из ${c.calls}</b> поддерживаемых команд, по тексту STT — <b>${g.hits} из ${g.calls}</b>. Ложных готовых вызовов по CTC — ${c.false_calls} из ${c.negative}.`;
  $("mistakes").textContent="Ошибки на записях по CTC · "+errors.length;
  $("errors").innerHTML=errors.map(r=>`<tr><td>${esc(r.name)}</td><td>${call(r.expected)}</td><td>${call(r.ctc)}</td><td>${r.packets}</td></tr>`).join("");
  $("speed").innerHTML=[["Медиана",speed.p50],["95-й процентиль",speed.p95]].map(([label,v])=>
    `<div><small>${label}</small><strong>${num(v,2)} мс</strong></div>`).join("");
  $("speedNote").textContent=speed.n+" замеров после прогрева. Один текстовый запрос, каталог из 32 инструментов. Распознавание речи и ожидание конца фразы в замер не входят.";
}
let examples;
function trace(){
  const item=examples[Number($("demo").value)];
  $("events").innerHTML=item.events.map(r=>`<tr class="${r.final?"final":""}"><td>${num(r.elapsed,3)}</td>
    <td>${esc(r.transcript)}</td><td>${call(r.prediction)}</td><td>${r.final?"Итог":"Черновик"}</td></tr>`).join("");
}
function select(lang){
  for(const key of ["ru","en"]) $(key).setAttribute("aria-pressed",lang===key);
  table(data[lang].rows);
  sound(lang,data[lang]);
  examples=data[lang].examples;
  const before=$("demo").value;
  const titles={sample:"Запись · файл",audio:"Запись · поток PCM"};
  $("demo").innerHTML=examples.map((d,i)=>{
    const title=titles[d.mode]||(d.custom?"Текст · своя схема":"Текст · "+d.events.at(-1).transcript);
    return `<option value="${i}">${esc(title)}</option>`;
  }).join("");
  const correction=examples.findIndex(d=>d.mode==="text"&&d.events.at(-1).prediction.status==="call"
    &&new Set(d.events.filter(r=>r.prediction.status==="call").map(r=>call(r.prediction))).size>1);
  $("demo").value=before&&examples[before]?before:String(Math.max(0,correction));
  trace();
}
$("cards").innerHTML=card("ru")+card("en");
$("newSamples").innerHTML=recordingCard("ru")+recordingCard("en");
$("issues").innerHTML=issues("ru")+issues("en");
$("endpoint").innerHTML=timingRow(data.ru.endpoint,"RU · таймер")+timingRow(data.en.endpoint,"EN · свет");
updates(JSON.parse($("updates").textContent));
$("demo").onchange=trace;
$("ru").onclick=()=>select("ru");
$("en").onclick=()=>select("en");
select("ru");
</script></body></html>
"""


def main():
    directory = Path(__file__).resolve().parents[1] / "results" / "exp6"

    def pack(data):
        packed = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        return packed.replace("<", r"\u003c")

    page = PAGE.replace("UPDATES_JSON", pack(demo_changes(directory))).replace("DATA_JSON", pack(load(directory)))
    (directory / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()

