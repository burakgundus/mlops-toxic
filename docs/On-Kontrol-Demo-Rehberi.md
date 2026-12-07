# mlops-toxic dönem projesi demosu

**MLOps & AI Systems · 25 Aralık 2026 · Yaklaşık 5 dakika**

## Sunumdan önce

1. [Canlı paneli](https://mlops-toxic-demoatsha256.onrender.com/) oturum açmadan aç. Render Free uyumuşsa modelin hazırlanmasını bekle. Hocanın deneyeceği adres bu bağlantı.
2. [Canlı /ready](https://mlops-toxic-demoatsha256.onrender.com/ready) isteğinin HTTP 200 ve `model_loaded=true` döndürdüğünü kontrol et. Deney kaydını göstermek için yerel MLflow'da `toxic-clf/1` ve ilişkili çalışmayı aç.
3. [Örnek JSON'u](../examples/ornek-yorumlar.json), [değerlendirme raporunu](degerlendirme.md) ve [59c1036 canlı dağıtım kaydını](https://github.com/burakgundus/mlops-toxic/actions/runs/47836345062) hazır tut.
4. İzlemeyi göstereceksen [yerel Prometheus ve Grafana demosunu](izleme.md) başlat ve örnek trafiği hazırla.

## Gösterim

| Süre | Ekran | Anlatım |
| --- | --- | --- |
| 0:35 | Sunum, problem | İngilizce yanıtlar altı bağımsız etiketle puanlanıyor. Moderatör, hangi yorumları önce inceleyeceğini belirliyor. |
| 0:55 | DVC ve MLflow | DVC işaretçisini ve MinIO'dan geri çekilen dosyanın MD5'ini göster. Great Expectations ve TF-IDF adımlarını anlat. MLflow'da `champion` takma adının canlı imajın kaynak modeliyle eşleştiğini göster. |
| 1:35 | Panel | **Örnekleri yükle → Yorumları analiz et**. Sekiz örneğin üçünün işaretlendiğini göster. **İşaretlenenler** filtresini seç, `find you` ara ve **6 etiketi göster** bölümünü aç. |
| 0:45 | JSON ve CSV | JSON dosyası sekmesinden örnek dosyayı içe aktar ve tekrar analiz et. Bir filtre açıkken CSV indir. CSV'nin sekiz analizin tamamını içerdiğini göster. |
| 0:45 | API ve CI/CD | `/docs` üzerinden `POST /predict` ile bir yorum gönder. `/ready` ve GitHub Actions'ta testten Render yayınına giden dört işi göster. CI konteyner denemesi sentetik model, yayımlama işi kayıtlı Jigsaw modeli kullanıyor. |
| 0:45 | Ölçüm ve sınırlar | Doğrulama ROC-AUC'si ile ayrı Jigsaw testinin precision, recall ve F1 değerlerini göster. X entegrasyonu için HTTP 402 durumunu ve yerel örneklerin kaynağını açıkla. |

İzleme için ayrıca 45 saniye ayır. Yerel Grafana ekranında demo trafiğinden oluşan gecikme, boş girdi ve işaretlenen yorum oranlarını göster. Komutlar ve ölçüm kaydı [izleme rehberinde](izleme.md).

Evidently gösteriminde önce kontrol HTML raporunu, sonra kısa yorum raporunu aç. 0,3 eşiğine karşı uzunluk bandı uzaklığı kontrolde 0,013, kısa yorumlarda 0,751. Uyarının bu kontrollü örnekle tetiklendiğini anlat. [Veri kayması sonuçları](veri-kaymasi.md)

MLflow'daki aday çalışmasında `keep_baseline` kararını göster. Ayrı testte adayın `threat` recall’ı %29,4’ten %42,7’ye çıktı. Precision %57,4’ten %46,4’e düştüğü için mevcut sürüm yayında kaldı. [Aday kıyaslaması](aday-model.md)

**Örnek yorum** “I will find you and hurt you.” için model skoru `toxic=0.8332`, `threat=0.3137`. Yorum `toxic` ile işaretlendi. `threat` skoru 0,5 altında kaldı. Bu örnek bağlamı okuyabilen bir moderatöre neden ihtiyaç olduğunu gösteriyor.

## Kredi gerektirmeyen X ve HTML gösterimi

1. Herkese açık bir X gönderisinden sınıfta gösterilebilecek birkaç İngilizce yanıtın metnini elle seç. Panelde **Metin girişi** sekmesine, her satıra bir yanıt gelecek şekilde yapıştır. Analiz sonuçlarını gösterirken kaynağı **X'ten elle aktarılan yanıtlar** olarak belirt.
2. **HTML demosu** sekmesini aç. **Demo yorum sayfasını aç** bağlantısı örnek gönderiyi ve dört yorumu gösterir. Panele dönüp **Yorumları analiz et** düğmesine bas. Panel bu yorumları HTML'den çıkarır. Canlı `59c1036` sürümünde dört yorum analiz edildi, ikisi işaretlendi ve CSV dört sonuç içerdi.

Resmî X API toplayıcısının önceki canlı denemesi HTTP 402 döndürdü. Otomatik HTML toplama, projenin kendi demo sayfasında gösteriliyor. [Canlı panel](https://mlops-toxic-demoatsha256.onrender.com/) · [X toplayıcısı](x-integration.md)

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
