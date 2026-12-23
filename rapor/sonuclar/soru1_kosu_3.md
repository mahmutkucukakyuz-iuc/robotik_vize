# Soru 1 kosusu 3 (yerlesim: yerlesim_3)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 213.2 s, duvar saati 259.9 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buz | -12.0 | cok_soguk | 20.03 | 12.31 | -10.78 | -11.98 | 1.41 | 0.5 | cok_soguk | evet | uyar_soguk | 28.2 | birakildi, soguk uyari pozu (sol) |
| dondurma | -3.0 | cok_soguk | 19.85 | 14.42 | -2.09 | -2.95 | 1.25 | 0.5 | cok_soguk | evet | uyar_soguk | 27.5 | birakildi, soguk uyari pozu (sol) |
| icecek | 11.0 | soguk | 19.87 | 17.81 | 11.40 | 11.06 | 1.06 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.3 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 18.0 | ilik | 19.29 | 19.34 | 18.10 | 18.03 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 27.0 | ilik | 19.85 | 21.67 | 26.77 | 27.03 | 1.20 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.8 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 36.0 | sicak | 20.59 | 23.99 | 35.41 | 36.00 | 1.11 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.7 | sicak bolgesine birakildi (0.188, 0.068) |
| corba | 55.0 | cok_sicak | 21.72 | 28.85 | 53.74 | 55.06 | 1.61 | 0.5 | cok_sicak | evet | uyar_sicak | 23.5 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 95.0 | cok_sicak | 20.38 | 38.05 | 92.23 | 95.04 | 1.40 | 0.5 | cok_sicak | evet | uyar_sicak | 24.9 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
