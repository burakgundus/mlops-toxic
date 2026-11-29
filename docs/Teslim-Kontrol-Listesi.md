# mlops-toxic teslim kontrol listesi

**Teslim 25 Aralık 2026 · Durum 29 Kasım 2026.** Ekim ayındaki ön sunumun beş aşaması teslim kapsamını belirliyor. Bu liste slaytları güncel uygulama ve kanıtlarla eşleştirir.

| Ön sunumdaki aşama | Güncel durum | Teslim için kalan |
| --- | --- | --- |
| 01 · Setup (s. 3) | Temiz Poetry kurulumu ve ayrı Docker Compose ortamı doğrulandı. | Son kaynak sürümünde kalite kontrollerini ve GitHub CI çalışmasını birlikte kaydet. |
| 02 · Data (s. 4) | 159.571 yorum, altı etiket, DVC işaretçisi ve MD5 doğrulandı. Great Expectations güncel akışta 22 kontrolü geçti. | DVC remote yerel. Sunumda planlanan paylaşılan MinIO remote henüz kurulmadı. |
| 03 · Model (s. 5) | TF-IDF, altı lojistik regresyon, Optuna, MLflow ve temiz Registry doğrulandı. Doğrulama ROC-AUC'si ve ayrı Jigsaw testi belgeli. | Canlı imajın model çalışma kimliği belli. MLflow `Production` aşaması veya canlı sürümü temsil eden bir alias henüz yapılandırılmadı. |
| 04 · Deploy (s. 6) | FastAPI, çok aşamalı Docker, GHCR'da özel imaj ve Render Free HTTPS yayını çalışıyor. | `main` birleşiminden sonra otomatik build → push → deploy henüz yok. Canlı imaj tek Uvicorn süreciyle çalışıyor. |
| 05 · Monitor (s. 7) | Render `/ready` sağlık kontrolü çalışıyor. | Prometheus gecikme yüzdelikleri ve oranları, Grafana paneli, Evidently drift raporu ve uyarı/yeniden eğitim akışı henüz doğrulanmadı. |

## Teslim paketinin temeli

- [x] Asıl depo ile uzak dalları karşılaştır. PR #1 birleşti ve PR #2 açık. Uzak `feat/x-integration` ucu `b929a52`. Panel ve teslim düzenlemeleri yerel ağaçta.
- [x] Ham verinin DVC MD5'ini ve veri doğrulamasını kaydet. 159.571 satıra ait eğitim dosyasının MD5'i eşleşti. Great Expectations 22 kontrolü geçti.
- [x] Taze Poetry ortamı ve ayrı Docker volume'larıyla kurulum yolunu doğrula. [Kurulum](../README.md) ve [ölçüm kayıtları](degerlendirme.md).
- [x] Panel, tekli/toplu API, JSON, filtre ve CSV akışını prova et. [Demo rehberi](On-Kontrol-Demo-Rehberi.md).
- [x] MLflow'daki tarihsel ROC-AUC'yi ve ayrı testteki etiket metriklerini raporla. [Değerlendirme](degerlendirme.md).
- [x] GitHub Actions kanıtını yerel değişikliklerin testlerinden ayır. [PR #2 CI çalışması](https://github.com/burakgundus/mlops-toxic/actions/runs/41438554610).
- [ ] Gönderilecek commit kapsamını seç. Uzak dala push ve PR birleştirme kararları Burak'a ait. Gönderilen commit üzerinde CI'yı ayrıca doğrula.
- [x] Canlı HTTPS bağlantısını oturum açmadan test et. Render Free üzerinde tekli tahmin, sekiz örnek JSON, filtre ve sekiz satır CSV doğrulandı. [Canlı panel](https://mlops-toxic-demoatsha256.onrender.com/)
- [ ] Sunumu teslim edilecek makine ve ekranla bir kez prova et. MLflow sürümünü, panel JSON'unu ve yedek kanıtları sunumdan önce aç.

## Kalan işleri tamamlama sırası

1. Yerel değişiklikleri kapsamlarına göre ayır ve gönderilecek sürümü seç. PR #2'nin güncel sürümünde test ve container işlerini doğrula.
2. `main` birleşiminde imajı bir sürüme bağlayan build → GHCR push → Render deploy adımlarını kur. Dağıtım bitince canlı `/ready` ve örnek tahmin sonucunu doğrula.
3. Prometheus'ta p50/p95/p99 gecikme, hata, boş girdi ve işaretlenen yorum oranı için metrik üret. Grafana'da göster. Örnek yorumlarla metriklerin değiştiğini doğrula.
4. Evidently ile sürümü sabit bir referans veri kümesini ayrı bir örnek grupla karşılaştır. Ön sunumdaki 0,3 önerisini seçilen drift metriği üzerinde gerekçelendir. Önce uyarıyı ve aday model eğitimini göster. Adayın etiketli değerlendirmesini ve canlıya geçiş kararını kaydet.
5. Paylaşılan DVC remote ve canlı modelin Registry'deki terfisini tamamla veya sunumda kapsam kararını açıkça belirt.

## X entegrasyonu

Canlı panel örnek JSON ile çalışıyor. Resmî X API toplayıcısının canlı erişimi önceki denemede HTTP 402 döndürdü. Canlı X erişimi ve HTML scraping ayrı kapsam kararları. HTML gösterimi gerekirse kontrol ettiğimiz bir sayfadan örnek metni çıkarıp JSON olarak panele verebiliriz. [X entegrasyonu](x-integration.md)
