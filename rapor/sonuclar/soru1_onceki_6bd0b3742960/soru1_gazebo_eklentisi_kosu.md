# Soru 1 kosusu gazebo_eklentisi (yerlesim: yerlesim_1)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.01 C; temas kaybi k = 0.0375; kod ozeti 6bd0b3742960
- Gorev suresi: simulasyon 204.9 s, duvar saati 246.2 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buz | -18.0 | cok_soguk | 20.02 | 10.82 | -16.57 | -17.99 | 1.25 | 0.5 | cok_soguk | evet | uyar_soguk | 25.2 | birakildi, soguk uyari pozu (sol) |
| dondurma | -6.0 | cok_soguk | 19.62 | 13.63 | -5.01 | -5.99 | 1.40 | 0.5 | cok_soguk | evet | uyar_soguk | 25.4 | birakildi, soguk uyari pozu (sol) |
| icecek | 8.0 | soguk | 19.76 | 17.05 | 8.52 | 8.07 | 1.06 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.4 | soguk bolgesine birakildi (0.188, -0.068) |
| su | 20.0 | ilik | 19.05 | 19.77 | 20.03 | 20.03 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 27.0 | normal bolgesine birakildi (0.200, 0.000) |
| oda | 26.0 | ilik | 20.02 | 21.49 | 25.80 | 26.03 | 1.11 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.6 | normal bolgesine birakildi (0.260, 0.000) |
| kahve | 40.0 | sicak | 20.49 | 25.01 | 39.27 | 40.03 | 1.47 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 23.1 | sicak bolgesine birakildi (0.188, 0.068) |
| corba | 60.0 | cok_sicak | 21.98 | 30.22 | 58.51 | 60.01 | 1.50 | 0.5 | cok_sicak | evet | uyar_sicak | 22.0 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
| ocak | 85.0 | cok_sicak | 20.81 | 36.11 | 82.49 | 84.92 | 1.22 | 0.5 | cok_sicak | evet | uyar_sicak | 22.5 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
