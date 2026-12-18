# Türkçe saldırgan ifade taraması

Ana sayfada **Türkçe · Saldırgan ifade taraması (deneysel)** bölümünü açın. Her satıra bir yorum girip **Türkçe yorumu analiz et** düğmesine basın. Pilot, genel saldırganlık skorunu ve inceleme kararını verir. Türkçe için tehdit, hakaret veya diğer alt türleri ayrı ayrı ölçmez.

`POST /predict/tr` tek bir `{"text":"Yardımın için teşekkürler."}` gövdesi kabul eder. Boş metin reddedilir, üst sınır 20.000 karakterdir. Uygulama, sürüme dahil edilen modelin SHA-256 özetini ilk yüklemede doğrular.

**Üçünü yükle** ile teşekkür, hakaret ve itiraz örneklerini birlikte deneyin. `POST /predict/tr/batch` isteği, `comments` dizisinde 1 ile 100 arasında metin nesnesi kabul eder. Sonuçlar giriş sırasını izler.

İki dilde de grafikler tüm analiz grubunu gösterir. Moderatör kararı tarayıcıda tutulur ve CSV dosyasına eklenir. Yeni metin girmeden veya analizi yenilemeden önce sonuçları indirin. Karar seçimi X üzerinde işlem yapmaz.

OffensEval-TR resmî testinde 3.528 örneğin 716'sı saldırgan etiketlidir. Model bunların 436'sını yakaladı ve 255 yanlış uyarı verdi. Eşik doğrulama kümesinde 0,53365 seçildi. Pozitif sınıf F1 değeri 0,620 oldu. [Ölçümler](evidence/offenseval-tr-pilot.json) · [Veri kaynağı](https://coltekin.github.io/offensive-turkish/)

Deneyi aynı veri arşiviyle tekrar çalıştırmak için depo kökünden aşağıdaki komutu kullanın. Çıktı için yeni bir dizin seçin.

```powershell
poetry run python -m entrypoint.experiment_turkish --archive data/01-raw/offenseval2020-turkish.zip --out data/04-predictions/turkish-run-01
```
