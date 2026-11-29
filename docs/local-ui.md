# Yerel yorum analizi arayüzü

API konteyneri arayüzü de sunar. Yeni bağımlılık, ayrı frontend sunucusu veya
X anahtarı gerekmez. Değişiklikleri uyguladıktan sonra:

```powershell
docker compose -f docker/docker-compose.yml up -d --build api
Invoke-RestMethod http://localhost:8000/ready
```

Tarayıcıda **http://localhost:8000/** adresini açın. Güncel sayfa görünmüyorsa
Ctrl+F5 ile yenileyin. API belgeleri `/docs` adresinde kullanılmaya devam eder.

## Deneme akışı

1. Sağ üstte “Model hazır” yazdığını kontrol edin.
2. “Örnekleri yükle” ile sekiz yapay İngilizce yorumu ekleyin.
3. “Yorumları analiz et” seçeneğine basın.
4. Durum veya etiket filtresini kullanın; yorumlarda metin arayın.
5. “6 etiketi göster” ile ilgili yorumun altı skorunu açın.
6. “CSV indir” ile tüm analiz sonuçlarını kaydedin. Filtreler sadece ekranı
   etkiler; indirilen dosya tüm analiz sonuçlarını içerir.

Metin girişinde “Her satır ayrı bir yorum” açıkken boş satırlar atlanır. Tek bir
çok satırlı yorumu analiz etmek için bu seçimi kaldırın. Girdi değiştiğinde eski
sonuçlar temizlenir; yeni metin için tekrar analiz gerekir.

## JSON içe aktarma

“JSON dosyası” sekmesinde `comments` listesi içeren bir dosya seçebilirsiniz:

```json
{"comments": [{"text": "Thank you for your help."}, {"text": "You are a terrible idiot."}]}
```

X toplayıcısının ürettiği `replies` listesi de desteklenir. Ek alanlar atılır;
yalnızca yorum metinleri aynı adresteki `/predict/batch` uç noktasına gönderilir.
Dosya tarayıcıda okunur, sunucuda dosya olarak saklanmaz. Sonuçlar bellekte tutulur;
sayfa yenilenince kaybolur. Saklamak için CSV indirin.

En fazla 3 MB dosya, 100 yorum ve yorum başına 20.000 karakter kabul edilir.
Dosya uzantısı tek başına yeterli değildir; JSON yapısı ve metinler doğrulanır.

## Sınırlar

- Bu ekran X API'sine bağlanmaz ve kredi kullanmaz.
- Model İngilizce yorumlarla eğitilmiştir; Türkçe başarısı doğrulanmamıştır.
- 0,5 ve üzeri skorlar işaretlenir. Skorlar doğruluk veya kesinlik garantisi değildir.
- Eşik altında kalan yorumların bağlam açısından incelenmesi gerekebilir.
- Bu yerel demo için giriş sistemi ve kalıcı inceleme geçmişi yoktur.
  İnternete yayınlama ayrı bir aşamadır.
- İlk sürümde otomatik silme, engelleme veya modele yeniden eğitim yapılmaz.
