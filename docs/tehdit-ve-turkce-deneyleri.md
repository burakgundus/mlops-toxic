# İngilizce tehdit tespiti ve Türkçe moderasyon pilotu

## İngilizce tehdit tespiti

Jigsaw eğitim verisinden 127.656 yorum eğitim, 31.915 yorum doğrulama için ayrıldı. Eşik seçiminde doğrulama kümesindeki 97 tehdit kullanıldı. Daha önce de değerlendirmede kullanılan resmî test kümesinde etiketi bilinen 63.978 yorum ve 211 tehdit bulunuyor. Referans modeli depo ayarlarıyla yeniden eğittik. 0,5 eşiğindeki precision, recall ve F1 önceki model raporuyla eşleşti.

| Model ve eşik | Yakalanan tehdit | Yanlış uyarı | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Referans, 0,5000 | 62 | 46 | %57,4 | %29,4 | 0,389 |
| Referans, doğrulamada seçilen 0,4652 | 67 | 51 | %56,8 | %31,8 | 0,407 |
| Kelime ve karakter tabanlı aday, doğrulamada seçilen 0,6437 | 77 | 63 | %55,0 | %36,5 | 0,439 |

Referansın kaçırdığı 149 tehdidin 124'ü başka bir etiketle moderatörün önüne geldi. Kalan 25 örnek arasında fiziksel saldırıyı alaycı bir ödül ifadesine dönüştüren bir yorum vardı. Referansın tehdit skoru 0,0070, adayın skoru 0,0062 oldu. İki model de bu örneği kaçırdı.

Aday model, kelime ve karakter dizilerini kullanan TF-IDF ile pozitif sınıfa dört kat ağırlık veren lojistik regresyonu birleştiriyor. Aday ve yeniden ayarlanan referans için doğrulamada en az %64 precision sağlayan eşikler arasında en yüksek recall seçildi. Adayın test precision değeri mevcut referansın altında kaldığı için canlıya geçiş ölçütü karşılanmadı. [Deney çıktısı](evidence/jigsaw-threat-study.json) · [Önceki referans ölçümü](evidence/jigsaw-test.json)

## Türkçe pilot

OffensEval-TR için ayrı bir kelime ve karakter TF-IDF modeli eğitildi. Model tek bir soru yanıtlıyor: Yorum saldırgan ifade içeriyor mu? Tekrarlanan eğitim metinleri çıkarıldıktan sonra 25.396 eğitim ve 6.349 doğrulama örneği kullanıldı. Saldırgan sınıfında F1'i en yüksek yapan 0,5337 eşiği doğrulamada seçildi.

Resmî testte 3.528 yorumun 716'sı saldırgan etiketliydi. Model 436'sını yakaladı, 280'ini kaçırdı ve 255 yanlış uyarı verdi. Precision %63,1, recall %60,9 ve F1 0,620 oldu. Resmî eğitim verisiyle metni örtüşen üç test satırı çıkarılınca bu üç metrik aynı kaldı. Türkçe tehdit tespiti bu deneyde ölçülmedi. [Deney çıktısı](evidence/offenseval-tr-pilot.json) · [OffensEval-TR veri kaynağı](https://coltekin.github.io/offensive-turkish/)

## Tekrar çalıştırma

Yerel Edge testinde ana sayfadaki Türkçe pilot bölümü açıldı ve iki yorum form üzerinden gönderildi. “Yardımın için teşekkürler.” için skor 0,0555 ve karar eşik altı, “Sen tam bir aptalsın.” için skor 0,9038 ve karar inceleme oldu. Her iki `POST /predict/tr` isteği HTTP 200 döndürdü. Tarayıcı testi İngilizce model yüklemesi kapalı bir yerel FastAPI sürecinde çalıştırıldı.

Depo kökünde Poetry ortamını kullanın. Sürümlenmiş Jigsaw eğitim dosyasını ve resmî test dosyalarını `data/01-raw` altına, kaynak sayfasındaki Türkçe ZIP arşivini aynı dizine yerleştirin. Her çalıştırma için yeni bir çıktı dizini seçin.

```powershell
poetry run python -m entrypoint.experiment_threat --train data/01-raw/train.csv --test data/01-raw/test.csv.gz --test-labels data/01-raw/test_labels.csv.gz --out data/04-predictions/threat-run-01
poetry run python -m entrypoint.experiment_turkish --archive data/01-raw/offenseval2020-turkish.zip --out data/04-predictions/turkish-run-01
```

Çıktı dizinleri ölçüm özetini ve doğrulamada seçilen eşikle birlikte model dosyasını içerir. İngilizce deney ayrıca hata incelemesi için yerel bir CSV üretir.

## Dolaylı tehditler için ayrı test

[Test kümesi](../experiments/indirect-test.csv) bu proje için yazılmış 12 dolaylı tehdit ve 12 kontrol cümlesi içerir. Kontrollerde de sağlık, tartışma ve şikâyet sözcükleri geçer. [Ek eğitim kümesindeki](../experiments/indirect-train.csv) 28 cümle ayrıdır. Test cümleleri ilk adayın eğitiminden önce sabitlendi ve Jigsaw ile tam metin çakışması denetlendi. Etiketleri bağımsız bir insan değerlendirici gözden geçirmedi. İkinci deney, ilk adayın sonucunu gördükten sonra aynı testte yapıldı.

| Model | Dolaylı tehdit yakalandı / 12 | Kontrol yanlış işaretlendi / 12 | Jigsaw tehdit yakalandı / 211 | Jigsaw yanlış uyarı |
|---|---:|---:|---:|---:|
| Mevcut ayarlarla eğitilen referans | 0 | 0 | 62 | 46 |
| 28 ağırlıklı örnekle genişletilen aday | 0 | 0 | 70 | 53 |
| Yalnızca 28 cümleyle eğitilen ayrı sınıflandırıcı | 12 | 11 | 209 | 63.075 |

İlk adayda ek cümlelere 20 kat eğitim ağırlığı verildi. Eşik Jigsaw doğrulama kümesinde seçildi. İkinci adayda dört katlı çapraz doğrulama ile pozitif sınıf F1 değeri kullanıldı. Bu seçim eğitimdeki bütün cümleleri işaretleyen bir eşiğe yol açtı. Jigsaw testinde 63.978 yorumun 63.284'ü işaretlendi. İki aday da üretime alınmadı. [Birinci aday ölçümleri](evidence/indirect-augmentation.json) · [İkinci aday ölçümleri](evidence/indirect-review.json)

```powershell
poetry run python -m entrypoint.experiment_indirect --raw data/01-raw --out data/04-predictions/indirect-01
poetry run python -m entrypoint.experiment_indirect_review --raw data/01-raw --out data/04-predictions/indirect-review-01
```
