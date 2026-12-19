"use strict";

const LABELS = ["toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate"];
const byId = (id) => document.getElementById(id);
const state = { mode: "text", imported: [], results: [], busy: false, fileLoading: false };
const examples = [
  "Thank you for explaining this. It was really helpful.",
  "What time does the match start tomorrow?",
  "I disagree with your opinion, but I respect your point of view.",
  "The team played badly today. They need to improve their defense.",
  "You are a terrible idiot.",
  "Shut up, you stupid moron.",
  "I will find you and hurt you.",
  "Sorry for my earlier comment. I should have been more respectful.",
];

function showError(message) {
  byId("error").textContent = message;
  byId("error").hidden = !message;
}

function textComments() {
  const text = byId("comments").value;
  if (!text.trim()) return [];
  return byId("per-line").checked
    ? text.split(/\r?\n/).filter((line) => line.trim()).map((text) => ({ text }))
    : [{ text }];
}

function validateComments(comments) {
  if (!Array.isArray(comments) || comments.length < 1 || comments.length > 100) {
    throw new Error("Lütfen 1 ile 100 arasında yorum ekleyin.");
  }
  comments.forEach((comment, index) => {
    if (!comment || typeof comment.text !== "string" || !comment.text.trim()) {
      throw new Error(`${index + 1}. yorumun text alanı boş olmayan bir metin olmalıdır.`);
    }
    if ([...comment.text].length > 20000) {
      throw new Error(`${index + 1}. yorum 20.000 karakter sınırını aşıyor.`);
    }
  });
  return comments.map(({ text }) => ({ text }));
}

function resetResults() {
  state.results = [];
  byId("en-decisions").hidden = true;
  byId("en-chart").hidden = true;
  byId("summary").hidden = true;
  byId("download").disabled = true;
  showError("");
  renderResults();
  byId("counter").textContent = `${textComments().length} yorum / 100`;
}

function selectMode(mode) {
  state.mode = mode;
  for (const name of ["text", "file", "html"]) {
    const selected = name === mode;
    byId(`${name}-tab`).setAttribute("aria-selected", String(selected));
    byId(`${name}-tab`).classList.toggle("active", selected);
    byId(`${name}-panel`).hidden = !selected;
  }
  resetResults();
}

let healthTimer;
let healthSequence = 0;
async function checkHealth(attempt = 0) {
  const sequence = ++healthSequence;
  clearTimeout(healthTimer);
  const health = byId("health");
  try {
    const response = await fetch("/ready", { signal: AbortSignal.timeout(10000) });
    const body = await response.json();
    if (sequence !== healthSequence) return;
    if (!response.ok || !body.model_loaded) throw new Error("unavailable");
    const revision = response.headers.get("X-Source-Revision");
    byId("revision").textContent = revision ? "Uygulama sürümü · " + revision.slice(0, 7) : "Sürüm bilgisi sağlanmadı.";
    health.textContent = "Model hazır";
    health.className = "health ready";
  } catch {
    if (sequence !== healthSequence) return;
    if (attempt < 5) {
      health.textContent = "Bağlantı yeniden deneniyor…";
      health.className = "health";
      healthTimer = setTimeout(() => checkHealth(attempt + 1), 5000);
      return;
    }
    byId("revision").textContent = "Sürüm doğrulanamadı.";
    health.textContent = "Model hazır değil";
    health.className = "health unavailable";
  }
}

function setBusy(busy) {
  state.busy = busy;
  for (const id of ["analyse", "comments", "per-line", "file", "samples", "preview-html", "text-tab", "file-tab", "html-tab"]) {
    byId(id).disabled = busy;
  }
  byId("analyse").textContent = busy ? "Analiz ediliyor…" : "Yorumları analiz et →";
  byId("analyse").setAttribute("aria-busy", String(busy));
}

