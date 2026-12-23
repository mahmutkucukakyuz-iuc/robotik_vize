# Soru 1 kosusu 2 (yerlesim: yerlesim_2)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.01 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 213.2 s, duvar saati 257.2 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dondurma | -2.0 | cok_soguk | 20.03 | 14.71 | -1.13 | -1.96 | 1.17 | 0.5 | cok_soguk | evet | uyar_soguk | 28.7 | birakildi, soguk uyari pozu (sol) |
| kahve | 33.0 | sicak | 19.88 | 23.13 | 32.54 | 33.03 | 1.26 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 24.4 | sicak bolgesine birakildi (0.188, 0.068) |
| su | 17.0 | ilik | 21.24 | 19.58 | 17.16 | 17.05 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.7 | normal bolgesine birakildi (0.200, 0.000) |
| corba | 52.0 | cok_sicak | 19.75 | 27.70 | 50.82 | 52.03 | 1.35 | 0.5 | cok_sicak | evet | uyar_sicak | 21.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 70.0 | cok_sicak | 20.82 | 32.33 | 68.12 | 69.99 | 1.27 | 0.5 | cok_sicak | evet | uyar_sicak | 23.0 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| buz | -22.0 | cok_soguk | 20.82 | 10.22 | -20.37 | -21.94 | 1.30 | 0.5 | cok_soguk | evet | uyar_soguk | 25.6 | birakildi, soguk uyari pozu (sol) |
| icecek | 13.0 | soguk | 19.60 | 18.23 | 13.30 | 13.04 | 1.10 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 27.4 | soguk bolgesine birakildi (0.188, -0.068) |
| oda | 28.0 | ilik | 19.64 | 21.85 | 27.71 | 28.01 | 1.16 | 0.5 | ilik | evet | tasi:normal (1.0x) | 29.2 | normal bolgesine birakildi (0.260, 0.000) |
