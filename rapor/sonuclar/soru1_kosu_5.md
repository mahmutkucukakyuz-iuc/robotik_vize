# Soru 1 kosusu 5 (yerlesim: yerlesim_5)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 205.9 s, duvar saati 249.7 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ocak | 90.0 | cok_sicak | 20.03 | 36.96 | 87.41 | 90.04 | 1.70 | 0.5 | cok_sicak | evet | uyar_sicak | 22.6 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| corba | 58.0 | cok_sicak | 21.69 | 29.62 | 56.60 | 58.02 | 1.40 | 0.5 | cok_sicak | evet | uyar_sicak | 21.7 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| kahve | 38.0 | sicak | 20.96 | 24.67 | 37.33 | 38.00 | 1.10 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 23.5 | sicak bolgesine birakildi (0.188, 0.068) |
| oda | 28.0 | ilik | 21.78 | 22.36 | 27.67 | 27.96 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.7 | normal bolgesine birakildi (0.200, 0.000) |
| su | 19.0 | ilik | 20.68 | 19.93 | 19.07 | 19.03 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| icecek | 10.0 | soguk | 19.93 | 17.59 | 10.42 | 10.04 | 1.20 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.4 | soguk bolgesine birakildi (0.188, -0.068) |
| dondurma | -4.0 | cok_soguk | 19.32 | 14.11 | -3.04 | -3.93 | 1.18 | 0.5 | cok_soguk | evet | uyar_soguk | 25.5 | birakildi, soguk uyari pozu (sol) |
| buz | -15.0 | cok_soguk | 19.80 | 11.44 | -13.65 | -14.96 | 1.22 | 0.5 | cok_soguk | evet | uyar_soguk | 26.1 | birakildi, soguk uyari pozu (sol) |
