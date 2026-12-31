"use strict";

// Keep the shared controls, recorder, history, decoder passes, and escaping rules.
(() => {
  const notice = showNotice;
  showNotice = (message = "", retry = false) => notice(message.replace("demo.command", "preview.command"), retry);
  const renderRanking = ranking;
  ranking = row => {
    renderRanking(row);
    const trace = row?.trace;
    if (!trace) return;
    if (trace.reason === "no_call" || trace.reason === "tie") {
      const message = trace.reason === "tie" ? "Лучшие оценки равны. Вызов отклонён."
        : "Лучшая оценка ниже порога. Вызов отклонён.";
      $("why").prepend(item("div", message));
    }
    const choices = trace.candidates;
    if (!choices?.length || !choices.every(c => Number.isFinite(c.independent))) return;
    const container = $("candidates");
    const fmt = n => number(n, 3);
    const pair = (a, b) => fmt(a) + " → " + fmt(b);
    for (const [i, candidate] of choices.entries()) {
      container.children[i].lastElementChild.textContent = pair(candidate.independent, candidate.score);
    }
    if (Number.isFinite(trace.threshold)) $("cutoff").textContent = "Порог " + fmt(trace.threshold);
    container.prepend(item("div", "Одна схема → итоговый балл", "subtext"));
    if (Number.isFinite(trace.pair_null) && Number.isFinite(trace.no_call_score)) {
      const details = item("details", "", "subtext");
      details.append(item("summary", "Как читать оценки"));
      details.append(item("p", "Слева показана разница баллов функции и отказа для одной схемы. Справа — итог проверки с учётом меню. Порог применяется только к правому числу. При отмене команды или равенстве лучших оценок вызов отклоняется."));
      details.append(item("p", "Балл no_call · " + pair(trace.pair_null, trace.no_call_score)));
      if (Number.isFinite(trace.contrast_weight)) {
        details.append(item("p", "Вес сравнения схем до дополнительных проверок · " + number(100 * trace.contrast_weight, 0) + " %"));
      }
      container.append(details);
    }
  };
})();
