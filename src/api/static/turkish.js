const trForm = document.getElementById("tr-form");
const trComment = document.getElementById("tr-comment");
const trResult = document.getElementById("tr-result");
const trNumber = new Intl.NumberFormat("tr-TR", {minimumFractionDigits: 4, maximumFractionDigits: 4});

trComment.addEventListener("input", () => { trResult.textContent = ""; });
trForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = trComment.value.trim();
  if (!text) {
    trResult.textContent = "Türkçe bir yorum girin.";
    return;
  }
  const button = trForm.querySelector("button");
  button.disabled = true;
  trComment.readOnly = true;
  trResult.textContent = "Yorum analiz ediliyor…";
  try {
    const response = await fetch("/predict/tr", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text}),
    });
    if (!response.ok) throw new Error("prediction failed");
    const result = await response.json();
    const status = result.flagged ? "İnceleme için işaretlendi." : "Skor eşik altında.";
    trResult.textContent = `${status} Saldırganlık skoru ${trNumber.format(result.offensive_score)} · Karar eşiği ${trNumber.format(result.threshold)}`;
  } catch {
    trResult.textContent = "Türkçe pilot şu anda yanıt veremiyor. Tekrar deneyin.";
  } finally {
    trComment.readOnly = false;
    button.disabled = false;
  }
});
