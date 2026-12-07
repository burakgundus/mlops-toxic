# Render sürekli dağıtımı

GitHub Actions, `test → container → publish → deploy` sırasını kullanır. PR'larda test ve sentetik model kullanan konteyner kontrolü çalışır. Yayımlama ve canlı dağıtım, asıl depoda yalnız `main` dalına gönderilen commit'ler için ve `RENDER_CD_ENABLED=true` ayarlandığında çalışır.

## İlk etkinleştirme

1. GitHub'daki özel `mlops-toxic-demo` paketinin **Package settings → Manage Actions access** bölümünde `burakgundus/mlops-toxic` deposuna yazma yetkisi ver. Workflow paketi kendi `GITHUB_TOKEN` anahtarıyla okur ve yayımlar. [GitHub paket erişimi](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility)
2. Render servisinin **Settings → Deploy → Deploy Hook** adresini GitHub deposunun **Settings → Secrets and variables → Actions** bölümünde `RENDER_DEPLOY_HOOK` adlı depo sırrı olarak kaydet. Render'ın özel paketi çekmek için kullandığı salt okunur kimlik bilgisi geçerli olmalı. [Render deploy hook](https://render.com/docs/deploy-hooks)
3. Aynı GitHub bölümünün **Variables** sekmesinde `RENDER_CD_ENABLED` değerini `true` yap. Ardından değişikliği içeren PR'ı birleştir ve o `main` commit'inin Actions çalışmasını aç.

## İmaj ve canlı doğrulama

Yayımlama işi, canlı demoda daha önce doğrulanmış imajı sabit digest ile çeker. İçinden yalnız MLflow pyfunc model dosyalarını alır ve yeni kaynak commit'iyle Linux/amd64 imajını derler. Eğitim verisi bu build'e girmez. Kullanılan model ve kaynak commit'i imaj etiketlerinde kayıtlıdır.

İmaj GHCR'a gönderilmeden önce konteyner, `/ready` yanıtında beklenen `X-Source-Revision` başlığını ve sekiz örnek yorumun kayıtlı skorlarını doğrulamalıdır. Workflow imajı commit SHA'siyle etiketler ve Render'a push çıktısındaki tam digest'i verir. Render aynı sağlayıcı paketi içindeki digest'i kullanır. [Render imaj dağıtımı](https://render.com/docs/deploying-an-image#triggering-a-deploy)

Canlı adreste eski sürüm HTTP 200 verse bile dağıtım tamamlandı kabul edilmez. Kontrol yeni `X-Source-Revision` değerini bekler, ardından paneli ve sekiz yorumluk tahmini tekrar doğrular. Aynı dalın iş akışları sıralı çalışır. Daha yeni bir `main` commit'i varsa eski çalışma Render'a gönderim yapmaz.

Render, digest verilen deploy hook çağrısından sonra servis ayarlarındaki varsayılan imaj referansını korur. Elle yeni dağıtım yaparken kullanacağın digest'i açıkça seç.

## MLflow'da canlı modelin karşılığı

Yerel Registry'de `models:/toxic-clf@champion`, `toxic-clf/1` sürümüne ve `716df1feb17d46a196cc441b03c381d3` çalışmasına çözülür. Registry’den indirilen model ve vektörleştirici SHA-256 değerleri, CI/CD’nin sabitlediği kaynak imajla eşleşti. Canlı Render sürümü `65d4efa` olarak doğrulandı. [Registry ve imaj eşlemesi](evidence/model-registry-alias.json) · [CI/CD kaydı](https://github.com/burakgundus/mlops-toxic/actions/runs/46271643790/attempts/3)

Yerel API'yi bu takma adla başlatmak için model URI'sini `models:/toxic-clf@champion` olarak kullan. Render, CI/CD sırasında digest ile sabitlenen imajın içine alınmış modeli yükler. Bir Registry takma adı değişikliği tek başına yeni Render dağıtımı başlatmaz. [MLflow Registry takma adları](https://mlflow.org/docs/latest/ml/model-registry/workflow/)

## Geri dönüş

7 Aralık 2026 tarihli `59c1036` dağıtımında test, konteyner, GHCR ve Render adımları geçti. Canlıda sekiz referans tahmin eşleşti. Tarayıcı kontrolünde HTML demosu dört yorum çekti ve filtre açıkken CSV dört satır içerdi. [Doğrulanan dağıtım](https://github.com/burakgundus/mlops-toxic/actions/runs/47836345062)

Bir dağıtım sorununda Render'dan son çalışan yayının digest'ini seç. İlk doğrulanmış imaj `ghcr.io/burakgundus/mlops-toxic-demo@sha256:6ed2ddb12f7d0cc91dad7985aabd5904da8f508cadaaddf49374c5c9a96a8a25`. Bu eski imaj `X-Source-Revision` başlığından önce üretildi. Geri dönüşten sonra `/ready` ve örnek tahmini elle doğrula.
