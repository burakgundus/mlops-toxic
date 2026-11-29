# mlops-toxic dönem projesi demosu

**MLOps & AI Systems · 25 Aralık 2026 · Yaklaşık 5 dakika**

## Sunumdan önce

1. [Canlı paneli](https://mlops-toxic-demoatsha256.onrender.com/) oturum açmadan aç. Render Free uyumuşsa modelin hazırlanmasını bekle. Hocanın deneyeceği adres bu bağlantı.
2. [Canlı /ready](https://mlops-toxic-demoatsha256.onrender.com/ready) isteğinin HTTP 200 ve `model_loaded=true` döndürdüğünü kontrol et. Deney kaydını göstermek için yerel MLflow'da `toxic-clf/1` ve ilişkili çalışmayı aç.
3. [Örnek JSON'u](../examples/ornek-yorumlar.json), [değerlendirme raporunu](degerlendirme.md) ve [PR #2 CI kaydını](https://github.com/burakgundus/mlops-toxic/actions/runs/41438554610) hazır tut.

## Gösterim

| Süre | Ekran | Anlatım |
| --- | --- | --- |
| 0:35 | Sunum, problem | İngilizce yanıtlar altı bağımsız etiketle puanlanıyor. Moderatör, hangi yorumları önce inceleyeceğini belirliyor. |
| 0:55 | MLflow | DVC işaretçisi ve Great Expectations kontrollerinden sonra eğitim başlıyor. TF-IDF sadece eğitim bölümünde fit ediliyor. MLflow deney kaydını ve açık model sürümünü göster. |
| 1:35 | Panel | **Örnekleri yükle → Yorumları analiz et**. Sekiz örneğin üçünün işaretlendiğini göster. **İşaretlenenler** filtresini seç, `find you` ara ve **6 etiketi göster** bölümünü aç. |
| 0:45 | JSON ve CSV | JSON dosyası sekmesinden örnek dosyayı içe aktar ve tekrar analiz et. Bir filtre açıkken CSV indir. CSV'nin sekiz analizin tamamını içerdiğini göster. |
| 0:45 | API ve CI | `/docs` üzerinden `POST /predict` ile bir yorum gönder. `/ready` çıktısını ve GitHub Actions'taki `test` ile `container` işlerini göster. CI konteyner denemesi sentetik model kullanıyor. |
| 0:45 | Ölçüm ve sınırlar | Doğrulama ROC-AUC'si ile ayrı Jigsaw testinin precision, recall ve F1 değerlerini göster. X entegrasyonu için HTTP 402 durumunu ve yerel örneklerin kaynağını açıkla. |

**Örnek yorum** “I will find you and hurt you.” için model skoru `toxic=0.8332`, `threat=0.3137`. Yorum `toxic` ile işaretlendi. `threat` skoru 0,5 altında kaldı. Bu örnek bağlamı okuyabilen bir moderatöre neden ihtiyaç olduğunu gösteriyor.

**X ve scraping** Toplayıcı X API v2'den yapılandırılmış yanıt alır. HTML scraping, sayfanın HTML/DOM yapısından yorum metnini çıkarır. Canlı erişim denemesi HTTP 402 döndürdü. Gösterimde elle oluşturulmuş örnekler kullanılıyor.

## Panel açılmazsa

Önce canlı [hazırlık adresini](https://mlops-toxic-demoatsha256.onrender.com/ready) kontrol et. Sonra gerekirse aşağıdaki yerel yedek akışı kullan.

```powershell
Invoke-RestMethod http://127.0.0.1:18000/ready
docker compose @compose logs --tail 60 api mlflow
$body = Get-Content examples/ornek-yorumlar.json -Raw
Invoke-RestMethod http://127.0.0.1:18000/predict/batch -Method Post `
  -ContentType 'application/json' -Body $body | ConvertTo-Json -Depth 6
```

Model servisi hazır değilse, sunumdaki panel görüntüsünü daha önce alınmış bir demo kanıtı olarak göster. Ayrı Jigsaw testinin sonuçları ve model kimliği değerlendirme raporunda durur.
