# Soru 1 kosusu esik_testi (yerlesim: esik_testi)

Sinirlar [C]: [0.0, 15.0, 30.0, 50.0]; mod: tepkili

- Dogru siniflandirma: **8/8** (100.0 %); kup siniflama 8/8
- Oda sicakligi (duzeltme icin, gorev basinda olculdu): 20.03 C; temas kaybi k = 0.0375; kod ozeti 97877287541c
- Gorev suresi: simulasyon 215.4 s, duvar saati 265.6 s
- Basarisiz alma: 0, basarisiz birakma: 0, gecersiz olcum: 0, hareket hatasi: 0

| Nesne | Gercek [C] | Gercek sinif | Uzakta [C] | Yaninda [C] | Dokununca ham [C] | Tahmin [C] | Oturma [s] | Pencere [s] | Karar | Dogru | Tepki | Sure [s] | Sonuc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e0_alt | -0.5 | cok_soguk | 20.04 | 15.05 | 0.26 | -0.51 | 1.26 | 0.5 | cok_soguk | evet | uyar_soguk | 29.4 | birakildi, soguk uyari pozu (sol) |
| e0_ust | 0.5 | soguk | 19.90 | 15.32 | 1.25 | 0.52 | 1.25 | 0.5 | soguk | evet | tasi:soguk (1.0x) | 26.6 | soguk bolgesine birakildi (0.188, -0.068) |
| e15_alt | 14.5 | soguk | 18.40 | 18.28 | 14.73 | 14.52 | 1.00 | 2.0 | soguk | evet | tasi:soguk (1.0x) | 27.8 | soguk bolgesine birakildi (0.153, -0.129) |
| e15_ust | 15.5 | ilik | 19.47 | 18.83 | 15.71 | 15.54 | 1.00 | 0.5 | ilik | evet | tasi:normal (1.0x) | 26.1 | normal bolgesine birakildi (0.200, 0.000) |
| e30_alt | 29.5 | ilik | 19.64 | 22.20 | 29.14 | 29.50 | 1.20 | 0.5 | ilik | evet | tasi:normal (1.0x) | 27.4 | normal bolgesine birakildi (0.260, 0.000) |
| e30_ust | 30.5 | sicak | 20.79 | 22.73 | 30.12 | 30.51 | 1.15 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 22.8 | sicak bolgesine birakildi (0.188, 0.068) |
| e50_alt | 49.5 | sicak | 21.05 | 27.46 | 48.39 | 49.50 | 1.30 | 0.5 | sicak | evet | tasi:sicak (1.6x) | 24.2 | sicak bolgesine birakildi (0.153, 0.129) |
| e50_ust | 50.5 | cok_sicak | 22.89 | 28.13 | 49.37 | 50.51 | 1.17 | 0.5 | cok_sicak | evet | uyar_sicak | 24.4 | birakildi, hizla geri cekildi, sicak uyari pozu (sag) |