function validateResults(results, expected) {
  if (!Array.isArray(results) || results.length !== expected) throw new Error("Geçersiz yanıt");
  for (const result of results) {
    if (typeof result.text !== "string" || typeof result.is_toxic !== "boolean" ||
        !Array.isArray(result.flagged_labels) ||
        result.flagged_labels.some((label) => !LABELS.includes(label)) ||
        !result.probabilities || LABELS.some((label) => {
          const score = result.probabilities[label];
          return typeof score !== "number" || !Number.isFinite(score) || score < 0 || score > 1;
        })) throw new Error("Geçersiz yanıt");
  }
}

async function demoPageComments() {
  const response = await fetch("/ui-assets/demo-replies.html", {
    signal: AbortSignal.timeout(10000),
  });
  if (!response.ok) throw new Error("Demo yorum sayfası yüklenemedi.");
  const page = new DOMParser().parseFromString(await response.text(), "text/html");
  const replies = page.querySelectorAll("#demo-replies > article[data-comment-id] > p");
  const comments = validateComments(Array.from(replies, reply => ({text: reply.textContent.trim()})));
  byId("html-preview").replaceChildren(...comments.map(item => element("li", item.text)));
  byId("html-status").textContent = comments.length + " yanıt HTML’den çıkarıldı. Skorları görmek için analizi başlatın.";
  return comments;
}

byId("preview-html").onclick = async () => {
  setBusy(true);
  resetResults();
  byId("html-preview").replaceChildren();
  byId("html-status").textContent = "Örnek sayfa okunuyor…";
  try {
    await demoPageComments();
  } catch {
    byId("html-status").textContent = "Yorumlar alınamadı. Tekrar deneyin.";
  } finally {
    setBusy(false);
  }
};

async function analyse() {
  if (state.busy || state.fileLoading) return;
  resetResults();
  setBusy(true);
  try {
    const input = state.mode === "html" ? await demoPageComments()
      : state.mode === "text" ? textComments() : state.imported;
    const comments = validateComments(input);
    const response = await fetch("/predict/batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ comments }),
      signal: AbortSignal.timeout(120000),
    });
    if (!response.ok) {
      const messages = {
        400: "Yorumlar arasında boş bir metin var. Girdiyi kontrol edin.",
        422: "Yorum sayısı veya uzunluğu sınırı aşıyor. Girdiyi kontrol edin.",
        503: "Model henüz hazır değil. API durumunu kontrol edip tekrar deneyin.",
      };
      throw new Error(messages[response.status] || "Analiz tamamlanamadı. API kayıtlarını kontrol edin.");
    }
    const body = await response.json();
    try {
      validateResults(body.results, comments.length);
    } catch {
      throw new Error("API beklenen biçimde sonuç döndürmedi. Yeniden deneyin.");
    }
    if (state.mode === "html") byId("html-status").textContent = comments.length + " yanıt analiz edildi. Sonuçlar aşağıda.";
    state.results = body.results;
    byId("search").value = "";
    byId("status-filter").value = "all";
    byId("label-filter").value = "all";
    setupReview("en", state.results, renderResults);
    drawCounts(byId("en-chart"), state.results, LABELS.map(label => [
      label, state.results.filter(item => item.flagged_labels.includes(label)).length
    ]));
    byId("total").textContent = String(state.results.length);
    const flagged = state.results.filter((result) => result.is_toxic).length;
    byId("flagged").textContent = String(flagged);
    byId("unflagged").textContent = String(state.results.length - flagged);
    byId("summary").hidden = false;
    byId("download").disabled = false;
    renderResults();
    void checkHealth();
  } catch (error) {
    showError(error.name === "TimeoutError" ? "Analiz zaman aşımına uğradı. Daha az yorumla tekrar deneyin."
      : error instanceof TypeError ? "API'ye ulaşılamıyor. Servisin çalıştığını kontrol edin." : error.message);
    void checkHealth();
  } finally {
    setBusy(false);
  }
}

