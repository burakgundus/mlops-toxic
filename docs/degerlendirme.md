# Model değerlendirmesi

**27 Kasım 2026 · Jigsaw Toxic Comment Classification Challenge**

## Tarihsel doğrulama sonucu

MLflow `toxic-clf` deneyindeki `baseline-tfidf-logreg` çalışması `ad9e073cb8084087b4c422afea07b0a7`, yerel eski Registry'de `toxic-clf/2`. Kayda göre `mean_auc=0.9801937188758716`. Bu, `train.csv` içinden ayrılan doğrulama kümesinde altı ROC-AUC'nin eşit ağırlıklı ortalaması. Eğitimde 127.656, doğrulamada 31.915 yorum var. Ayırma %80/%20, seed 42, `toxic` ile tabakalı. TF-IDF, 50.000 özelliğe kadar unigram/bigram kullanır ve eğitim bölümü üzerinde fit edilir. Lojistik regresyon `C=4.0`, `liblinear`.

| Etiket | Tarihsel doğrulama ROC-AUC |
| --- | ---: |
| `toxic` | 0,9738 |
| `severe_toxic` | 0,9840 |
| `obscene` | 0,9845 |
| `threat` | 0,9803 |
| `insult` | 0,9778 |
| `identity_hate` | 0,9808 |

