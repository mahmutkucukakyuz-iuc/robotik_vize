# Soru 1 kosusu 4 (yerlesim: yerlesim_4)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.01 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 204.4 s, duvar saati 249.3 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| corba | 65.0 | cok_sicak | 20.02 | 30.86 | 63.34 | 65.03 | 1.22 | 0.5 | cok_sicak | evet | uyar_sicak | 21.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| buz | -20.0 | cok_soguk | 20.95 | 10.59 | -18.42 | -19.92 | 1.26 | 0.5 | cok_soguk | evet | uyar_soguk | 26.0 | birakildi, soguk uyari pozu (sol) |
| dondurma | -8.0 | cok_soguk | 19.65 | 13.11 | -6.88 | -7.93 | 1.35 | 0.5 | cok_soguk | evet | uyar_soguk | 25.6 | birakildi, soguk uyari pozu (sol) |
| icecek | 5.0 | soguk | 19.73 | 16.29 | 5.61 | 5.05 | 1.15 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.4 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 22.0 | ilik | 18.82 | 20.19 | 21.95 | 22.03 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 24.0 | ilik | 20.18 | 21.01 | 23.86 | 24.01 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 44.0 | sicak | 20.34 | 25.86 | 43.10 | 44.00 | 1.27 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.8 | sicak bolgesine birakildi (0.188, 0.068) |
| ocak | 80.0 | cok_sicak | 22.34 | 34.96 | 77.76 | 80.01 | 1.40 | 0.5 | cok_sicak | evet | uyar_sicak | 22.2 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
