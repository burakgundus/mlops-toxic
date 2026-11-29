# Prometheus ve Grafana ile API izleme

Grafana, tahmin API'sinin ürettiği metrikleri Prometheus üzerinden gösterir. Bu kurulum yerel Docker Compose trafiğini ölçer. Hoca, moderasyon panelini Render’daki canlı adresten deneyebilir. [Canlı moderasyon paneli](https://mlops-toxic-demoatsha256.onrender.com/)

## Başlatma

Önce [README'deki temiz Compose ve MLflow adımlarıyla](../README.md) bir model kaydet. Orada kullandığın Compose proje adını ve Registry sürümünü aşağıdaki komutlara yaz.

```powershell
$env:MODEL_URI = 'models:/toxic-clf/1'
$compose = @('-p', 'mlops-toxic-clean', '-f', 'docker/docker-compose.yml', '-f', 'docker/compose.clean.yml', '-f', 'docker/compose.monitoring.yml')
docker compose @compose up -d --build --wait
```

- [Yerel API hazırlık kontrolü](http://127.0.0.1:18000/ready)
- [Prometheus hedefleri](http://127.0.0.1:19090/targets) ekranında `toxic-api` hedefi `UP` görünmeli. Tarama aralığı beş saniyedir.
- [Grafana tahmin izleme paneli](http://127.0.0.1:13000/d/toxic-moderation) veri kaynağını ve grafikleri Compose yapılandırmasından yükler.

Grafana ve Prometheus portları loopback'e bağlıdır. Grafana salt okunur misafir erişimiyle açılır. API'nin `/metrics` yolu Compose izleme katmanındaki `ENABLE_METRICS=true` ayarı ile açılır. Sayaçlar tek API sürecine aittir ve süreç yeniden başladığında sıfırlanır. Metrikler yorum metni ve kullanıcı bilgisi içermez.

## Demo trafiği

Prometheus hedefi `UP` olduktan sonra depo kökünde bu komutları çalıştır. Beş turda 40 yorum analiz edilir ve beş boş girdi reddedilir.

```powershell
$sample = [Text.Encoding]::UTF8.GetBytes((Get-Content examples/ornek-yorumlar.json -Raw -Encoding UTF8))
1..5 | ForEach-Object {
    $result = Invoke-RestMethod http://127.0.0.1:18000/predict/batch -Method Post -ContentType 'application/json' -Body $sample
    "$(@($result.results).Count) yorum, $(@($result.results | Where-Object is_toxic).Count) işaretlenen"
    '{"text":" "}' | curl.exe -s -o NUL -w '%{http_code}\n' -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:18000/predict
    Start-Sleep -Seconds 5
}
```

Grafana'da gecikme eğrilerini ve istek oranlarını göster. Sadece bu trafik varken boş istek oranı yaklaşık %50, işaretlenen yorum oranı %37,5 olur.

| Grafik | Hesap |
| --- | --- |
| Tahmin gecikmesi | Tekli ve toplu tahmin isteklerinin histogramından p50, p95 ve p99 tahmini. Toplu tahmin bir HTTP isteği olarak ölçülür. |
| İstek sonuçları | HTTP durum sınıfına göre saniyedeki tahmin isteği. |
| Hata ve boş girdi oranı | `4xx`, `5xx` ve boş girdi isteklerinin tüm tahmin isteklerindeki ayrı payı. Boş metin ve boş batch, `4xx` içinde de görünür. |
| İşaretlenen yorum oranı | İşaretlenen yorumların başarıyla analiz edilen yorumlara oranı. Model performansı için [etiketli Jigsaw testine](degerlendirme.md) bak. |

İstek gelmeyen pencerelerde oran hesaplanamaz. Demo sonunda yalnız izleme servislerini durdurmak için `docker compose @compose stop prometheus grafana` çalıştır.

## Doğrulama kaydı

29 Kasım 2026’da Docker Compose, MLflow Registry’den `toxic-clf/1` modelini yükledi. Prometheus hedefinin `UP` olduğu ve Grafana'da dört grafiğin yüklendiği doğrulandı.

| Kontrol | Ölçülen sonuç |
| --- | --- |
| Prometheus sayaç farkı | 5 başarılı batch, 5 boş girdi için HTTP 400, 0 sunucu hatası, 10 gecikme gözlemi |
| Yorum sayaç farkı | 40 yorum, 15 işaretlenen, 25 işaretlenmeyen. Sekiz örneğin tahminleri her turda kayıtlı JSON ile eşleşti. |
| Grafana sorguları | %50 boş girdi, %50 istemci hatası, %0 sunucu hatası, %37,5 işaretlenen yorum |
| Histogram yüzdelikleri | Bu kısa yerel denemede p50 2,5 ms, p95 10 ms ve p99 yaklaşık 22 ms. Grafikler histogram aralıklarından tahmin üretir. |

Grafana'nın API'si üzerinden çalıştırılan sorgu da %37,5 döndürdü. Bu ölçümler yerel demo trafiğine aittir. Modelin olmadığı durumda HTTP 503 isteğinin sunucu hatası olarak sayılması ayrıca test edildi.

Örnek gruplarındaki dağılım değişimi için [Evidently veri kayması demosuna](veri-kaymasi.md) bak.
