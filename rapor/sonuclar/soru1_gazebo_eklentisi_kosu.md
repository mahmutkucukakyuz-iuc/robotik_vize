# Soru 1 kosusu gazebo_eklentisi (yerlesim: yerlesim_1)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 214.1 s, duvar saati 256.0 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buz | -18.0 | cok_soguk | 20.02 | 10.79 | -16.56 | -17.98 | 1.30 | 0.5 | cok_soguk | evet | uyar_soguk | 28.7 | birakildi, soguk uyari pozu (sol) |
| dondurma | -6.0 | cok_soguk | 19.82 | 13.69 | -5.01 | -5.98 | 1.31 | 0.5 | cok_soguk | evet | uyar_soguk | 27.3 | birakildi, soguk uyari pozu (sol) |
| icecek | 8.0 | soguk | 19.85 | 17.11 | 8.50 | 8.05 | 1.05 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.4 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 20.0 | ilik | 19.06 | 19.78 | 20.03 | 20.03 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 27.0 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 26.0 | ilik | 20.03 | 21.49 | 25.78 | 26.00 | 1.06 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 40.0 | sicak | 20.53 | 24.94 | 39.24 | 39.99 | 1.11 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.6 | sicak bolgesine birakildi (0.188, 0.068) |
| corba | 60.0 | cok_sicak | 21.94 | 30.20 | 58.46 | 59.96 | 1.25 | 0.5 | cok_sicak | evet | uyar_sicak | 23.5 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 85.0 | cok_sicak | 20.45 | 35.89 | 82.64 | 85.07 | 1.35 | 0.5 | cok_sicak | evet | uyar_sicak | 25.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
