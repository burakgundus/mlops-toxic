# Veri kayması sonrasında aday model değerlendirmesi

[Evidently demosu](veri-kaymasi.md), kısa yorumların uzunluk dağılımında inceleme uyarısı üretti. Bu uyarının ardından aday eğitimi ve kıyaslama akışını bir Jigsaw deneyiyle prova ettik. Aday, model değerlendirmesinde daha önce düşük recall görülen `threat` etiketini hedefler. Bu deneyin verisi Jigsaw’a aittir. Gerçek trafik için yeni etiketli veri ve ayrıca ölçüm gerekir.

## Eğitim ve karar ölçütleri

Aday, DVC ile doğrulanan aynı eğitim verisinden başlar. Great Expectations kontrolleri ve mevcut %80/%20 ayrımından sonra TF-IDF ile altı lojistik regresyon eğitilir. Yalnız `threat` sınıflandırıcısında pozitif örnek ağırlığı deney için önceden 4, negatif ağırlığı 1 olarak belirlenir. Eşik iki modelde de 0,5’tir. Aday yerel MLflow’da `toxic-clf-candidate` adıyla kaydolur. [Scikit-learn sınıf ağırlığı](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html)

Aynı ayrı Jigsaw yarışma testinde adayın manuel incelemeye uygun sayılması için üç koşul tanımlandı.

- `threat` recall mevcut modelden yüksek olmalı.
- `threat` precision mevcut model kadar yüksek olmalı.
- Altı etiketin ortalama F1 değeri korunmalı.

## Ölçülen sonuç

29 Kasım 2026’da Great Expectations 22 kontrolü geçti. Aday, 127.656 eğitim yorumuyla eğitildi. Ayrı yarışma testinde 89.186 etiketsiz satır çıkarıldı ve iki model de aynı 63.978 yorumda ölçüldü.

| 0,5 eşiğindeki ölçüm | Mevcut model | Aday |
| --- | ---: | ---: |
| `threat` precision | %57,4 | %46,4 |
| `threat` recall | %29,4 | %42,7 |
| `threat` F1 | 0,3887 | 0,4444 |
| Yakalanan gerçek tehdit | 62 / 211 | 90 / 211 |
| `threat` yanlış pozitif | 46 | 104 |
| Altı etiketin ortalama F1’i | 0,5259 | 0,5352 |

**Karar `keep_baseline`.** Recall ve ortalama F1 koşulları geçti. Precision düştüğü için mevcut model yayında kaldı. Diğer beş etiketin 0,5 eşiğindeki precision, recall ve F1 değerleri aynı çıktı. [Ölçüm JSON'u](evidence/jigsaw-candidate.json)

MLflow’da `toxic-clf-candidate/1` aşaması `None`, `toxic-clf/1` aşaması `Staging` olarak doğrulandı. Aday çalışmasında `holdout_decision` etiketi ve `holdout-comparison.json` artifact'i var. Canlıda `65d4efa` ve kayıtlı sekiz demo tahmini tekrar doğrulandı. [Aday MLflow çalışması](http://127.0.0.1:15000/#/experiments/1/runs/b537875840c04d399bd112eeeb5998c8) · [Canlı panel](https://mlops-toxic-demoatsha256.onrender.com/)

## Tekrar çalıştırma

[Değerlendirme rehberindeki](degerlendirme.md) Jigsaw test dosyalarını ve model sürümünü hazırla. Çıktı için yeni bir dosya adı seç. Komut yerel MLflow’da her çalıştırmada yeni bir aday sürümü oluşturur.

```powershell
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:15000'
poetry run python -X utf8 -m entrypoint.evaluate_candidate `
    --train data/01-raw/train.csv --test data/01-raw/test.csv.gz `
    --test-labels data/01-raw/test_labels.csv.gz --baseline-uri 'models:/toxic-clf/1' `
    --output data/04-predictions/jigsaw-candidate.json
```