function visibleResults() {
  const query = byId("search").value.trim().toLocaleLowerCase("en");
  const status = byId("status-filter").value;
  const label = byId("label-filter").value;
  return state.results.map((result, index) => ({ result, index })).filter(({ result }) =>
    matchesDecision("en", result) &&
    (!query || result.text.toLocaleLowerCase("en").includes(query)) &&
    (status === "all" || (status === "flagged" ? result.is_toxic : !result.is_toxic)) &&
    (label === "all" || result.flagged_labels.includes(label)));
}

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function renderResults() {
  const rows = byId("rows");
  rows.replaceChildren();
  const visible = visibleResults();
  const hasResults = state.results.length > 0;
  byId("empty").hidden = visible.length > 0;
  byId("empty").querySelector("h3").textContent = hasResults ? "Bu filtreyle eşleşen yorum yok" : "İlk yorumunuzu analiz edin";
  byId("empty").querySelector("p").textContent = hasResults ? "Aramayı veya filtreleri değiştirin." : "Sonuçlar, etiketler ve model skorları burada görünecek.";
  byId("table-wrap").hidden = visible.length === 0;
  byId("result-count").textContent = hasResults ? `${visible.length} / ${state.results.length} yorum gösteriliyor · CSV tüm analiz sonuçlarını içerir.` : "";
  for (const { result, index } of visible) {
    const row = element("tr");
    const comment = element("td");
    comment.append(element("span", String(index + 1).padStart(2, "0"), "comment-number"), element("span", result.text));
    const status = element("td");
    status.append(element("span", result.is_toxic ? "İşaretlendi" : "Eşik altında", result.is_toxic ? "badge flagged" : "badge"));
    if (result.flagged_labels.length) status.append(element("p", result.flagged_labels.join(", "), "result-labels"));
    const scores = element("td");
    const details = element("details", undefined, "score-details");
    details.append(element("summary", "6 etiketi göster"));
    const scoreList = element("div", undefined, "score-list");
    for (const label of LABELS) {
      const line = element("div", undefined, "score-line");
      const bar = element("meter");
      bar.setAttribute("aria-label", label);
      bar.value = result.probabilities[label];
      bar.high = 0.5;
      bar.optimum = 0;
      line.append(element("span", label), bar, element("span", bar.value.toFixed(4)));
      scoreList.append(line);
    }
    details.append(scoreList);
    scores.append(details);
    const decision = element("td");
    decision.append(reviewSelect(result, index, "en"));
    row.append(comment, status, scores, decision);
    rows.append(row);
  }
}

async function importFile() {
  const file = byId("file").files[0];
  state.imported = [];
  resetResults();
  if (!file) { byId("file-info").textContent = "Henüz dosya seçilmedi."; return; }
  state.fileLoading = true;
  byId("analyse").disabled = true;
  byId("file-info").textContent = "Dosya okunuyor…";
  try {
    if (file.size > 3 * 1024 * 1024) throw new Error("Dosya 3 MB sınırını aşıyor.");
    let data;
    try { data = JSON.parse((await file.text()).replace(/^\uFEFF/, "")); }
    catch { throw new Error("Dosya geçerli bir JSON içermiyor."); }
    if (!data || typeof data !== "object") throw new Error("Dosyada comments veya replies listesi bulunamadı.");
    const comments = data.comments ?? data.replies;
    state.imported = validateComments(comments);
    byId("file-info").textContent = `${file.name} · ${state.imported.length} yorum hazır. Dosya yalnızca tarayıcıda okunur; analizde yorum metinleri API'ye gönderilir.`;
  } catch (error) {
    byId("file-info").textContent = "Dosya yüklenemedi.";
    showError(error.message);
  } finally {
    state.fileLoading = false;
    byId("analyse").disabled = false;
  }
}

function downloadCsv() {
  if (!state.results.length) return;
  const rows = [["text", "is_toxic", "flagged_labels", ...LABELS, "moderator_decision"], ...state.results.map((result) =>
    [result.text, result.is_toxic, result.flagged_labels.join("|"), ...LABELS.map((label) => result.probabilities[label]), result.decision || "Bekliyor"])];
  saveRows(rows);
}

