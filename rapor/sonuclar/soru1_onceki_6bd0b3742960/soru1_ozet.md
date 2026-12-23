# Soru 1 degerlendirme ozeti

Kosu sayisi: 5; toplam nesne: 40; dogru siniflandirilan: 40 (**100.0 %**).
Kod ozeti (rk6_thermal/*.py sha256, ilk 12): 6bd0b3742960; kosu tarihleri 2026-12-13T17:34:29 .. 2026-12-13T17:53:09.
Ortalama gorev suresi: simulasyon 203.7 s, duvar saati 251.3 s (nesne basina simulasyon 25.5 s).

| Kosu | Yerlesim | Nesne | Dogru | Oran | Kup dogru | Gecersiz tespit | Sure sim [s] | Sure duvar [s] | Alma hatasi | Birakma hatasi | Gecersiz olcum | Hareket hatasi | Hiz siniri asimi (log) | Traceback (log) | rk6 node hatali cikis (log) | Tamamlandi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | yerlesim_1 | 8 | 8 | 100.0 % | 8/8 | - | 205.51 | 248.35 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 2 | yerlesim_2 | 8 | 8 | 100.0 % | 8/8 | - | 203.23 | 252.18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 3 | yerlesim_3 | 8 | 8 | 100.0 % | 8/8 | - | 203.47 | 255.47 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 4 | yerlesim_4 | 8 | 8 | 100.0 % | 8/8 | - | 204.41 | 249.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| 5 | yerlesim_5 | 8 | 8 | 100.0 % | 8/8 | - | 201.63 | 251.01 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | evet |
| **Toplam** | | 40 | 40 | 100.0 % | 40/40 | | ort. 203.7 | ort. 251.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | |

Log notu: kapanista Python'un yuttugu (cikis kodunu etkilemeyen) istisna 0, gz sim / ros_gz_bridge'in kapanista hatali cikisi 13 (launch kapatirken; sonuclar daha once yazilir).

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
| -22 | cok_soguk | 1 | -20.43 | -22.00 | -0.00..-0.00 | 1.45 | 0 |
| -20 | cok_soguk | 1 | -18.42 | -19.92 | +0.08..+0.08 | 1.26 | 0 |
| -18 | cok_soguk | 1 | -16.50 | -17.93 | +0.07..+0.07 | 1.20 | 0 |
| -15 | cok_soguk | 1 | -13.61 | -14.92 | +0.08..+0.08 | 1.16 | 0 |
| -12 | cok_soguk | 1 | -10.75 | -11.95 | +0.05..+0.05 | 1.25 | 0 |
| -8 | cok_soguk | 1 | -6.88 | -7.93 | +0.07..+0.07 | 1.35 | 0 |
| -6 | cok_soguk | 1 | -5.01 | -5.99 | +0.01..+0.01 | 1.35 | 0 |
| -4 | cok_soguk | 1 | -3.04 | -3.94 | +0.06..+0.06 | 1.30 | 0 |
| -3 | cok_soguk | 1 | -2.09 | -2.95 | +0.05..+0.05 | 1.25 | 0 |
| -2 | cok_soguk | 1 | -1.10 | -1.93 | +0.07..+0.07 | 1.20 | 0 |
| 5 | soguk | 1 | 5.61 | 5.05 | +0.05..+0.05 | 1.15 | 0 |
| 8 | soguk | 1 | 8.50 | 8.05 | +0.05..+0.05 | 1.12 | 0 |
| 10 | soguk | 1 | 10.39 | 10.02 | +0.02..+0.02 | 1.11 | 0 |
| 11 | soguk | 1 | 11.39 | 11.05 | +0.05..+0.05 | 1.05 | 0 |
| 13 | soguk | 1 | 13.30 | 13.03 | +0.03..+0.03 | 1.11 | 0 |
| 17 | ilik | 1 | 17.14 | 17.03 | +0.03..+0.03 | 1.00 | 0 |
| 18 | ilik | 1 | 18.09 | 18.02 | +0.02..+0.02 | 1.05 | 0 |
| 19 | ilik | 1 | 19.05 | 19.01 | +0.01..+0.01 | 1.05 | 0 |
| 20 | ilik | 1 | 20.00 | 20.00 | -0.00..-0.00 | 1.02 | 0 |
| 22 | ilik | 1 | 21.95 | 22.03 | +0.03..+0.03 | 1.00 | 0 |
| 24 | ilik | 1 | 23.86 | 24.01 | +0.01..+0.01 | 1.00 | 0 |
| 26 | ilik | 1 | 25.80 | 26.03 | +0.03..+0.03 | 1.15 | 0 |
| 27 | ilik | 1 | 26.76 | 27.02 | +0.02..+0.02 | 1.20 | 0 |
| 28 | ilik | 2 | 27.69 | 27.99 | -0.02..+0.00 | 1.06 | 0 |
| 33 | sicak | 1 | 32.51 | 33.00 | -0.00..-0.00 | 1.15 | 0 |
| 36 | sicak | 1 | 35.42 | 36.02 | +0.02..+0.02 | 1.20 | 0 |
| 38 | sicak | 1 | 37.33 | 38.00 | +0.00..+0.00 | 1.11 | 0 |
| 40 | sicak | 1 | 39.25 | 40.00 | +0.00..+0.00 | 1.35 | 0 |
| 44 | sicak | 1 | 43.10 | 44.00 | +0.00..+0.00 | 1.27 | 0 |
| 52 | cok_sicak | 1 | 50.81 | 52.01 | +0.01..+0.01 | 1.26 | 0 |
| 55 | cok_sicak | 1 | 53.68 | 55.00 | -0.00..-0.00 | 1.31 | 0 |
| 58 | cok_sicak | 1 | 56.53 | 57.95 | -0.05..-0.05 | 1.25 | 0 |
| 60 | cok_sicak | 1 | 58.51 | 60.01 | +0.01..+0.01 | 1.35 | 0 |
| 65 | cok_sicak | 1 | 63.34 | 65.03 | +0.03..+0.03 | 1.22 | 0 |
| 70 | cok_sicak | 1 | 68.11 | 69.98 | -0.02..-0.02 | 1.26 | 0 |
| 80 | cok_sicak | 1 | 77.76 | 80.01 | +0.01..+0.01 | 1.40 | 0 |
| 85 | cok_sicak | 1 | 82.60 | 85.04 | +0.04..+0.04 | 1.51 | 0 |
| 90 | cok_sicak | 1 | 87.28 | 89.90 | -0.10..-0.10 | 1.26 | 0 |
| 95 | cok_sicak | 1 | 92.23 | 95.04 | +0.04..+0.04 | 1.35 | 0 |

Tum nesnelerde tahmin hatasi (tahmin - gercek): ortalama +0.022 C, mutlak en fazla 0.105 C (n = 40).

## Tasima ve reddetme (Gazebo'daki son konumlar)

- Tasinan 20 kup: hedef yuvaya uzaklik ortalama 0.9 mm, en fazla 1.1 mm (basari esigi 20 mm).
- Reddedilen (uyari) 20 kup: yerinden kayma ortalama 0.0 mm, en fazla 0.0 mm.

| Karar | n | Nesne basina ortalama sure (sim) [s] | Tepki durumunda ortalama sure (sim) [s] |
|---|---|---|---|
| cok_soguk | 10 | 25.4 | 12.1 (min 12.1, max 12.2) |
| soguk | 5 | 26.3 | 13.4 (min 13.2, max 13.5) |
| ilik | 10 | 26.8 | 14.2 (min 14.0, max 14.6) |
| sicak | 5 | 22.9 | 10.0 (min 9.9, max 10.1) |
| cok_sicak | 10 | 21.6 | 8.6 (min 8.0, max 9.3) |

## Yanlis / basarisiz nesneler

- yok
