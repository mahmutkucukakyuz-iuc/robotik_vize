# Soru 1 esik yakini denemeleri (degerlendirmeye katilmaz)

Kosu sayisi: 2; toplam nesne: 14; dogru siniflandirilan: 14 (**100.0 %**).
Kod ozeti (rk6_thermal/*.py sha256, ilk 12): 6bd0b3742960; kosu tarihleri 2026-12-13T17:57:58 .. 2026-12-13T18:01:30.
Ortalama gorev suresi: simulasyon 181.3 s, duvar saati 223.3 s (nesne basina simulasyon 25.9 s).

| Kosu | Yerlesim | Nesne | Dogru | Oran | Kup dogru | Gecersiz tespit | Sure sim [s] | Sure duvar [s] | Alma hatasi | Birakma hatasi | Gecersiz olcum | Hareket hatasi | Hiz siniri asimi (log) | Traceback (log) | rk6 node hatali cikis (log) | Tamamlandi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| esik_testi | esik_testi | 8 | 8 | 100.0 % | 8/8 | - | 209.59 | 261.34 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| esik_denetim | esik_denetim | 6 | 6 | 100.0 % | 6/6 | - | 153.02 | 185.27 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| **Toplam** | | 14 | 14 | 100.0 % | 14/14 | | ort. 181.3 | ort. 223.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | |

Log notu: kapanista Python'un yuttugu (cikis kodunu etkilemeyen) istisna 0, gz sim / ros_gz_bridge'in kapanista hatali cikisi 6 (launch kapatirken; sonuclar daha once yazilir).

## Yerlesimlerdeki sicakliklar ve en yakin esige uzaklik

Esikler [0.0, 15.0, 30.0, 50.0] C. Uzaklik = |T_nesne - en yakin esik|; kucuk uzaklik zor siniflama demektir.

| Kosu | Yerlesim | Sicakliklar [C] | En yakin esige min uzaklik [C] (nesne) |
|---|---|---|---|
| esik_testi | esik_testi | -0.5, 0.5, 14.5, 15.5, 29.5, 30.5, 49.5, 50.5 | 0.5 (e0_alt) |
| esik_denetim | esik_denetim | -1, -0.5, 14.5, 30.5, 51, 51.5 | 0.5 (b_m05) |

## Karisiklik matrisi (satir: gercek sinif, sutun: karar)

| Gercek \ Karar | cok_soguk | soguk | ilik | sicak | cok_sicak |
|---|---|---|---|---|---|
| cok_soguk | 3 | 0 | 0 | 0 | 0 |
| soguk | 0 | 3 | 0 | 0 | 0 |
| ilik | 0 | 0 | 2 | 0 | 0 |
| sicak | 0 | 0 | 0 | 3 | 0 |
| cok_sicak | 0 | 0 | 0 | 0 | 3 |

## Sinif bazinda temas okumasi (tum kosular)

| Nesne sicakligi [C] | Sinif | n | Ham okuma ort. [C] | Tahmin ort. [C] | Tahmin hatasi min..max [C] | Ortalama oturma [s] | Uzatilmis olcum (2 s) |
|---|---|---|---|---|---|---|---|
| -1 | cok_soguk | 1 | -0.17 | -0.96 | +0.04..+0.04 | 1.26 | 0 |
| -0.5 | cok_soguk | 2 | 0.27 | -0.50 | -0.01..-0.00 | 1.21 | 0 |
| 0.5 | soguk | 1 | 1.29 | 0.56 | +0.06..+0.06 | 1.21 | 0 |
| 14.5 | soguk | 2 | 14.72 | 14.51 | -0.00..+0.03 | 1.16 | 1 |
| 15.5 | ilik | 1 | 15.70 | 15.53 | +0.03..+0.03 | 1.00 | 0 |
| 29.5 | ilik | 1 | 29.13 | 29.48 | -0.02..-0.02 | 1.02 | 0 |
| 30.5 | sicak | 2 | 30.11 | 30.50 | +0.00..+0.00 | 1.08 | 0 |
| 49.5 | sicak | 1 | 48.42 | 49.52 | +0.02..+0.02 | 1.50 | 1 |
| 50.5 | cok_sicak | 1 | 49.38 | 50.52 | +0.02..+0.02 | 1.20 | 0 |
| 51 | cok_sicak | 1 | 49.81 | 50.97 | -0.03..-0.03 | 1.21 | 0 |
| 51.5 | cok_sicak | 1 | 50.34 | 51.52 | +0.02..+0.02 | 1.21 | 0 |

Tum nesnelerde tahmin hatasi (tahmin - gercek): ortalama +0.012 C, mutlak en fazla 0.056 C (n = 14).

## Tasima ve reddetme (Gazebo'daki son konumlar)

- Tasinan 8 kup: hedef yuvaya uzaklik ortalama 0.9 mm, en fazla 1.1 mm (basari esigi 20 mm).
- Reddedilen (uyari) 6 kup: yerinden kayma ortalama 0.0 mm, en fazla 0.0 mm.

| Karar | n | Nesne basina ortalama sure (sim) [s] | Tepki durumunda ortalama sure (sim) [s] |
|---|---|---|---|
| cok_soguk | 3 | 26.2 | 12.1 (min 12.1, max 12.1) |
| soguk | 3 | 27.1 | 13.4 (min 13.4, max 13.4) |
| ilik | 2 | 26.4 | 14.1 (min 14.0, max 14.2) |
| sicak | 3 | 23.6 | 10.0 (min 9.9, max 10.1) |
| cok_sicak | 3 | 21.8 | 9.0 (min 8.7, max 9.3) |

## Yanlis / basarisiz nesneler

- yok
