# mlops-toxic

İngilizce kullanıcı yorumlarını altı etiketle puanlayan bir moderasyon destek sistemi. Panel, inceleme önceliği için yorumları işaretler. Moderatör, metni bağlamıyla değerlendirip kararı verir.

`toxic` · `severe_toxic` · `obscene` · `threat` · `insult` · `identity_hate`

[English presentation](docs/MLOps-Toxic-English.pdf) · [Demo rehberi](docs/On-Kontrol-Demo-Rehberi.md)

## Canlı demo

[Yorum inceleme panelini aç](https://mlops-toxic-demoatsha256.onrender.com/). Hesap gerekmeden İngilizce veya Türkçe yorum yazabilir veya [örnek JSON'u](examples/ornek-yorumlar.json) yükleyebilirsin. Sonuçları filtreleyip CSV indirebilirsin. [Model hazır mı?](https://mlops-toxic-demoatsha256.onrender.com/ready) · [API belgeleri](https://mlops-toxic-demoatsha256.onrender.com/docs)

7 Aralık 2026’da `59c1036` sürümünün canlı `/ready` yanıtı doğrulandı. Sekiz referans tahmin kayıtlı sonuçlarla eşleşti. **HTML demosu** sekmesi örnek sayfanın HTML’inden dört yorum çekti, model ikisini işaretledi ve indirilen CSV dört sonucu içerdi. [Dağıtım kaydı](https://github.com/burakgundus/mlops-toxic/actions/runs/47836345062)

Render Free bir süre kullanılmazsa servis uyur ve ilk açılış bekletebilir. Yayın, MLflow'da `716df1feb17d46a196cc441b03c381d3` çalışmasında kaydedilen modeli doğrulanmış Docker imajından yükler. Demo örnek JSON ile çalışır. [Render Free davranışı](https://render.com/docs/free)

Herkese açık X yanıtlarını **Metin girişi** sekmesine elle aktarabilirsin. Resmî X API toplayıcısının önceki isteği HTTP 402 döndürdü. [Ücretsiz demo akışı](docs/On-Kontrol-Demo-Rehberi.md#kredi-gerektirmeyen-x-ve-html-gösterimi) · [CI/CD ve geri dönüş](docs/dagitim.md)

## İlk kurulum ve demo

Gerekenler: Windows ve PowerShell, Python 3.11, Poetry 2.5.1, Docker Desktop (Linux konteynerleri). Komutları proje kökünde çalıştır. Panel ve değerlendirme komutu için bu dosyaları içeren teslim kopyasını kullan.

### 1. Bağımlılıkları ve veriyi hazırla

```powershell
poetry env use 3.11
poetry sync --no-interaction
```

[Jigsaw yarışma verisinden](https://www.kaggle.com/competitions/jigsaw-toxic-comment-classification-challenge/data) `train.csv.zip` dosyasını edin. İçindeki `train.csv` dosyasını `data/01-raw/train.csv` olarak kaydet. DVC'nin yerel kopyası erişilebiliyorsa `poetry run dvc pull data/01-raw/train.csv.dvc` da aynı dosyayı getirir. Git'te veri işaretçisi bulunur. Varsayılan DVC remote, geliştirme makinesindeki `C:\dev\dvc-storage` klasörüne işaret eder. S3 uyumlu alternatif için [yerel MinIO ile DVC akışına](docs/veri-surumleme.md) bak.

```powershell
$expected = '791e42335500c447273a7dc85f58239e'
$actual = (Get-FileHash data/01-raw/train.csv -Algorithm MD5).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw "train.csv MD5 uyuşmuyor: $actual" }
```

### 2. Temiz Registry'de modeli oluştur

Bu akış `mlops-toxic-clean` adlı ayrı bir Compose projesi ve ayrı volume'lar kullanır. Daha önce o proje adıyla eğitim yaptıysan boş Registry denemesi için kullanılmamış bir proje adı seç. Temiz akışta MLflow `15000`, API ve panel `18000` portunda açılır.

```powershell
$compose = @('-p', 'mlops-toxic-clean', '-f', 'docker/docker-compose.yml', '-f', 'docker/compose.clean.yml')
docker compose @compose config --quiet
docker compose @compose up -d --wait postgres mlflow
$env:APP_ENV = 'local'
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:15000'
poetry run python -X utf8 -m entrypoint.train
```

Eğitim komutu Great Expectations kontrollerini çalıştırır, metni temizler, TF-IDF özelliklerini üretir ve altı lojistik regresyon modelini eğitir. MLflow deney kaydını ve pyfunc modelini tutar. `-X utf8` Windows'ta MLflow'un konsol çıktısını UTF-8 olarak işler. İlk başarılı çalışmada `registered toxic-clf version 1` satırını görürsün. Model Registry'deki sürüm numarasını aşağıda kullan.

```powershell
$env:MODEL_URI = 'models:/toxic-clf/1'
docker compose @compose up -d --build --wait api
docker compose @compose ps
Invoke-RestMethod http://127.0.0.1:18000/ready
```

Model Registry [MLflow arayüzünde](http://127.0.0.1:15000/) bulunur. İlk kurulumun ardından açık bir Registry sürümüyle aynı model yeniden yüklenebilir. `MODEL_URI` değiştiğinde `docker compose @compose up -d --force-recreate api` ile yeni ayarı uygula. Çalışmayı durdurmak için `docker compose @compose stop` komutu volume'ları saklar.

### 3. Paneli ve API'yi aç

[Paneli](http://127.0.0.1:18000/) aç. **Örnekleri yükle → Yorumları analiz et** akışını dene. JSON dosyası sekmesinde [örnek yorum dosyasını](examples/ornek-yorumlar.json) seçebilirsin. Durum/etiket filtrelerini, metin aramasını, altı skoru ve CSV indirmeyi kullan. Ayrıntılar [panel rehberinde](docs/local-ui.md).

```powershell
Invoke-RestMethod http://127.0.0.1:18000/predict -Method Post `
  -ContentType 'application/json' -Body '{"text":"Thank you for your help."}'
$body = Get-Content examples/ornek-yorumlar.json -Raw
Invoke-RestMethod http://127.0.0.1:18000/predict/batch -Method Post `
  -ContentType 'application/json' -Body $body | ConvertTo-Json -Depth 6
```

| Uç nokta | İşlev |
| --- | --- |
| `GET /health` | API sürecinin durumu ve `model_loaded` |
| `GET /ready` | Model hazırsa 200, yüklenemediyse 503 |
| `POST /predict` | Tek yorum |
| `POST /predict/tr` ve `POST /predict/tr/batch` | Türkçe genel saldırganlık skoru, tek yorum veya 1–100 yorum |
| `POST /predict/batch` | Girdi sırasını koruyarak 1–100 yorum |
| `GET /docs` | [İnteraktif API belgeleri](http://127.0.0.1:18000/docs) |

Her tahmin altı skor, `flagged_labels` ve `is_toxic` alanı döndürür. Yuvarlama öncesinde 0,5 ve üzerindeki skorlar işaretlenir. Model yoksa tahmin istekleri HTTP 503 döner.

## API izleme

Yerel Compose izleme katmanı Prometheus ile tahmin metriklerini toplar ve Grafana'da gecikme, hata, boş girdi ve işaretlenen yorum oranlarını gösterir. [Kurulum ve ölçüm demosu](docs/izleme.md).

Evidently, sabit Jigsaw referansına karşı yorum uzunluğunu ve modelin `toxic` skor dağılımını karşılaştırır. [Veri kayması raporu ve yeniden üretim komutu](docs/veri-kaymasi.md).

## Mevcut yerel ortamı kullanma

Geliştirme Compose dosyası API için `8000`, MLflow için `5000`, PostgreSQL için `5432` portunu kullanır. Mevcut `docker` projesine başlamadan önce hangi kayıtlı model sürümünü kullanacağını kontrol et.

```powershell
docker compose -f docker/docker-compose.yml up -d --wait postgres mlflow
$env:MODEL_URI = 'models:/toxic-clf/2'  # Yalnızca bu sürüm ortamında varsa
docker compose -f docker/docker-compose.yml up -d --build --wait api
Invoke-RestMethod http://127.0.0.1:8000/ready
```

MLflow, yeni deneylerde artifact'leri HTTP üzerinden sunar. Eski deneylerin artifact adresleri kayıtta kalır. API'nin salt okunur `/mlruns` montajı bu dizin altında kayıtlı eski modelleri destekler. Model yükleme hatasında `docker compose @compose logs --tail 60 api mlflow` çalıştır ve Registry'deki sürüm ile artifact adresini kontrol et.

## Eğitim ve değerlendirme

- Ham Jigsaw verisi `data/01-raw` altında DVC ile izlenir. Great Expectations gerekli alanları, eksik değerleri ve ikili etiketleri kontrol eder.
- `data/02-preprocessed` temizlenen metni, `data/03-features` TF-IDF çıktılarını tutar. Vektörleştirici yalnız eğitim bölümünde fit edilir. Ayırma oranı %80/%20, seed 42, tabakalama `toxic` etiketine göre.
- `poetry run python -m src.pipelines.tuning_pipeline` Optuna denemelerini MLflow'a yazar. `poetry run python -m entrypoint.inference` kayıtlı modelle dosya tabanlı toplu çıkarım çalıştırır.
- Tarihsel doğrulama ROC-AUC'si, bağımsız Jigsaw test metrikleri ve yeniden üretim komutu [değerlendirme raporunda](docs/degerlendirme.md). Sunum akışı için [demo rehberi](docs/On-Kontrol-Demo-Rehberi.md) ve [teslim kontrol listesi](docs/Teslim-Kontrol-Listesi.md).

## Geliştirme kontrolleri

```powershell
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy src/
poetry run mypy --strict src/api/main.py src/ingestion entrypoint/collect_x.py entrypoint/evaluate.py
poetry run pytest -q
docker compose -f docker/docker-compose.yml config --quiet
```

GitHub Actions kalite işinden sonra API imajını derler. Konteyner kontrolü sentetik bir pyfunc ile `/ready`, `/predict` ve root olmayan kullanıcıyı sınar. Eğitim ve değerlendirme kanıtları ayrıca MLflow kayıtlarından ve değerlendirme raporundan gelir.

## Türkçe pilot ve moderatör kararları

Türkçe bölümünde **Üçünü yükle** ile toplu analizi deneyin. İki dilde de moderatör kararları tarayıcıda mevcut analiz boyunca saklanır. Yeni analizden önce CSV indirin. [Türkçe pilot](docs/turkce-pilot.md) · [Tehdit deneyleri](docs/tehdit-ve-turkce-deneyleri.md)

## Sosyal medya ve HTML demosu

X yanıtlarını elle aktarabilirsiniz. **HTML demosu**, projenin kendi sayfasındaki dört yorumu çıkarır. Önceki resmî X API denemesi kredi gereksinimiyle HTTP 402 döndürdü. [Toplayıcı ve HTML akışı](docs/x-integration.md)

Tsai ve arkadaşlarının arşivinden seçilen 90 yanıttan 12’si önceki sürümde işaretlendi. İnsanların algıladığı saldırganlık ile Jigsaw etiketleri farklı ölçütlerdir. [Ölçüm kaydı](docs/evidence/archived-replies.json) · [Araştırma](https://aclanthology.org/2024.emnlp-main.259/)
