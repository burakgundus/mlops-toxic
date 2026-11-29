# Evidently ile veri kayması demosu

İngilizce Jigsaw yorumlarında karakter uzunluğu bandı ve modelin `toxic` skor dağılımı izlenir. Ham metin ve tekil yorum ID'leri rapora girmez. Örnek seçimi DVC işaretçisindeki MD5 ile doğrulanan `train.csv` dosyasından başlar.

## Tekrar çalıştırma

Önce [README'deki temiz MLflow kurulumunda](../README.md) veri dosyasını ve kaydedilmiş model sürümünü hazırla. Bu denemede `toxic-clf/1` ve yerel MLflow portu `15000` kullanıldı. Depo kökünde çalıştır.

```powershell
poetry install --with monitoring
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:15000'
poetry run python -m entrypoint.drift_report --train data/01-raw/train.csv --model-uri 'models:/toxic-clf/1' --output data/04-predictions/drift-demo
```

Aynı komutu tekrar çalıştırırken yeni bir çıktı dizini seç. Çıktılar `control.html`, `short_comments.html` ve `summary.json`. Özette veri MD5'i, örnek ID listelerinin SHA-256 değerleri, kullanılan model çalışması ve karar bulunur. Evidently, Poetry'nin isteğe bağlı izleme grubundadır. API Docker imajı ana bağımlılık grubunu kurar.

## Örnek seçimi ve uyarı

Eğitimde kullanılan ayrım yeniden oluşturulur. `toxic` etiketine göre tabakalanan ayrımda %20 doğrulama payı ve seed 42 kullanılır. Raporlama, bu doğrulama kümesindeki 31.915 satırdan sabit tohumla üç kesişimsiz 1.000 yorum grubu seçer. Referans ve kontrol rastgele örneklenir. Üçüncü grup kalan yorumlardan 40 karakter ve altındakileri alır. Böylece aynı modelle uzunluk dağılımındaki kasıtlı değişim sınanır.

Evidently aralıkları 1–40, 41–100, 101–250, 251–1.000 ve 1.001+ karakter olarak karşılaştırır. İkinci dağılım `toxic` skorudur. İkisinde de Jensen–Shannon uzaklığı kullanılır. Ön sunumdaki 0,3 değeri bu demo için uzaklık eşiğidir. Bir uzaklık 0,3 veya üstündeyse JSON özeti `review_required` yazar. Canlı dağılımlara göre eşik kalibrasyonu ileride yapılabilir. [Evidently uzaklık ve eşik belgeleri](https://docs.evidentlyai.com/metrics/customize_data_drift)

| Grup | Medyan karakter | Uzunluk bandı uzaklığı | `toxic` skoru uzaklığı | Karar |
| --- | ---: | ---: | ---: | --- |
| Sabit referans | 204,5 | | | Diğer gruplarla karşılaştırma tabanı |
| Kontrol | 205 | 0,0129 | 0,0498 | Eşik altında |
| Kısa yorumlar | 29 | 0,7509 | 0,1411 | Uzunluk bandı için incele |

Ölçüm kontrollü Jigsaw örneklerine aittir. Modelin performansı [ayrı etiketli Jigsaw testinde](degerlendirme.md) ölçülür. Kayma uyarısı sonrası uçtan uca adım, etiketli yeni örnekler toplamak ve aday modeli ayrı değerlendirme verisi üzerinde mevcut sürümle karşılaştırmaktır. Bu demo eğitim ve dağıtım işlemlerini tetiklemez. [Ölçüm JSON'u](evidence/evidently-drift.json)
