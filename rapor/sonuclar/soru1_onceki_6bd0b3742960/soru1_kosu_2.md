# Soru 1 kosusu 2 (yerlesim: yerlesim_2)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.02 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 203.2 s, duvar saati 252.2 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dondurma | -2.0 | cok_soguk | 20.02 | 14.69 | -1.10 | -1.93 | 1.20 | 0.5 | cok_soguk | evet | uyar_soguk | 25.3 | birakildi, soguk uyari pozu (sol) |
| kahve | 33.0 | sicak | 19.79 | 23.08 | 32.51 | 33.00 | 1.15 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 23.3 | sicak bolgesine birakildi (0.188, 0.068) |
| su | 17.0 | ilik | 21.25 | 19.62 | 17.14 | 17.03 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.8 | normal bolgesine birakildi (0.200, 0.000) |
| corba | 52.0 | cok_sicak | 19.80 | 27.66 | 50.81 | 52.01 | 1.26 | 0.5 | cok_sicak | evet | uyar_sicak | 20.9 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 70.0 | cok_sicak | 20.82 | 32.29 | 68.11 | 69.98 | 1.26 | 0.5 | cok_sicak | evet | uyar_sicak | 21.6 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| buz | -22.0 | cok_soguk | 21.19 | 10.22 | -20.43 | -22.00 | 1.45 | 0.5 | cok_soguk | evet | uyar_soguk | 25.5 | birakildi, soguk uyari pozu (sol) |
| icecek | 13.0 | soguk | 19.62 | 18.23 | 13.30 | 13.03 | 1.11 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.4 | soguk bolgesine birakildi (0.188, -0.068) |
| oda | 28.0 | ilik | 19.46 | 21.76 | 27.70 | 28.00 | 1.10 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.7 | normal bolgesine birakildi (0.260, 0.000) |
