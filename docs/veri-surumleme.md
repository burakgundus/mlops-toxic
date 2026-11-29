# DVC ve yerel MinIO

Bu akış iki bağımsız çalışma dizininin aynı S3 uyumlu nesne deposunu kullanmasını gösterir. MinIO, Docker Desktop çalışırken yalnızca bu makinedeki `127.0.0.1:19000` adresinden erişilir. Ekip dışından erişim için ayrıca bir sunucu ve erişim yapılandırması gerekir.

## Yerel nesne deposunu aç

Aşağıdaki komutları yeni bir PowerShell oturumunda, depo kökünde çalıştır. Başlatma ve DVC komutları aynı oturumdaki demo kimlik bilgilerini kullanır.

```powershell
poetry install --with storage
$env:AWS_ACCESS_KEY_ID = 'mlops-demo'
$env:AWS_SECRET_ACCESS_KEY = [Guid]::NewGuid().ToString('N')
$env:AWS_DEFAULT_REGION = 'us-east-1'
$env:AWS_EC2_METADATA_DISABLED = 'true'
$storage = @('-p','mlops-toxic-dvc','-f','docker/compose.storage.yml')
docker compose @storage up -d --build
curl.exe -fsS --retry 10 --retry-all-errors --retry-delay 1 http://127.0.0.1:19000/minio/health/ready
```

İmaj, arşivdeki MinIO Community Linux/amd64 ikilisini resmî GitHub sürümünden indirir ve SHA-256 değerini kontrol eder. Bu arşiv sürümü yerel ders demosu için kullanılır. Nesneler Compose'un `mlops-toxic-dvc_dvc_objects` volume'unda kalır. [MinIO sürüm kaydı](https://github.com/minio/minio/releases/tag/RELEASE.2025-09-07T16-13-09Z)

```powershell
@'
from botocore.session import get_session
s3 = get_session().create_client("s3", endpoint_url="http://127.0.0.1:19000")
name = "mlops-toxic-dvc"
if name not in {bucket["Name"] for bucket in s3.list_buckets()["Buckets"]}:
    s3.create_bucket(Bucket=name)
s3.head_bucket(Bucket=name)
'@ | poetry run python -
```

## Gönder ve başka bir çalışma dizininde çek

[README'deki veri hazırlama adımını](../README.md) kullanarak işaretçiye karşılık gelen `train.csv` dosyasını edin. `dvc commit` mevcut izlenen dosyayı DVC önbelleğine alır. `-r minio` bu işlem için S3 uyumlu depoyu seçer.

```powershell
poetry run dvc commit data/01-raw/train.csv.dvc
poetry run dvc push -r minio data/01-raw/train.csv.dvc
```

Aynı PowerShell oturumunda, verisi ve DVC önbelleği boş ikinci bir Git çalışma kopyasından çek. Kopyada MinIO tanımı ve `train.csv.dvc` işaretçisi bulunmalı.

```powershell
poetry install --with storage
poetry run dvc pull -r minio data/01-raw/train.csv.dvc
Get-Item data/01-raw/train.csv | Select-Object Length
Get-FileHash data/01-raw/train.csv -Algorithm MD5
```

Ders demosu bittiğinde depo kökünde `docker compose @storage stop` kullan. [DVC S3 uyumlu depo belgeleri](https://doc.dvc.org/user-guide/data-management/remote-storage/amazon-s3)

## Doğrulama

29 Kasım 2026’da MinIO sağlık uç noktası HTTP 200 döndürdü. Gönderen dizinde DVC `1 file pushed` raporladı. Yalnız DVC yapılandırması ve veri işaretçisi kopyalanan bağımsız okuyucu dizinde `1 file fetched and 1 file added` çıktısı alındı. Geri yüklenen `train.csv` dosyası **68.802.655 bayt** ve MD5 değeri **`791e42335500c447273a7dc85f58239e`**. Değer DVC işaretçisiyle eşleşti.
