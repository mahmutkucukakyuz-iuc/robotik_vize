# Soru 1 kosusu 1 (yerlesim: yerlesim_1)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 214.6 s, duvar saati 255.6 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buz | -18.0 | cok_soguk | 20.03 | 10.91 | -16.52 | -17.95 | 1.26 | 0.5 | cok_soguk | evet | uyar_soguk | 28.6 | birakildi, soguk uyari pozu (sol) |
| dondurma | -6.0 | cok_soguk | 19.81 | 13.69 | -4.98 | -5.96 | 1.16 | 0.5 | cok_soguk | evet | uyar_soguk | 27.3 | birakildi, soguk uyari pozu (sol) |
| icecek | 8.0 | soguk | 19.88 | 17.12 | 8.50 | 8.06 | 1.10 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.5 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 20.0 | ilik | 19.06 | 19.80 | 20.01 | 20.01 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 27.1 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 26.0 | ilik | 20.03 | 21.47 | 25.77 | 25.99 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 40.0 | sicak | 20.49 | 24.99 | 39.25 | 40.00 | 1.22 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.9 | sicak bolgesine birakildi (0.188, 0.068) |
| corba | 60.0 | cok_sicak | 21.95 | 30.21 | 58.51 | 60.01 | 1.35 | 0.5 | cok_sicak | evet | uyar_sicak | 23.6 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 85.0 | cok_sicak | 20.46 | 35.76 | 82.44 | 84.87 | 1.16 | 0.5 | cok_sicak | evet | uyar_sicak | 25.1 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
