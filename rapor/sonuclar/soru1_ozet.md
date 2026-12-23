# Soru 1 degerlendirme ozeti

Kosu sayisi: 5; toplam nesne: 40; dogru siniflandirilan: 40 (**100.0 %**).
Kod ozeti (rk6_thermal/*.py sha256, ilk 12): 97877287541c; kosu tarihleri 2026-12-14T07:57:59 .. 2026-12-14T08:17:17.
Ortalama gorev suresi: simulasyon 211.9 s, duvar saati 255.8 s (nesne basina simulasyon 26.5 s).

| Kosu | Yerlesim | Nesne | Dogru | Oran | Kup dogru | Gecersiz tespit | Sure sim [s] | Sure duvar [s] | Alma hatasi | Birakma hatasi | Gecersiz olcum | Hareket hatasi | Hiz siniri asimi (log) | Traceback (log) | rk6 node hatali cikis (log) | Tamamlandi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | yerlesim_1 | 8 | 8 | 100.0 % | 8/8 | - | 214.56 | 255.63 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 2 | yerlesim_2 | 8 | 8 | 100.0 % | 8/8 | - | 213.24 | 257.19 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 3 | yerlesim_3 | 8 | 8 | 100.0 % | 8/8 | - | 213.25 | 259.87 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 4 | yerlesim_4 | 8 | 8 | 100.0 % | 8/8 | - | 212.34 | 256.59 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 5 | yerlesim_5 | 8 | 8 | 100.0 % | 8/8 | - | 205.93 | 249.65 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| **Toplam** | | 40 | 40 | 100.0 % | 40/40 | | ort. 211.9 | ort. 255.8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | |

Log notu: kapanista Python'un yuttugu (cikis kodunu etkilemeyen) istisna 0, gz sim / ros_gz_bridge'in kapanista hatali cikisi 15 (launch kapatirken; sonuclar daha once yazilir).

## Yerlesimlerdeki sicakliklar ve en yakin esige uzaklik

Esikler [0.0, 15.0, 30.0, 50.0] C. Uzaklik = |T_nesne - en yakin esik|; kucuk uzaklik zor siniflama demektir.

| Kosu | Yerlesim | Sicakliklar [C] | En yakin esige min uzaklik [C] (nesne) |
|---|---|---|---|
| 1 | yerlesim_1 | -18, -6, 8, 20, 26, 40, 60, 85 | 4.0 (oda) |
| 2 | yerlesim_2 | -22, -2, 13, 17, 28, 33, 52, 70 | 2.0 (dondurma) |
| 3 | yerlesim_3 | -12, -3, 11, 18, 27, 36, 55, 95 | 3.0 (dondurma) |
| 4 | yerlesim_4 | -20, -8, 5, 22, 24, 44, 65, 80 | 5.0 (icecek) |
| 5 | yerlesim_5 | -15, -4, 10, 19, 28, 38, 58, 90 | 2.0 (oda) |

## Karisiklik matrisi (satir: gercek sinif, sutun: karar)

| Gercek \ Karar | cok_soguk | soguk | ilik | sicak | cok_sicak |
|---|---|---|---|---|---|
| cok_soguk | 10 | 0 | 0 | 0 | 0 |
| soguk | 0 | 5 | 0 | 0 | 0 |
| ilik | 0 | 0 | 10 | 0 | 0 |
| sicak | 0 | 0 | 0 | 5 | 0 |
| cok_sicak | 0 | 0 | 0 | 0 | 10 |

## Sinif bazinda temas okumasi (tum kosular)

| Nesne sicakligi [C] | Sinif | n | Ham okuma ort. [C] | Tahmin ort. [C] | Tahmin hatasi min..max [C] | Ortalama oturma [s] | Uzatilmis olcum (2 s) |
|---|---|---|---|---|---|---|---|
| -22 | cok_soguk | 1 | -20.37 | -21.94 | +0.06..+0.06 | 1.30 | 0 |
| -20 | cok_soguk | 1 | -18.43 | -19.93 | +0.07..+0.07 | 1.16 | 0 |
| -18 | cok_soguk | 1 | -16.52 | -17.95 | +0.05..+0.05 | 1.26 | 0 |
| -15 | cok_soguk | 1 | -13.65 | -14.96 | +0.04..+0.04 | 1.22 | 0 |
| -12 | cok_soguk | 1 | -10.78 | -11.98 | +0.02..+0.02 | 1.41 | 0 |
| -8 | cok_soguk | 1 | -6.90 | -7.94 | +0.06..+0.06 | 1.31 | 0 |
| -6 | cok_soguk | 1 | -4.98 | -5.96 | +0.04..+0.04 | 1.16 | 0 |
| -4 | cok_soguk | 1 | -3.04 | -3.93 | +0.07..+0.07 | 1.18 | 0 |
| -3 | cok_soguk | 1 | -2.09 | -2.95 | +0.05..+0.05 | 1.25 | 0 |
| -2 | cok_soguk | 1 | -1.13 | -1.96 | +0.04..+0.04 | 1.17 | 0 |
| 5 | soguk | 1 | 5.62 | 5.06 | +0.06..+0.06 | 1.15 | 0 |
| 8 | soguk | 1 | 8.50 | 8.06 | +0.06..+0.06 | 1.10 | 0 |
| 10 | soguk | 1 | 10.42 | 10.04 | +0.04..+0.04 | 1.20 | 0 |
| 11 | soguk | 1 | 11.40 | 11.06 | +0.06..+0.06 | 1.06 | 0 |
| 13 | soguk | 1 | 13.30 | 13.04 | +0.04..+0.04 | 1.10 | 0 |
| 17 | ilik | 1 | 17.16 | 17.05 | +0.05..+0.05 | 1.00 | 0 |
| 18 | ilik | 1 | 18.10 | 18.03 | +0.03..+0.03 | 1.00 | 0 |
| 19 | ilik | 1 | 19.07 | 19.03 | +0.03..+0.03 | 1.00 | 0 |
| 20 | ilik | 1 | 20.01 | 20.01 | +0.01..+0.01 | 1.00 | 0 |
| 22 | ilik | 1 | 21.94 | 22.02 | +0.02..+0.02 | 1.00 | 0 |
| 24 | ilik | 1 | 23.86 | 24.01 | +0.01..+0.01 | 1.02 | 0 |
| 26 | ilik | 1 | 25.77 | 25.99 | -0.01..-0.01 | 1.00 | 0 |
| 27 | ilik | 1 | 26.77 | 27.03 | +0.03..+0.03 | 1.20 | 0 |
| 28 | ilik | 2 | 27.69 | 27.99 | -0.04..+0.01 | 1.08 | 0 |
| 33 | sicak | 1 | 32.54 | 33.03 | +0.03..+0.03 | 1.26 | 0 |
| 36 | sicak | 1 | 35.41 | 36.00 | +0.00..+0.00 | 1.11 | 0 |
| 38 | sicak | 1 | 37.33 | 38.00 | +0.00..+0.00 | 1.10 | 0 |
| 40 | sicak | 1 | 39.25 | 40.00 | +0.00..+0.00 | 1.22 | 0 |
| 44 | sicak | 1 | 43.07 | 43.97 | -0.03..-0.03 | 1.16 | 0 |
| 52 | cok_sicak | 1 | 50.82 | 52.03 | +0.03..+0.03 | 1.35 | 0 |
| 55 | cok_sicak | 1 | 53.74 | 55.06 | +0.06..+0.06 | 1.61 | 0 |
| 58 | cok_sicak | 1 | 56.60 | 58.02 | +0.02..+0.02 | 1.40 | 0 |
| 60 | cok_sicak | 1 | 58.51 | 60.01 | +0.01..+0.01 | 1.35 | 0 |
| 65 | cok_sicak | 1 | 63.33 | 65.01 | +0.01..+0.01 | 1.25 | 0 |
| 70 | cok_sicak | 1 | 68.12 | 69.99 | -0.01..-0.01 | 1.27 | 0 |
| 80 | cok_sicak | 1 | 77.79 | 80.05 | +0.05..+0.05 | 1.41 | 0 |
| 85 | cok_sicak | 1 | 82.44 | 84.87 | -0.13..-0.13 | 1.16 | 0 |
| 90 | cok_sicak | 1 | 87.41 | 90.04 | +0.04..+0.04 | 1.70 | 0 |
| 95 | cok_sicak | 1 | 92.23 | 95.04 | +0.04..+0.04 | 1.40 | 0 |

Tum nesnelerde tahmin hatasi (tahmin - gercek): ortalama +0.025 C, mutlak en fazla 0.133 C (n = 40).

## Tasima ve reddetme (Gazebo'daki son konumlar)

- Tasinan 20 kup: hedef yuvaya uzaklik ortalama 0.8 mm, en fazla 1.1 mm (basari esigi 20 mm).
- Reddedilen (uyari) 20 kup: yerinden kayma ortalama 0.0 mm, en fazla 0.0 mm.

| Karar | n | Nesne basina ortalama sure (sim) [s] | Tepki durumunda ortalama sure (sim) [s] |
|---|---|---|---|
| cok_soguk | 10 | 27.3 | 13.7 (min 12.2, max 14.8) |
| soguk | 5 | 26.6 | 13.6 (min 13.4, max 14.2) |
| ilik | 10 | 27.0 | 14.2 (min 14.0, max 14.9) |
| sicak | 5 | 23.4 | 10.4 (min 9.9, max 11.2) |
| cok_sicak | 10 | 23.2 | 9.8 (min 8.3, max 11.3) |

## Yanlis / basarisiz nesneler

- yok