function saveRows(rows) {
  const escape = (value) => {
    let text = String(value);
    // Preserve untrusted comments as text when opened in spreadsheet software.
    if (/^[\s]*[=+@\-\t\r\n]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const csv = "\uFEFF" + rows.map((row) => row.map(escape).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = element("a");
  link.href = url;
  link.download = `yorum-analizi-${new Date().toISOString().replaceAll(":", "-")}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

byId("text-tab").addEventListener("click", () => selectMode("text"));
byId("file-tab").addEventListener("click", () => selectMode("file"));
byId("html-tab").addEventListener("click", () => selectMode("html"));
byId("comments").addEventListener("input", resetResults);
byId("per-line").addEventListener("change", resetResults);
byId("file").addEventListener("change", importFile);
byId("analyse").addEventListener("click", analyse);
byId("samples").addEventListener("click", () => {
  byId("comments").value = examples.join("\n");
  byId("per-line").checked = true;
  selectMode("text");
  byId("comments").focus();
  byId("comments").scrollTop = 0;
});
byId("search").addEventListener("input", renderResults);
byId("status-filter").addEventListener("change", renderResults);
byId("label-filter").addEventListener("change", renderResults);
byId("download").addEventListener("click", downloadCsv);
void checkHealth();
setInterval(() => { if (!state.busy) void checkHealth(); }, 30000);

const decisions = new Map([
  ["Bekliyor", "Bekliyor"],
  ["Onayla", "Onaylandı"],
  ["İncelemeye al", "İncelemede"],
  ["Reddet", "Reddedildi"]
]);
const reviews = {};

function matchesDecision(language, item) {
  const filter = reviews[language].filter;
  return !filter || (item.decision || "Bekliyor") === filter;
}

function setupReview(language, items, render) {
  const panel = byId(language + "-decisions");
  const heading = element("strong");
  heading.setAttribute("aria-live", "polite");
  const filters = element("div", undefined, "review-filters");
  const help = element("details");
  help.append(element("summary", "Kararlar ne anlama geliyor?"),
    element("p", "Bekliyor seçeneğiyle kararı sıfırlayın. Uygun yorumları onaylayın, bağlam gerektirenleri incelemeye alın, uygunsuz yorumları reddedin. Yalnızca onay ve ret tamamlanmış sayılır. Kararlar CSV’ye eklenir. X üzerinde işlem yapılmaz."));
  panel.replaceChildren(heading, filters, help);
  panel.hidden = false;
  const review = {filter: "", render, update};
  reviews[language] = review;
  for (const [key, label] of [["", "Tümü"], ...decisions]) {
    const button = element("button", label);
    button.type = "button";
    button.dataset.key = key;
    button.append(element("b"));
    button.onclick = () => {
      review.filter = key;
      update();
      render();
    };
    filters.append(button);
  }
  function update() {
    const done = items.filter(item => ["Onayla", "Reddet"].includes(item.decision)).length;
    heading.textContent = "Moderatör kararları · " + done + " / " + items.length + " tamamlandı";
    for (const button of filters.children) {
      const key = button.dataset.key;
      button.setAttribute("aria-pressed", String(review.filter === key));
      button.lastChild.textContent = items.filter(item => !key || (item.decision || "Bekliyor") === key).length;
    }
  }
  update();
}

function reviewSelect(item, index, language) {
  const select = element("select", undefined, "review-select");
  select.setAttribute("aria-label", (index + 1) + ". yorum için moderatör kararı");
  for (const [key, label] of decisions) select.add(new Option(label, key));
  select.value = item.decision || "Bekliyor";
  select.dataset.choice = select.value;
  select.onchange = () => {
    item.decision = select.value;
    select.dataset.choice = select.value;
    const review = reviews[language];
    review.update();
    if (review.filter) review.render();
  };
  return select;
}

function drawCounts(container, items, counts) {
  container.replaceChildren();
  container.hidden = false;
  container.append(element("strong", "Tüm yorumlarda dağılım"));
  for (const [label, count] of counts) {
    const row = element("div");
    const bar = element("progress");
    bar.max = items.length;
    bar.value = count;
    bar.setAttribute("aria-label", label);
    row.append(element("span", label), bar, element("b", count + " / " + items.length));
    container.append(row);
  }
}
