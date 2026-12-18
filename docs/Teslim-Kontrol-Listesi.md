# mlops-toxic teslim kontrol listesi

**Teslim tarihi 25 Aralık 2026.** Yazılı rubrik paylaşılmadığı için kapsam, ön sunumdaki beş aşama ve hocanın canlı demo talebi üzerinden izlendi.

[Sunum PDF’i](MLOps-Toxic-Teslim-746c6a1.pdf) · [Beş dakikalık demo rehberi](On-Kontrol-Demo-Rehberi.md) · [Canlı panel](https://mlops-toxic-demoatsha256.onrender.com/)

| Ön sunumdaki aşama | Doğrulanan sonuç | Kanıt |
|---|---|---|
| Kurulum | Taze Poetry ortamı ve ayrı Docker volume’larıyla kurulum denendi. Toplu analiz sürümünde yerelde 59 test geçti. | [Kurulum](../README.md) · [Yayın kontrolleri](https://github.com/burakgundus/mlops-toxic/actions/runs/50288284930) |
| Veri | 159.571 İngilizce yorum, altı etiket ve 22 veri kontrolü. Yerel MinIO’dan boş dizine çekilen DVC nesnesinin MD5 değeri eşleşti. | [Veri sürümleme](veri-surumleme.md) · PDF s. 2 |
| Model | MLflow’daki tarihsel doğrulama ROC-AUC’si ve ayrı Jigsaw testinin etiket bazlı sonuçları raporlandı. Sunum, aday kararını ve dolaylı tehdit sınırını içeriyor. Türkçe pilot OffensEval-TR’de ayrıca ölçüldü. | [İngilizce değerlendirme](degerlendirme.md) · [Türkçe ölçümler](evidence/offenseval-tr-pilot.json) · PDF s. 3–5, 8–11 |
| Yayın | Uygulama sürümü `746c6a1` için GitHub Actions test, konteyner, GHCR ve Render adımları geçti. Sekiz İngilizce referans tahmini eşleşti. Üç Türkçe yorumla karar sayaçları, filtreler ve CSV doğrulandı. | [Dağıtım kaydı](https://github.com/burakgundus/mlops-toxic/actions/runs/50288284930) · PDF s. 6–9 |
| İzleme | Render sağlık kontrolü, yerel Prometheus/Grafana ölçümleri ve kontrollü Evidently veri kayması deneyi belgelendi. | [İzleme](izleme.md) · [Veri kayması](veri-kaymasi.md) · PDF s. 12 |

## Teslim günü

- [ ] Sunum yapacağın bilgisayar ve ağda PDF’i aç. Beş dakikalık akışı baştan sona prova et. Canlı paneli, MLflow kaydını ve yedek örnekleri önceden hazırla.
- [ ] Hocanın belirttiği teslim kanalından PDF’i, depo ve canlı panel bağlantılarını ilet. Gönderim kaydını sakla.

Panelin HTML demosu projenin kendi örnek sayfasını kullanır. Resmî X API denemesinde HTTP 402 alındı. Canlı X erişimi hocanın önerisiydi. Ücretli erişim bu teslim için açık bir gereklilik olarak bildirilmedi. [X kapsamı](x-integration.md)
