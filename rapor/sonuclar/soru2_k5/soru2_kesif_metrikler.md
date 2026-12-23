# Soru 2: otomatik kesif (k5) haritasi - gercek plan karsilastirmasi

| Metrik | soru2_harita.yaml |
|---|---|
| Cozunurluk [m] | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9954 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9264 |
| Dolu precision | 0.9996 |
| Dolu recall (gorulebilir yuzeyler) | 0.8552 |
| Dolu IoU | 0.8549 |
| Dolu precision (1 hucre tolerans) | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9170 |
| Bos precision | 0.9952 |
| Bos recall | 0.9976 |
| Bos IoU | 0.9928 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9945 |
| Haritada bos alan [m2] | 124.1400 |
| Gercek bos alan [m2] | 123.8400 |
| Bilinen hucre | 52067 |
| Haritada dolu hucre | 2411 |
| Yanlis dolu hucre | 1 |
| Engel uzerinde bos isaretli hucre | 238 |
| Bina disinda bilinen hucre | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 237 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 171 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5769 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.8743 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7237 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).
