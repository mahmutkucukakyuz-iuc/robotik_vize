# Soru 1 karar mekanizmasi: durum diyagrami

Otomatik uretildi: `ros2 run rk6_thermal durum_diyagrami` (kaynak: `rk6_thermal/state_machine.py` GECISLER tablosu). Not (2026-12-13): asagidaki durum tablosunda `|dT/dt|` kacisi ve satir sonu artiklari elle duzeltildi; komut yeniden calistirilirsa bu duzeltme kaybolur.

```mermaid
stateDiagram-v2
    direction TB
    [*] --> BASLA
    BASLA --> SEC : hazir
    BASLA --> BITTI : hazir_degil
    SEC --> YAKLAS : nesne_var
    SEC --> EVE_DON : nesne_kalmadi
    YAKLAS --> DOKUN_OLC : yaklasildi
    YAKLAS --> HATA : hareket_hatasi
    DOKUN_OLC --> SINIFLANDIR : olcum_gecerli
    DOKUN_OLC --> GECERSIZ : olcum_gecersiz
    DOKUN_OLC --> HATA : hareket_hatasi
    GECERSIZ --> YAKLAS : tekrar_dene
    GECERSIZ --> SEC : atla
    SINIFLANDIR --> TEPKI_SOGUK_UYARI : cok_soguk
    SINIFLANDIR --> TEPKI_TASI : soguk / ilik / sicak
    SINIFLANDIR --> TEPKI_SICAK_UYARI : cok_sicak
    TEPKI_TASI --> SEC : tepki_bitti
    TEPKI_TASI --> HATA : hareket_hatasi
    TEPKI_SOGUK_UYARI --> SEC : tepki_bitti
    TEPKI_SOGUK_UYARI --> HATA : hareket_hatasi
    TEPKI_SICAK_UYARI --> SEC : tepki_bitti
    TEPKI_SICAK_UYARI --> HATA : hareket_hatasi
    HATA --> SEC : atla
    EVE_DON --> BITTI : evde
    BITTI --> [*]
```

| Durum | Ne yapar |
|---|---|
| BASLA | kontrolculer bekleniyor |
| SEC | siradaki nesne (aci sirasi) |
| YAKLAS | ustune git, parmaklar acik; nesnenin iki yanina in |
| DOKUN_OLC | gripper kapanir; yalniz GECERLI (iki parmak temasta) ornekler, 0.5 s kayan ortalama, oturma \|dT/dt\| < 0.15 C/s (sinirdaysa 2 s) |
| GECERSIZ | algilama alaninda nesne yok (olcum gecersiz) |
| SINIFLANDIR | temas kaybi duzeltmesi + esiklerle kademe (0/15/30/50 C) |
| TEPKI_TASI | soguk -> soguk bolge (1.0x); ilik -> normal bolge (1.0x); sicak -> sicak bolge (1.6x hizli) |
| TEPKI_SOGUK_UYARI | birak, kol SOLA soguk uyari pozu, /thermal/warning |
| TEPKI_SICAK_UYARI | birak, HIZLA geri cekil, kol SAGA sicak uyari pozu, /thermal/warning |
| HATA | nesneyi guvenle birak |
| EVE_DON | home pozu |
| BITTI | sonuclar yazildi |

| Kaynak durum | Olay | Hedef durum |
|---|---|---|
| BASLA | hazir | SEC |
| BASLA | hazir_degil | BITTI |
| SEC | nesne_var | YAKLAS |
| SEC | nesne_kalmadi | EVE_DON |
| YAKLAS | yaklasildi | DOKUN_OLC |
| YAKLAS | hareket_hatasi | HATA |
| DOKUN_OLC | olcum_gecerli | SINIFLANDIR |
| DOKUN_OLC | olcum_gecersiz | GECERSIZ |
| DOKUN_OLC | hareket_hatasi | HATA |
| GECERSIZ | tekrar_dene | YAKLAS |
| GECERSIZ | atla | SEC |
| SINIFLANDIR | cok_soguk | TEPKI_SOGUK_UYARI |
| SINIFLANDIR | soguk | TEPKI_TASI |
| SINIFLANDIR | ilik | TEPKI_TASI |
| SINIFLANDIR | sicak | TEPKI_TASI |
| SINIFLANDIR | cok_sicak | TEPKI_SICAK_UYARI |
| TEPKI_TASI | tepki_bitti | SEC |
| TEPKI_TASI | hareket_hatasi | HATA |
| TEPKI_SOGUK_UYARI | tepki_bitti | SEC |
| TEPKI_SOGUK_UYARI | hareket_hatasi | HATA |
| TEPKI_SICAK_UYARI | tepki_bitti | SEC |
| TEPKI_SICAK_UYARI | hareket_hatasi | HATA |
| HATA | atla | SEC |
| EVE_DON | evde | BITTI |
