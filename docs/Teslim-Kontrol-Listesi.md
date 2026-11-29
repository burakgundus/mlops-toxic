# mlops-toxic teslim kontrol listesi

**Teslim 25 Aralık 2026 · Durum 29 Kasım 2026.** Ekim ayındaki ön sunumun beş aşaması teslim kapsamını belirliyor. Bu liste slaytları güncel uygulama ve kanıtlarla eşleştirir.

| Ön sunumdaki aşama | Güncel durum | Teslim için kalan |
| --- | --- | --- |
| 01 · Setup (s. 3) | Temiz Poetry kurulumu ve ayrı Docker Compose ortamı doğrulandı. | Son kaynak sürümünde kalite kontrollerini ve GitHub CI çalışmasını birlikte kaydet. |
| 02 · Data (s. 4) | 159.571 yorum, altı etiket, DVC işaretçisi ve MD5 doğrulandı. Great Expectations güncel akışta 22 kontrolü geçti. | DVC remote yerel. Sunumda planlanan paylaşılan MinIO remote henüz kurulmadı. |
| 03 · Model (s. 5) | TF-IDF, altı lojistik regresyon, Optuna, MLflow ve temiz Registry doğrulandı. Doğrulama ROC-AUC'si ve ayrı Jigsaw testi belgeli. | Canlı imajın model çalışma kimliği belli. MLflow `Production` aşaması veya canlı sürümü temsil eden bir alias henüz yapılandırılmadı. |
| 04 · Deploy (s. 6) | `main` üzerinde otomatik Docker build → GHCR → Render dağıtımı geçti. Canlıda `65d4efa`, panel ve sekiz tahmin doğrulandı. [GitHub Actions kaydı](https://github.com/burakgundus/mlops-toxic/actions/runs/46271643790/attempts/3) | Son teslim sürümünün Actions kaydını ve canlı bağlantısını sunuma ekle. |
| 05 · Monitor (s. 7) | Render `/ready` sağlık kontrolü ve yerel Prometheus/Grafana API izleme demosu çalışıyor. [İzleme rehberi](izleme.md) | Evidently drift raporu, uyarı ve aday model değerlendirmesi açık. |

## Teslim paketinin temeli

- [x] Docker, panel/değerlendirme ve otomatik dağıtım değişiklikleri sırasıyla PR #1, PR #2 ve PR #3 ile birleşti.
- [x] Ham verinin DVC MD5'ini ve veri doğrulamasını kaydet. 159.571 satıra ait eğitim dosyasının MD5'i eşleşti. Great Expectations 22 kontrolü geçti.
- [x] Taze Poetry ortamı ve ayrı Docker volume'larıyla kurulum yolunu doğrula. [Kurulum](../README.md) ve [ölçüm kayıtları](degerlendirme.md).
- [x] Panel, tekli/toplu API, JSON, filtre ve CSV akışını prova et. [Demo rehberi](On-Kontrol-Demo-Rehberi.md).
- [x] MLflow'daki tarihsel ROC-AUC'yi ve ayrı testteki etiket metriklerini raporla. [Değerlendirme](degerlendirme.md).
- [x] GitHub Actions kanıtını yerel değişikliklerin testlerinden ayır. [PR #2 CI çalışması](https://github.com/burakgundus/mlops-toxic/actions/runs/41438554610).
- [x] `65d4efa` için ana dalda test, konteyner, yayımlama ve canlı dağıtım adımlarını doğrula. [Tam CI/CD kaydı](https://github.com/burakgundus/mlops-toxic/actions/runs/46271643790/attempts/3)
- [x] Canlı HTTPS bağlantısını oturum açmadan test et. Render Free üzerinde tekli tahmin, sekiz örnek JSON, filtre ve sekiz satır CSV doğrulandı. [Canlı panel](https://mlops-toxic-demoatsha256.onrender.com/)
- [x] API izleme demosunu kayıtlı modelle çalıştır. Prometheus sayaçlarını, Grafana sorgularını ve demo trafiğini [izleme rehberinde](izleme.md) kaydet.
- [ ] Sunumu teslim edilecek makine ve ekranla bir kez prova et. MLflow sürümünü, panel JSON'unu ve yedek kanıtları sunumdan önce aç.

## Kalan işleri tamamlama sırası

1. Evidently ile sürümü sabit bir referans veri kümesini ayrı bir örnek grupla karşılaştır. Ön sunumdaki 0,3 önerisini seçilen drift metriği üzerinde gerekçelendir. Uyarıyı ve aday modelin etiketli değerlendirmesini göster.
2. Paylaşılan DVC remote ve canlı modelin Registry'deki terfisini tamamla veya sunumda kapsam kararını açıkça belirt.
3. Son teslim commit'ini, CI/CD kanıtını, değerlendirmeyi ve izleme demosunu sunuma ekle. Canlı moderasyon akışını prova et.

## X entegrasyonu

Canlı panel örnek JSON ile çalışıyor. Resmî X API toplayıcısının canlı erişimi önceki denemede HTTP 402 döndürdü. Canlı X erişimi ve HTML scraping ayrı kapsam kararları. HTML gösterimi gerekirse kontrol ettiğimiz bir sayfadan örnek metni çıkarıp JSON olarak panele verebiliriz. [X entegrasyonu](x-integration.md)
