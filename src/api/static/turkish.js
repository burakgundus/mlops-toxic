const trForm = byId("tr-form");
const trComment = byId("tr-comment");
const trResult = byId("tr-result");
const samplesTR = [...trForm.querySelectorAll("[data-text]")];
const formatTR = value => value.toFixed(4).replace(".", ",");
let resultsTR = [];

function clearTR() {
  resultsTR = [];
  byId("tr-review").hidden = true;
  byId("tr-rows").replaceChildren();
  trResult.replaceChildren();
}

function loadTR(text) {
  clearTR();
  trComment.value = text;
  trComment.focus();
}

for (const sample of samplesTR) {
  sample.onclick = () => loadTR(sample.dataset.text);
}
byId("tr-all").onclick = () => loadTR(samplesTR.map(item => item.dataset.text).join("\n"));
trComment.oninput = clearTR;
byId("tr-download").onclick = () => saveRows([
  ["text", "offensive_score", "threshold", "flagged", "moderator_decision"],
  ...resultsTR.map(item => [item.text, item.offensive_score, item.threshold, item.flagged, item.decision || "Bekliyor"])
]);

function renderTR() {
  const flagged = resultsTR.filter(item => item.flagged).length;
  const threshold = formatTR(resultsTR[0].threshold);
  trResult.textContent = resultsTR.length + " yorum · Karar eşiği " + threshold;
  drawCounts(byId("tr-chart"), resultsTR, [
    ["İşaretlenen", flagged], ["Eşik altında", resultsTR.length - flagged]
  ]);
  setupReview("tr", resultsTR, renderTRRows);
  renderTRRows();
  byId("tr-review").hidden = false;
}

function renderTRRows() {
  const rows = byId("tr-rows");
  rows.replaceChildren();
  resultsTR.forEach((item, index) => {
    if (!matchesDecision("tr", item)) return;
    const row = element("div", undefined, "tr-row");
    const status = item.flagged ? "İnceleme için işaretlendi" : "Eşik altında";
    const score = formatTR(item.offensive_score);
    const bar = element("meter");
    bar.value = item.offensive_score;
    bar.high = item.threshold;
    bar.optimum = 0;
    bar.setAttribute("aria-label", "Saldırganlık skoru");
    const cell = element("div", "Saldırganlık skoru " + score);
    cell.append(bar);
    row.append(element("span", item.text), element("span", status, item.flagged ? "badge flagged" : "badge"), cell, reviewSelect(item, index, "tr"));
    rows.append(row);
  });
  if (!rows.childElementCount) rows.append(element("p", "Bu kararla eşleşen yorum yok."));
}

trForm.onsubmit = async event => {
  event.preventDefault();
  clearTR();
  const lines = trComment.value.split(/\r?\n/).filter(line => line.trim());
  try {
    const comments = validateComments(lines.map(text => ({text})));
    for (const control of trForm.elements) control.disabled = true;
    trResult.textContent = "Analiz ediliyor…";
    const single = comments.length === 1;
    const response = await fetch(single ? "/predict/tr" : "/predict/tr/batch", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(single ? comments[0] : {comments}),
      signal: AbortSignal.timeout(120000)
    });
    if (!response.ok) throw new Error("Türkçe pilot yanıt veremedi. Tekrar deneyin.");
    const data = await response.json();
    const scores = single ? [data] : data.results;
    if (scores.length !== comments.length) throw new Error("Eksik sonuç alındı.");
    resultsTR = scores.map((item, index) => ({...item, text: comments[index].text}));
    renderTR();
  } catch (error) {
    trResult.textContent = error instanceof TypeError || error.name === "TimeoutError"
      ? "Bağlantıyı kontrol edip tekrar deneyin." : error.message;
  } finally {
    for (const control of trForm.elements) control.disabled = false;
  }
};
