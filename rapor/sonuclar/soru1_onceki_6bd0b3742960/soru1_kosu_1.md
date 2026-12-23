# Soru 1 kosusu 1 (yerlesim: yerlesim_1)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 205.5 s, duvar saati 248.3 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buz | -18.0 | cok_soguk | 20.04 | 10.93 | -16.50 | -17.93 | 1.20 | 0.5 | cok_soguk | evet | uyar_soguk | 25.3 | birakildi, soguk uyari pozu (sol) |
| dondurma | -6.0 | cok_soguk | 19.62 | 13.62 | -5.01 | -5.99 | 1.35 | 0.5 | cok_soguk | evet | uyar_soguk | 25.5 | birakildi, soguk uyari pozu (sol) |
| icecek | 8.0 | soguk | 19.74 | 17.06 | 8.50 | 8.05 | 1.12 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.6 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 20.0 | ilik | 19.06 | 19.77 | 20.00 | 20.00 | 1.02 | 0.5 | ilik | evet | tasi:normal (1.0x) | 27.2 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 26.0 | ilik | 20.00 | 21.49 | 25.80 | 26.03 | 1.15 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.8 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 40.0 | sicak | 20.49 | 24.96 | 39.25 | 40.00 | 1.35 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 23.0 | sicak bolgesine birakildi (0.188, 0.068) |
| corba | 60.0 | cok_sicak | 21.95 | 30.17 | 58.51 | 60.01 | 1.35 | 0.5 | cok_sicak | evet | uyar_sicak | 21.8 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 85.0 | cok_sicak | 20.83 | 35.88 | 82.60 | 85.04 | 1.51 | 0.5 | cok_sicak | evet | uyar_sicak | 22.6 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
