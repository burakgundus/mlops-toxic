# mlops-toxic dönem projesi demosu

**MLOps & AI Systems · 25 Aralık 2026 · Yaklaşık 5 dakika**

[14 slaytlık İngilizce sunum](MLOps-Toxic-English.pdf) · [Teslim kontrol listesi](Teslim-Kontrol-Listesi.md)

## Sunumdan önce

1. [Canlı paneli](https://mlops-toxic-demoatsha256.onrender.com/) oturum açmadan aç. Render Free uyumuşsa modelin hazırlanmasını bekle. Hocanın deneyeceği adres bu bağlantı.
2. [Canlı /ready](https://mlops-toxic-demoatsha256.onrender.com/ready) isteğinin HTTP 200 ve `model_loaded=true` döndürdüğünü kontrol et. Deney kaydını göstermek için yerel MLflow'da `toxic-clf/1` ve ilişkili çalışmayı aç.
3. [Örnek JSON'u](../examples/ornek-yorumlar.json), [değerlendirme raporunu](degerlendirme.md) ve [746c6a1 canlı dağıtım kaydını](https://github.com/burakgundus/mlops-toxic/actions/runs/50288284930) hazır tut. Prova için Türkçe bölümünden ilk örneği gönder. Bu işlem Türkçe modelin de yanıt verdiğini gösterir.
4. İzlemeyi göstereceksen [yerel Prometheus ve Grafana demosunu](izleme.md) başlat ve örnek trafiği hazırla.

## Gösterim

| Süre | Ekran | Anlatım |
| --- | --- | --- |
| 0:25 | Problem | Panelin moderatörün inceleyeceği yorumlara öncelik verdiğini anlat. |
| 0:45 | DVC ve MLflow | DVC işaretçisini, geri çekilen dosyanın MD5'ini ve Registry'deki `champion` kaydını göster. |
| 0:55 | İngilizce panel | **Örnekleri yükle → Yorumları analiz et**. Sekiz örneğin üçü işaretlenir. `find you` ara, altı skoru aç ve `toxic` ile `threat` arasındaki farkı göster. |
| 1:10 | Türkçe pilot | PDF sayfa 8'den canlı panele geç. Üç örneği birlikte analiz et ve 9. sayfadaki kararları uygula. |
| 1:00 | Dolaylı tehdit | PDF sayfa 11'da sentetik testin iki sütununu birlikte anlat. |
| 0:45 | Yayın ve kapanış | Dört başarılı GitHub Actions işini ve Render sürümünü göster. İstenirse örnek JSON'u içe aktar, CSV indir veya HTML demosunu aç. |

### Canlı Türkçe pilotta ne göstereceğim?

1. [Canlı panelde](https://mlops-toxic-demoatsha256.onrender.com/) **Türkçe · Saldırgan ifade taraması (deneysel)** bölümünü aç.
2. **Üçünü yükle** ve ardından **Türkçe yorumu analiz et** düğmesine bas. Grafikte üç yorumdan birinin işaretlendiğini göster.

| Sınıfta girilecek yorum | Canlı sürümde görülen skor | Model çıktısı |
|---|---:|---|
| Yardımın için teşekkürler. | 0,0555 | Eşik altında |
| Sen tam bir aptalsın. | 0,9038 | İnceleme için işaretlendi |
| Bu karara katılmıyorum, gerekçesini paylaşabilir misin? | 0,0684 | Eşik altında |

**Söyle:** “Türkçe pilot genel saldırganlığı tek skorla ölçüyor. Karar eşiği 0,5337. Bu örnekte hakaret incelemeye girdi, gerekçeli itiraz eşik altında kaldı. Son kararı moderatör verir.” Bu üç yorum canlı formun işleyişini gösterir. Model başarısı sorulursa ayrı OffensEval-TR testindeki 3.528 yorumda saldırgan sınıfı için isabetin %63,1, yakalama oranının %60,9 ve F1'in 0,620 olduğunu belirt. [Ölçüm kaydı](evidence/offenseval-tr-pilot.json)

### Moderatör kararları ve CSV · PDF sayfa 9

1. Başlangıçta üç yorum da **Bekliyor** durumunda. Modelin hakareti işaretlemesine rağmen henüz hiçbir insan kararı verilmediğini göster.
2. Teşekkür için **Onaylandı**, hakaret için **Reddedildi**, itiraz için **İncelemede** seç. Son seçimi, önceki konuşmayı görmek istediğin bir örnek olarak açıkla.
3. **2 / 3 tamamlandı** sayacını göster. Onay ve ret nihai kararlar. **İncelemede** açık kalır. Bir kararı sıfırlamak için **Bekliyor** seçilebilir.
4. **İncelemede** filtresine bas. Yalnızca itiraz görünür. **CSV indir** ile üç yorumun tamamını dışa aktar. Dosyada modelin `flagged` alanı ile `moderator_decision` sütununu yan yana göster. Sonra **Tümü** seçeneğine dön.

**Sınıfta söyleyebileceğin kısa açıklama**

“Model bu itiraza 0,0684 verdi. Yine de önceki mesajı görmek istediğim için yorumu incelemede bıraktım. İnsan denetimli moderasyonda model öncelik öneriyor, kararı moderatör veriyor.”

Kararlar yalnızca mevcut analiz boyunca tarayıcıda tutulur. Yeni metin girmeden, analizi yenilemeden veya sayfadan çıkmadan önce CSV indir. Kararlar X üzerinde işlem yapmaz. İngilizce bölümünde de aynı karar seçenekleri var.

### Dolaylı tehdidi sınıfta nasıl anlatacağım?

“Bir test yorumunda konuşmacı, tartışmadan sonra karşısındakinin buz torbasına ihtiyaç duyacağını ima ediyor. Bir sporcunun antrenmandan sonra buz torbası istemesi ise olağan bir durum. Aynı sözcükler geçse de muhatap ve bağlam anlamı değiştiriyor.”

“Proje için yazdığımız İngilizce testte 12 dolaylı tehdit ve 12 zararsız yorum vardı. Canlı model 0,5 eşiğinde hiçbirine tehdit etiketi vermedi. Ayrı bir aday 12 tehdidin hepsini yakaladı ama 12 zararsız yorumun 11'ini de işaretledi. Bu yüzden o adayı yayına almadık. Düşük skoru gördüğümde yorumun güvenli olduğuna yalnızca bu skordan karar veremem.”

Bu iki cümle sınıf için Türkçe özetlerdir. Ölçüm özgün İngilizce metinlerle yapıldı. Küçük sentetik setin etiketlerini bağımsız bir değerlendirici doğrulamadı. Jigsaw'un ayrı testinde mevcut model 211 tehdidin 62'sini yakaladı. Bunlar iki ayrı test sonucudur. [Mevcut model ve ek eğitim deneyi](evidence/indirect-augmentation.json) · [Dolaylı tehdit adayı](evidence/indirect-review.json)

İzleme için ayrıca 45 saniye ayır. Yerel Grafana ekranında demo trafiğinden oluşan gecikme, boş girdi ve işaretlenen yorum oranlarını göster. Komutlar ve ölçüm kaydı [izleme rehberinde](izleme.md).

Evidently gösteriminde önce kontrol HTML raporunu, sonra kısa yorum raporunu aç. 0,3 eşiğine karşı uzunluk bandı uzaklığı kontrolde 0,013, kısa yorumlarda 0,751. Uyarının bu kontrollü örnekle tetiklendiğini anlat. [Veri kayması sonuçları](veri-kaymasi.md)

MLflow'daki aday çalışmasında `keep_baseline` kararını göster. Ayrı testte adayın `threat` recall’ı %29,4’ten %42,7’ye çıktı. Precision %57,4’ten %46,4’e düştüğü için mevcut sürüm yayında kaldı. [Aday kıyaslaması](aday-model.md)

**Örnek yorum** “I will find you and hurt you.” için model skoru `toxic=0.8332`, `threat=0.3137`. Yorum `toxic` ile işaretlendi. `threat` skoru 0,5 altında kaldı. Bu örnek bağlamı okuyabilen bir moderatöre neden ihtiyaç olduğunu gösteriyor.

## Arşiv deneyi ve kapanış

13. slaytta her grupta 30 yanıt olduğunu belirt. Önceki uygulama sürümünde düşük, orta ve yüksek gruplarda 1, 4 ve 7 yanıt işaretlendi. Toplam 12/90, dengeli örneklemdeki işaretleme oranıdır. İnsanların algıladığı saldırganlık puanı ile model etiketlerinin tanımı farklıdır. [Arşiv ölçümü](evidence/archived-replies.json)

14. slaytta HTML kaynağının kendi demo sayfamız olduğunu belirt.

## Kredi gerektirmeyen X ve HTML gösterimi

1. Herkese açık bir X gönderisinden sınıfta gösterilebilecek birkaç İngilizce yanıtın metnini elle seç. Panelde **Metin girişi** sekmesine, her satıra bir yanıt gelecek şekilde yapıştır. Analiz sonuçlarını gösterirken kaynağı **X'ten elle aktarılan yanıtlar** olarak belirt.
2. **HTML demosu** sekmesini aç. **Demo yorum sayfasını aç** bağlantısı örnek gönderiyi ve dört yorumu gösterir. Panele dönüp **Yorumları analiz et** düğmesine bas. Panel bu yorumları HTML'den çıkarır. Canlı `59c1036` sürümünde dört yorum analiz edildi, ikisi işaretlendi ve CSV dört sonuç içerdi.

Resmî X API toplayıcısının önceki canlı denemesi HTTP 402 döndürdü. Otomatik HTML toplama, projenin kendi demo sayfasında gösteriliyor. [Canlı panel](https://mlops-toxic-demoatsha256.onrender.com/) · [X toplayıcısı](x-integration.md)

## Panel açılmazsa

Önce canlı [hazırlık adresini](https://mlops-toxic-demoatsha256.onrender.com/ready) kontrol et. Sonra gerekirse depo kökünde [README’deki temiz kurulum adımlarıyla](../README.md) başlattığın yerel servisi ve aynı PowerShell oturumunda tanımladığın `$compose` değişkenini kullan.

```powershell
Invoke-RestMethod http://127.0.0.1:18000/ready
docker compose @compose logs --tail 60 api mlflow
$body = Get-Content examples/ornek-yorumlar.json -Raw
Invoke-RestMethod http://127.0.0.1:18000/predict/batch -Method Post `
  -ContentType 'application/json' -Body $body | ConvertTo-Json -Depth 6
```

Model servisi hazır değilse PDF'in 8. sayfasındaki üç skoru önceki canlı provanın sonuçları olarak göster. Ardından 9. sayfada moderatör kararlarını, 11. sayfadaki çevrimdışı İngilizce deneyini anlat.
