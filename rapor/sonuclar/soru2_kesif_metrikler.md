# Soru 2: otomatik kesif (k7) haritasi - gercek plan karsilastirmasi

| Metrik | soru2_harita.yaml |
|---|---|
| Cozunurluk [m] | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9966 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9474 |
| Dolu precision | 0.9988 |
| Dolu recall (gorulebilir yuzeyler) | 0.8950 |
| Dolu IoU | 0.8940 |
| Dolu precision (1 hucre tolerans) | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9482 |
| Bos precision | 0.9964 |
| Bos recall | 0.9999 |
| Bos IoU | 0.9963 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9977 |
| Haritada bos alan [m2] | 124.2675 |
| Gercek bos alan [m2] | 123.8400 |
| Bilinen hucre | 52232 |
| Haritada dolu hucre | 2525 |
| Yanlis dolu hucre | 3 |
| Engel uzerinde bos isaretli hucre | 177 |
| Bina disinda bilinen hucre | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 177 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 119 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5865 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.9173 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7303 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).

## Haritada bilinmeyen kalan gercek bos hucreler (engel cevresine gore sayim)

Toplam: 3 hucre (0.01 m2). Her engelin sinir kutusu 1 m genisletilerek sayildi (komsu engellerin bolgeleri ortusebilir).

| Engel (merkez, m) | Bilinmeyen gercek bos hucre |
|---|---|
| kutu (1.50, 1.50) | 0 |
| kutu (8.00, 1.20) | 0 |
| kutu (12.50, 2.80) | 0 |
| kutu (2.50, 8.60) | 0 |
| kutu (8.50, 7.20) | 0 |
| kutu (12.00, 8.60) | 1 |
| silindir (4.50, 2.50) | 2 |
| silindir (10.00, 1.80) | 0 |
| silindir (7.50, 5.00) | 0 |
| silindir (7.00, 8.50) | 0 |
| silindir (10.60, 9.00) | 1 |