Ayrı Optuna üst deneyi `d184bb46bbfd4f3a95b758a5d25ed82f` altı deneme kaydetti. En iyi kayıt `0,980464` doğrulama ROC-AUC, `C≈2,066`, 50.000 özellik. Yukarıdaki metrikler kayıtlı baseline modeline ait. [Tarihsel baseline kaydı](http://localhost:5000/#/experiments/2/runs/ad9e073cb8084087b4c422afea07b0a7) · [Optuna üst deneyi](http://localhost:5000/#/experiments/2/runs/d184bb46bbfd4f3a95b758a5d25ed82f).

## Ayrı yarışma testinde 0,5 eşiği

Modeli yeni Registry'de baştan eğitip `models:/toxic-clf/1` olarak kaydettik. MLflow çalışma kimliği `716df1feb17d46a196cc441b03c381d3`. Aynı doğrulama ROC-AUC değerleri yeniden üretildi. Ayrı testte aşağıdaki per-label metrikler kurtarılan sürüm 2 ile de birebir eşleşti. Test, Jigsaw yarışmasının ayrı `test.csv` ve `test_labels.csv` dosyaları üzerinde çalıştı. Dosyalar ID ile bire bir eşleştirildi. Eğitim ID'leriyle kesişim bulunmadı. Altı etiketi de `-1` olan 89.186 satır çıkarıldı ve **63.978 puanlanabilir yorum** kaldı. Pozitif destek, ilgili etikette gerçek pozitif örnek sayısı. [Yarışma veri tanımı](https://www.kaggle.com/competitions/jigsaw-toxic-comment-classification-challenge/data) · [Ham ölçüm JSON'u](evidence/jigsaw-test.json) · [Yeni MLflow çalışması](http://127.0.0.1:15000/#/experiments/1/runs/716df1feb17d46a196cc441b03c381d3).

| Etiket | Pozitif destek | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: | ---: |
| `toxic` | 6.090 | 0,640 | 0,715 | 0,675 | 0,958 |
| `severe_toxic` | 367 | 0,370 | 0,327 | 0,347 | 0,982 |
| `obscene` | 3.691 | 0,761 | 0,634 | 0,692 | 0,971 |
| `threat` | 211 | 0,574 | 0,294 | 0,389 | 0,991 |
| `insult` | 3.427 | 0,743 | 0,529 | 0,618 | 0,965 |
| `identity_hate` | 712 | 0,702 | 0,315 | 0,435 | 0,976 |

Örneğin `threat` test ROC-AUC'si 0,991 iken 0,5 eşiği 211 pozitif örneğin 62'sini işaretledi. ROC-AUC farklı eşiklerdeki sıralama ölçüsüdür. Recall seçilen eşikte yakalanan pozitiflerin oranını gösterir. Türkçe ve X yorumları bu ölçümün kapsamı dışında.

## Doğrulamada seçilen eşiklerin test karşılaştırması

Aynı 31.915 yorumluk doğrulama bölümünde etiket başına F1'i en yüksek yapan eşik seçildi. Eşit F1 durumunda daha yüksek eşik alındı. Bu eşikler sabitlenerek ayrı yarışma testine uygulandı. Servis ve panel 0,5 eşiğini kullanıyor. Tablodaki eşikler gösterim için yuvarlanmıştır, uygulanan tam değerler JSON'da.

| Etiket | Doğrulamada seçilen eşik | Test precision | Test recall | Test F1 |
| --- | ---: | ---: | ---: | ---: |
| `toxic` | 0,2741 | 0,539 | 0,824 | 0,652 |
| `severe_toxic` | 0,1330 | 0,245 | 0,657 | 0,357 |
| `obscene` | 0,1954 | 0,602 | 0,784 | 0,681 |
| `threat` | 0,0586 | 0,347 | 0,687 | 0,461 |
| `insult` | 0,2324 | 0,591 | 0,702 | 0,642 |
| `identity_hate` | 0,1355 | 0,471 | 0,605 | 0,530 |

`threat` için doğrulamada seçilen eşik, test recall'ını %29,4'ten %68,7'ye çıkardı. Aynı testte yanlış pozitifler 46'dan 273'e çıktı. Canlı kullanım için bu değişim moderatörün inceleme yüküyle birlikte değerlendirilmelidir.

## Yeniden üretim

README'deki eğitim ve kurulum adımlarını tamamla. Yarışma sayfasından `test.csv` ve `test_labels.csv` dosyalarını edin veya aşağıdaki sürümü sabitlenmiş gzip kopyalarını kullan.

```powershell
$source = 'https://huggingface.co/datasets/Heliosoph/Jigsaw-Toxic-Comments/resolve/78e67fb081bc05846a90e944d7bb8f2f4d36e438'
Invoke-WebRequest "$source/test.csv.gz" -OutFile data/01-raw/test.csv.gz
Invoke-WebRequest "$source/test_labels.csv.gz" -OutFile data/01-raw/test_labels.csv.gz
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:15000'
poetry run python -X utf8 -m entrypoint.evaluate --model-uri 'models:/toxic-clf/1' `
  --test data/01-raw/test.csv.gz --test-labels data/01-raw/test_labels.csv.gz `
  --compare-validation-thresholds
```

`--compare-validation-thresholds` bu depodaki %80/%20 baseline akışı ile üretilmiş model içindir. Yalnızca servis eşiğini ölçmek için bu seçeneği çıkar. Ölçümde kullanılan gzip SHA-256 değerleri:

- `test.csv.gz` `40cd6891a0f9c33368943b1374c7efbdd1bb3b24cd8bea71429b9e8099383a70`
- `test_labels.csv.gz` `cea0ae020fdd45fccad581a30494c93b47b3af70fc9b0bec4be9a3e50ccf54cc`

Aynadaki `train.csv.gz` açıldığında, sonuç DVC işaretçisindeki eğitim MD5'iyle eşleşti. Test dosyaları yukarıdaki sürümde sabitlendi. [Veri aynası](https://huggingface.co/datasets/Heliosoph/Jigsaw-Toxic-Comments/tree/78e67fb081bc05846a90e944d7bb8f2f4d36e438).

## Uçtan uca doğrulama

- Sıfırdan Poetry sanal ortamı oluşturuldu ve `poetry sync` kilit dosyasından tamamlandı. DVC uzak klasöründen veri ayrı bir dizine çekildi, MD5 işaretçiyle eşleşti.
- Ayrı Docker projesinde boş PostgreSQL ve MLflow volume'larıyla başlandı. Great Expectations 22 kontrolü geçti. Eğitim tamamlandı ve Registry sürüm 1 oluştu. API modeli MLflow HTTP artifact proxy'si üzerinden, `/mlruns` montajı olmadan yükledi. UID 10001 ve `/ready` HTTP 200 ile doğrulandı.
- Chrome'da örneklerden 8 yorum işlendi, 3 yorum işaretlendi. Durum ve etiket filtreleri, arama, altı skor, `comments` ve `replies` JSON girişi ve sekiz satırlık CSV doğrulandı. HTTP kontrolleri `/health`, `/ready`, `/predict`, `/predict/batch` ve `/docs` uç noktalarını kapsadı. Boşluklardan oluşan yorum HTTP 400 döndürdü. [Demo API çıktısı](evidence/panel-demo.json).
- Son kaynak ağacında 52 pytest testi geçti. Ruff ve format kontrolü, Mypy `src/` ve sıkı Mypy kontrolleri geçti. Pytest 12 bağımlılık uyarısı verdi. GitHub Actions [başarılı PR #2 kaydı](https://github.com/burakgundus/mlops-toxic/actions/runs/41438554610) `b929a52` commit'ini kapsıyor.
- Temiz kurulumda MLflow'un Windows konsol kodlaması ve Windows artifact ayraçlarının Linux'ta çözülmesi için iki sorun giderildi. `-X utf8` ile eğitim sıfır çıkış kodu verdi. Artifact yolunu kapsayan test eklendi ve Linux API yeni Registry sürümünü yeniden yükledi.
