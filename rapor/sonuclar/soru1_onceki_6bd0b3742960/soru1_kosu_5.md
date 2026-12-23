# Soru 1 kosusu 5 (yerlesim: yerlesim_5)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 201.6 s, duvar saati 251.0 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ocak | 90.0 | cok_sicak | 20.05 | 37.00 | 87.28 | 89.90 | 1.26 | 0.5 | cok_sicak | evet | uyar_sicak | 21.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| corba | 58.0 | cok_sicak | 21.77 | 29.70 | 56.53 | 57.95 | 1.25 | 0.5 | cok_sicak | evet | uyar_sicak | 21.1 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| kahve | 38.0 | sicak | 21.02 | 24.58 | 37.33 | 38.00 | 1.11 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 23.0 | sicak bolgesine birakildi (0.188, 0.068) |
| oda | 28.0 | ilik | 21.71 | 22.37 | 27.68 | 27.98 | 1.01 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.200, 0.000) |
| su | 19.0 | ilik | 20.67 | 19.95 | 19.05 | 19.01 | 1.05 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| icecek | 10.0 | soguk | 19.95 | 17.57 | 10.39 | 10.02 | 1.11 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.1 | soguk bolgesine birakildi (0.188, -0.068) |
| dondurma | -4.0 | cok_soguk | 19.23 | 14.01 | -3.04 | -3.94 | 1.30 | 0.5 | cok_soguk | evet | uyar_soguk | 24.9 | birakildi, soguk uyari pozu (sol) |
| buz | -15.0 | cok_soguk | 19.78 | 11.41 | -13.61 | -14.92 | 1.16 | 0.5 | cok_soguk | evet | uyar_soguk | 25.2 | birakildi, soguk uyari pozu (sol) |
