# Soru 2: komutla surulen tur (kesif kapali) - gercek plan karsilastirmasi

| Metrik | soru2_elle_harita.yaml |
|---|---|
| Cozunurluk [m] | 0.0500 |
| Dogruluk (bilinen hucrelerde; bina disi bilinen = hata) | 0.9951 |
| Dengeli dogruluk ((dolu R + bos R) / 2) | 0.9414 |
| Dolu precision | 0.9984 |
| Dolu recall (gorulebilir yuzeyler) | 0.8829 |
| Dolu IoU | 0.8816 |
| Dolu precision (1 hucre tolerans) | 1.0000 |
| Dolu recall (1 hucre tolerans) | 0.9546 |
| Bos precision | 0.9949 |
| Bos recall | 0.9999 |
| Bos IoU | 0.9948 |
| Kapsama (bos alan + gorulebilir yuzey) | 0.9985 |
| Haritada bos alan [m2] | 124.4575 |
| Gercek bos alan [m2] | 123.8400 |
| Bilinen hucre | 52275 |
| Haritada dolu hucre | 2492 |
| Yanlis dolu hucre | 4 |
| Engel uzerinde bos isaretli hucre | 252 |
| Bina disinda bilinen hucre | 0 |
| Kacirilan gorulebilir dolu: haritada bos | 252 |
| Kacirilan gorulebilir dolu: haritada bilinmeyen | 78 |
| Gorulebilir dolu hucre, kaplama < 0.5 | 104 |
|   dolu recall (kaplama < 0.5) | 0.5865 |
| Gorulebilir dolu hucre, kaplama = 0.5 | 2562 |
|   dolu recall (kaplama = 0.5) | 0.9032 |
| Gorulebilir dolu hucre, kaplama > 0.5 | 152 |
|   dolu recall (kaplama > 0.5) | 0.7434 |

Tanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik 20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).

## Haritada bilinmeyen kalan gercek bos hucreler (engel cevresine gore sayim)

Toplam: 1 hucre (0.00 m2). Her engelin sinir kutusu 1 m genisletilerek sayildi (komsu engellerin bolgeleri ortusebilir).

| Engel (merkez, m) | Bilinmeyen gercek bos hucre |
|---|---|
| kutu (1.50, 1.50) | 0 |
| kutu (8.00, 1.20) | 0 |
| kutu (12.50, 2.80) | 0 |
| kutu (2.50, 8.60) | 0 |
| kutu (8.50, 7.20) | 0 |
| kutu (12.00, 8.60) | 1 |
| silindir (4.50, 2.50) | 0 |
| silindir (10.00, 1.80) | 0 |
| silindir (7.50, 5.00) | 0 |
| silindir (7.00, 8.50) | 0 |
| silindir (10.60, 9.00) | 1 |
