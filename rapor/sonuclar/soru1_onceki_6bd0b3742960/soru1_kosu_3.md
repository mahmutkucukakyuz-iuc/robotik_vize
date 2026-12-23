# Soru 1 kosusu 3 (yerlesim: yerlesim_3)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.02 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 203.5 s, duvar saati 255.5 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buz | -12.0 | cok_soguk | 20.01 | 12.22 | -10.75 | -11.95 | 1.25 | 0.5 | cok_soguk | evet | uyar_soguk | 25.3 | birakildi, soguk uyari pozu (sol) |
| dondurma | -3.0 | cok_soguk | 19.67 | 14.31 | -2.09 | -2.95 | 1.25 | 0.5 | cok_soguk | evet | uyar_soguk | 25.2 | birakildi, soguk uyari pozu (sol) |
| icecek | 11.0 | soguk | 19.77 | 17.83 | 11.39 | 11.05 | 1.05 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.1 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 18.0 | ilik | 19.31 | 19.37 | 18.09 | 18.02 | 1.05 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.9 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 27.0 | ilik | 19.86 | 21.66 | 26.76 | 27.02 | 1.20 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.9 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 36.0 | sicak | 20.62 | 23.97 | 35.42 | 36.02 | 1.20 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.6 | sicak bolgesine birakildi (0.188, 0.068) |
| corba | 55.0 | cok_sicak | 21.75 | 28.89 | 53.68 | 55.00 | 1.31 | 0.5 | cok_sicak | evet | uyar_sicak | 21.3 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 95.0 | cok_sicak | 20.72 | 38.32 | 92.23 | 95.04 | 1.35 | 0.5 | cok_sicak | evet | uyar_sicak | 22.5 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
