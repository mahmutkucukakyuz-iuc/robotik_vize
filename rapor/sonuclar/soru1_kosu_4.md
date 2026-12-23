# Soru 1 kosusu 4 (yerlesim: yerlesim_4)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.02 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 212.3 s, duvar saati 256.6 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| corba | 65.0 | cok_sicak | 20.01 | 30.96 | 63.33 | 65.01 | 1.25 | 0.5 | cok_sicak | evet | uyar_sicak | 22.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| buz | -20.0 | cok_soguk | 20.79 | 10.66 | -18.43 | -19.93 | 1.16 | 0.5 | cok_soguk | evet | uyar_soguk | 28.6 | birakildi, soguk uyari pozu (sol) |
| dondurma | -8.0 | cok_soguk | 19.78 | 13.22 | -6.90 | -7.94 | 1.31 | 0.5 | cok_soguk | evet | uyar_soguk | 26.9 | birakildi, soguk uyari pozu (sol) |
| icecek | 5.0 | soguk | 19.84 | 16.35 | 5.62 | 5.06 | 1.15 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.4 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 22.0 | ilik | 18.82 | 20.19 | 21.94 | 22.02 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 24.0 | ilik | 20.18 | 21.02 | 23.86 | 24.01 | 1.02 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.7 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 44.0 | sicak | 20.31 | 25.88 | 43.07 | 43.97 | 1.16 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 23.5 | sicak bolgesine birakildi (0.188, 0.068) |
| ocak | 80.0 | cok_sicak | 22.29 | 34.95 | 77.79 | 80.05 | 1.41 | 0.5 | cok_sicak | evet | uyar_sicak | 24.3 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
