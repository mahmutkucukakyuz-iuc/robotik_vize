# -*- coding: utf-8 -*-
"""Final raporunu uretir: rapor_final.html ve PDF (Windows, Microsoft Edge headless).

  py -3 rapor_uret.py

Soru 1 ve Soru 2 sayilari ../sonuclar altindaki JSON ve CSV dosyalarindan okunur. Elle surus sonucu
(soru2_elle_metrikler.csv) yoksa cikti 4801260209_TASLAK.pdf olur ve ilgili bolumde uyari kutusu gorunur;
varsa 4801260209.pdf uretilir ve elle surus haritasi Soru 2'nin ana sonucu olur.
"""
import csv
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
BU = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(BU, '..', 'sonuclar'))
DAL = 'https://github.com/mahmutkucukakyuz-iuc/robotik_vize/tree/final-isi-sensoru'
BLOB = DAL.replace('/tree/', '/blob/')
SINIF = {'cok_soguk': 'çok soğuk', 'soguk': 'soğuk', 'ilik': 'ılık', 'sicak': 'sıcak', 'cok_sicak': 'çok sıcak'}
SIRA = list(SINIF)


def tr(x, n=1):
    return f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


def ort(v):
    return sum(v) / len(v)


def js(ad):
    with open(os.path.join(S, ad), encoding='utf-8') as f:
        return json.load(f)


def tablo_csv(ad):
    with open(os.path.join(S, ad), encoding='utf-8') as f:
        return {r['ayar']: {k: (float(v) if k != 'ayar' else v) for k, v in r.items()} for r in csv.DictReader(f)}


def tablo(bas, satir, sinif=''):
    h = ''.join(f'<th>{b}</th>' for b in bas)
    g = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in satir)
    return f'<table class="{sinif}"><thead><tr>{h}</tr></thead><tbody>{g}</tbody></table>'


_sekil = [0]


def sekil(yol, yazi, en=100):
    _sekil[0] += 1
    tam = os.path.normpath(os.path.join(BU, yol))
    if not os.path.exists(tam):
        raise SystemExit(f'gorsel yok: {tam}')
    return (f'<figure><img src="{yol}" style="width:{en}%"><figcaption><b>Şekil {_sekil[0]}.</b> {yazi}'
            '</figcaption></figure>')


# ------------------------------------------------------------------ Soru 1 verisi
kosu = [js(f'soru1_kosu_{i}.json') for i in range(1, 6)]
ozetler = {k['ozet']['kod_ozeti'] for k in kosu}
if len(ozetler) != 1:
    raise SystemExit(f'kosularin kod ozeti farkli: {ozetler}')
KOD = ozetler.pop()
kup = [n for k in kosu for n in k['nesneler']]
DOGRU, TOPLAM = sum(n['dogru'] for n in kup), len(kup)
SIM, DUVAR = ort([k['ozet']['sure_sim_s'] for k in kosu]), ort([k['ozet']['sure_duvar_s'] for k in kosu])
HATA = [abs(n['tahmin_C'] - n['gercek_C']) for n in kup]
TASINAN = [n['konum_hata_mm'] for n in kup if 'konum_hata_mm' in n]
DURAN = [n['yer_degisimi_mm'] for n in kup if 'yer_degisimi_mm' in n]
if max(DURAN) > 0.05 or len(TASINAN) + len(DURAN) != TOPLAM:
    raise SystemExit('tasima / uyari sayilari beklenenden farkli')
TEPKI = {k: [] for k in SIRA}          # tepki durumunda gecen sure [s, sim], gecis kayitlarindan
for k in kosu:                         # gecis: [t, durum, olay, yeni durum]; SINIFLANDIR'dan cikan olay = sinif
    for (t0, _, olay, yeni), (t1, *_) in zip(k['gecisler'], k['gecisler'][1:]):
        if yeni.startswith('TEPKI'):
            TEPKI[olay].append(t1 - t0)
matris = {(g, k): sum(1 for n in kup if n['gercek_sinif'] == g and n['karar_sinif'] == k) for g in SIRA for k in SIRA}
esik = [js('soru1_kosu_esik_testi.json'), js('soru1_kosu_esik_denetim.json')]
gec = js('soru1_gecersiz_testi.json')
bos = next(n for n in gec['nesneler'] if n['gercek_sinif'] == 'gecersiz')
seed7, ekl = js('soru1_rastgele_seed7.json'), js('soru1_gazebo_eklentisi_kosu.json')
for e in esik + [gec, seed7, ekl]:
    if e['ozet']['kod_ozeti'] != KOD:
        raise SystemExit('ek kosularin kod ozeti farkli')


def d_n(e):
    return f"{e['ozet']['dogru']}/{e['ozet']['nesne_sayisi']}"


KONUM = ['iç yay; soğuklar sağda, sıcaklar solda', 'iç yay, karışık sıra', 'dördü iç, dördü dış yayda',
         'ikisi iç, altısı dış yayda', 'iç yay; 1. yerleşimin aynası']
for k, (ic, dis) in zip(kosu, [(8, 0), (8, 0), (4, 4), (2, 6), (8, 0)]):
    r = [round((n['x'] ** 2 + n['y'] ** 2) ** 0.5, 2) for n in k['nesneler']]
    if (r.count(0.27), r.count(0.32)) != (ic, dis):
        raise SystemExit('KONUM aciklamasi yerlesimle uyusmuyor')
if any(k['ozet'][h] for k in kosu for h in ('hareket_hatasi', 'alma_hata', 'birakma_hata')):
    raise SystemExit('kosularda hata var; rapordaki "hata olmadi" cumlesi yanlis')
t_kosu = tablo(
    ['Koşu', 'Sıcaklıklar [°C]', 'Küplerin konumu', 'Doğru', 'Görev süresi, simülasyon [s]', 'Duvar saati [s]'],
    [[str(i), ', '.join(tr(t, 0) for t in sorted(n['gercek_C'] for n in k['nesneler'])), KONUM[i - 1], d_n(k),
      tr(k['ozet']['sure_sim_s'], 2), tr(k['ozet']['sure_duvar_s'], 2)] for i, k in enumerate(kosu, 1)]
    + [['<b>Toplam</b>', f'{TOPLAM} küp', '', f'<b>{DOGRU}/{TOPLAM} (%{tr(100 * DOGRU / TOPLAM, 0)})</b>',
        f'<b>ort. {tr(SIM)}</b>', f'<b>ort. {tr(DUVAR)}</b>']], 'sayi kosu')
t_matris = tablo(['Gerçek \\ Karar'] + [SINIF[s] for s in SIRA],
                 [[SINIF[g]] + [str(matris[g, k]) if matris[g, k] else '·' for k in SIRA] for g in SIRA], 'sayi')

# ------------------------------------------------------------------ Soru 2 verisi
K = tablo_csv('soru2_kesif_metrikler.csv')['soru2_harita.yaml']
P = tablo_csv('soru2_param_metrikler.csv')
# Turu kim surdu: 'ogrenci' (ok tuslariyla) ya da 'komut' (panelin surus arayuzune betikle gonderilen komutlar).
# 'ogrenci' yalniz turu gercekten ogrenci surdugunde yazilir.
SURUCU = 'ogrenci'
ELLE = os.path.exists(os.path.join(S, 'soru2_elle_metrikler.csv'))
E = tablo_csv('soru2_elle_metrikler.csv')['soru2_elle_harita.yaml'] if ELLE else None
EP = tablo_csv('soru2_elle_param_metrikler.csv') if ELLE else None
TAM = ELLE and E['kapsama'] >= 0.95      # bina yeterince gezilmediyse teslim dosyasi uretilmez

TUR = 'Elle sürüş turu' if SURUCU == 'ogrenci' else 'Komutla sürülen tur'
TUR_CUMLE = ('Bu raporda kullanılan tur öğrenci tarafından demo panelinden klavyeyle sürüldü (0,3–0,5 m/s); keşif algoritması kapalıydı.' if SURUCU == 'ogrenci' else
             'Bu raporda kullanılan turda sürüş komutları panelin aynı elle sürüş arayüzüne bir betikle gönderildi: robot, plana '
             'bakılarak belirlenen ara noktalara sırayla yöneltildi; keşif algoritması kapalıydı. Robotu tuşlarla elle sürmek '
             'için aynı arayüz kullanılır.')
OLCUT = [('Doğruluk (bilinen hücrelerde)', 'dogruluk'), ('Dengeli doğruluk', 'dengeli_dogruluk'),
         ('Dolu hücre precision', 'dolu_precision'), ('Dolu hücre recall', 'dolu_recall'), ('Dolu hücre IoU', 'dolu_iou'),
         ('Dolu hücre recall (±1 hücre tolerans)', 'dolu_recall_tol1'), ('Boş alan IoU', 'bos_iou'), ('Kapsama', 'kapsama')]
t_harita = tablo(['Ölçüt'] + ([TUR] if ELLE else []) + ['Otomatik keşif'],
                 [[ad] + ([tr(E[k], 4)] if ELLE else []) + [tr(K[k], 4)] for ad, k in OLCUT]
                 + [['Yanlış dolu hücre'] + ([str(int(E['yanlis_dolu_hucre']))] if ELLE else []) + [str(int(K['yanlis_dolu_hucre']))],
                    ['Bina dışında bilinen hücre'] + ([str(int(E['dis_bolgede_bilinen']))] if ELLE else [])
                    + [str(int(K['dis_bolgede_bilinen']))]], 'sayi')
AYAR = [('R005', 'Çözünürlük 0,05 m (varsayılan)'), ('R010', 'Çözünürlük 0,10 m'), ('R020', 'Çözünürlük 0,20 m'),
        ('BOS_GUCLU', 'l_free = −1,0'), ('BOS_ZAYIF', 'l_free = −0,1'), ('FILTRE_YOK', 'Işın maskesi ve sıyırma filtresi kapalı'),
        ('MENZIL4', 'max_range = 4 m'), ('ISIN4', 'beam_step = 4 (360 ışın)')]


def t_param(D):
    return tablo(['Ayar', 'Dolu precision', 'Dolu recall', 'Dolu IoU', 'Boş IoU', 'Doğruluk', 'Kapsama', 'Bilinen hücre'],
                 [[ad] + [tr(D[k][m], 3) for m in ('dolu_precision', 'dolu_recall', 'dolu_iou', 'bos_iou', 'dogruluk')]
                  + [tr(D[k]['kapsama'], 4)]
                  + [f"{int(D[k]['bilinen_hucre']):,}".replace(',', ' ')] for k, ad in AYAR], 'sayi')




def bilinmeyen_bos(ad):
    with open(os.path.join(S, ad), encoding='utf-8') as f:
        return int(re.search(r'^Toplam: (\d+) hucre', f.read(), flags=re.M)[1])


BB_K = bilinmeyen_bos('soru2_kesif_metrikler.md')
BB_E = bilinmeyen_bos('soru2_elle_metrikler.md') if ELLE else None
BB = '' if not ELLE else f'iki haritada da {BB_E} hücre' if BB_E == BB_K else f'{BB_E} ve {BB_K} hücre'


def param_sekli():
    _sekil[0] += 1
    kisa = {'R005': '0,05 m (varsayılan)', 'R010': '0,10 m', 'R020': '0,20 m', 'BOS_GUCLU': 'l_free = −1,0', 'BOS_ZAYIF': 'l_free = −0,1',
            'FILTRE_YOK': 'Işın filtresi kapalı', 'MENZIL4': 'max_range = 4 m', 'ISIN4': 'beam_step = 4'}
    h = ''.join(f'<div><p>{kisa[k]}<br>IoU {tr(P[k]["dolu_iou"], 3)}</p><img src="sekiller/soru2_param_{k}.png"></div>' for k, _ in AYAR)
    renk = [('#000', 'doğru dolu'), ('#e61919', 'yanlış dolu'), ('#ff9900', 'görülebilir, dolu değil'), ('#bf00bf', 'yanlış boş'),
            ('#00a68c', 'bina dışında boş (hata)'), ('#b8d6f2', 'bilinmeyen boş'), ('#8c8c9e', 'engel içi')]
    l = ''.join(f'<span><i style="background:{r}"></i>{a}</span>' for r, a in renk)
    return (f'<figure><div class="pizgara">{h}<div class="lej">{l}</div></div><figcaption><b>Şekil {_sekil[0]}.</b> Otomatik keşif '
            'kaydının 8 ayarla haritaları, gerçek planın üstünde.</figcaption></figure>')


ELLE_KUTU = '' if TAM else (
    f'<div class="taslak"><b>TASLAK: elle sürüş turu eksik.</b> Kapsama {tr(E["kapsama"], 3)}; en az 0,95 olmalı. '
    'Gezilmeyen odalar var, tur yenilenmeli.</div>') if ELLE else (
    '<div class="taslak"><b>TASLAK: elle sürüş sonucu bekleniyor.</b> Ödev, haritanın elle sürülen robotla çıkarılmasını '
    'istiyor. Tur yapılıp <code>rapor_uret.py</code> yeniden çalıştırılınca bu kutu kalkar, elle sürüş haritası ana sonuç '
    'olarak buraya gelir. Bu hâliyle Canvas\'a yüklenmez.</div>')

CSS = """
@page{size:A4;margin:18mm 17mm 18mm 17mm;@bottom-center{content:counter(page) " / " counter(pages);font:9pt "Segoe UI",sans-serif;color:#667}}
*{box-sizing:border-box}
body{font:10.3pt/1.48 "Segoe UI",Calibri,sans-serif;color:#1b1f24;margin:0}
h1{font-size:18pt;margin:0 0 8pt;color:#12324f}
h2{font-size:14pt;margin:18pt 0 6pt;color:#12324f;border-bottom:1.4pt solid #12324f;padding-bottom:2pt;break-after:avoid}
h3{font-size:11.4pt;margin:12pt 0 4pt;color:#12324f;break-after:avoid}
p{margin:0 0 6pt;text-align:left}
ul,ol{margin:2pt 0 7pt;padding-left:17pt}li{margin:1.5pt 0}
table{border-collapse:collapse;width:100%;margin:5pt 0 9pt;font-size:9pt;break-inside:avoid}
th{background:#e8eef4;text-align:left}th,td{border:.6pt solid #b9c4cf;padding:3pt 5pt;vertical-align:top}
table.sayi td:not(:first-child),table.sayi th:not(:first-child){text-align:center}
table.kunye{font-size:9.6pt}table.kunye td:first-child{width:27%;font-weight:600;background:#f3f6f9}
code{font:8.8pt Consolas,monospace;background:#f1f3f5;padding:0 2pt;border-radius:2pt;overflow-wrap:anywhere}
pre{font:8.4pt/1.4 Consolas,monospace;background:#f4f6f8;border:.6pt solid #d3dae1;border-radius:3pt;padding:6pt 8pt;margin:4pt 0 9pt;white-space:pre-wrap;break-inside:avoid}
pre code{background:none;padding:0;font-size:8.4pt}
figure{margin:7pt 0 10pt;text-align:center;break-inside:avoid}figcaption{font-size:8.9pt;color:#3d4650;margin-top:3pt;text-align:left}
p:has(+pre){break-after:avoid}
table.sayi.kosu td:nth-child(2){white-space:nowrap}
.eq{text-align:center;margin:6pt 0 8pt;font-size:11pt}
.taslak{border:1.4pt solid #b45309;background:#fff4e2;padding:7pt 9pt;margin:7pt 0;break-inside:avoid}
.pizgara{display:grid;grid-template-columns:repeat(3,1fr);gap:5pt 7pt}.pizgara p{margin:0 0 2pt;text-align:center;font-size:8.8pt;line-height:1.25;font-weight:600}.pizgara img{width:100%;display:block;border:.5pt solid #8a939c}
.lej{align-self:center;text-align:left;font-size:8.6pt;padding-left:8pt}.lej span{display:block;margin:2pt 0}.lej i{display:inline-block;width:9pt;height:9pt;margin-right:5pt;border:.4pt solid #555;vertical-align:-1pt}
table.bol{break-inside:auto}table.bol tr{break-inside:avoid}
p.tb{margin:4pt 0 0;break-after:avoid}
a{color:#17548c;text-decoration:none}
"""

H = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>4801260209 - BLMU7619 Final Raporu</title>
<style>{CSS}</style></head><body>
<h1>BLMU7619 Robot Teknolojileri – Final Projesi Raporu</h1>
<table class="kunye"><tbody>
<tr><td>Öğrenci</td><td>Mahmut KÜÇÜKAKYÜZ – 4801260209</td></tr>
<tr><td>Dersin öğretim üyesi</td><td>Dr. Öğr. Üyesi Nihal ALTUNTAŞ</td></tr>
<tr><td>Ortam</td><td>Ubuntu 26.04 LTS (WSL2), ROS 2 Lyrical, Gazebo Jetty</td></tr>
<tr><td>GitHub deposu (final dalı)</td><td><a href="{DAL}">{DAL.replace('https://', '')}</a></td></tr>
<tr><td>Demo videoları</td><td><a href="{BLOB}/video/rk6_final_soru1_demo.mp4">Soru 1: rk6_final_soru1_demo.mp4</a> · <a href="{BLOB}/video/rk6_final_soru2_demo.mp4">Soru 2: rk6_final_soru2_demo.mp4</a></td></tr>
</tbody></table>
<p>Final kodu deponun <code>final-isi-sensoru</code> dalındadır; varsayılan dal <code>main</code> vize projesidir. Bütün sayılar depodaki <code>rapor/sonuclar/</code> dosyalarından alınmıştır.</p>

<h2>Soru 1. Uç Efektörde Sıcaklık Sensörü ve Karar Mekanizması</h2>
<h3>1.1 Senaryo</h3>
<p>Vize projesindeki 6 serbestlik dereceli rk6 kolunun çevresinde sıcaklıkları farklı 8 küp durur. Robot küpleri açı sırasıyla tek tek yoklar: küpün üstüne gider, parmakları açık hâlde iki yanına iner, gripper'ı kapatıp dokunur, okuma oturana kadar bekler, sıcaklığı sınıflandırır ve sınıfa göre tepki verir. Sensör insan parmağı gibi çalışır: nesnenin sıcaklığını ancak dokununca öğrenir.</p>
{tablo(['Kademe', 'Aralık', 'Robotun tepkisi'], [
    ['Çok soğuk', 'T &lt; 0 °C', 'Küpü bırakır, yavaşça kalkar, kol robotun soluna uyarı pozuna gider, <code>/thermal/warning</code> yayınlanır'],
    ['Soğuk', '<nobr>0 – 15 °C</nobr>', 'Küpü soğuk bölgesine (mavi) taşır'],
    ['Ilık', '<nobr>15 – 30 °C</nobr>', 'Küpü normal bölgeye (gri) taşır'],
    ['Sıcak', '<nobr>30 – 50 °C</nobr>', 'Küpü sıcak bölgesine (turuncu) daha hızlı taşır'],
    ['Çok sıcak', 'T ≥ 50 °C', 'Küpü hemen bırakır, hızla geri çekilir, kol robotun sağına uyarı pozuna gider, <code>/thermal/warning</code> yayınlanır']])}
<p>Her yerleşimde 2 çok soğuk, 1 soğuk, 2 ılık, 1 sıcak ve 2 çok sıcak küp bulunur; böylece ödevdeki "en az 2 fazla sıcak, 2 fazla soğuk ve 2 ılık nesne" koşulu sağlanır. Küplerin adı, sıcaklığı ve konumu tek bir YAML dosyasındadır (<code>config/yerlesimler/yerlesim_1..5.yaml</code>). Gazebo dünyası bu dosyadan üretilir; her çalıştırmada <code>layout:=</code> ile başka yerleşim, <code>seed:=</code> ile rastgele konumlar seçilebilir.</p>
{sekil('sekiller/soru1_tepkiler.jpg', 'Yerleşim 1 kaydından dört tepki. Bırakma bölgeleri: mavi soğuk, gri normal, turuncu sıcak. Uyarı verilen küpler yerinden oynatılmaz.', 88)}

<h3>1.2 Vize sonrası değişiklikler</h3>
<ul>
<li>Robotun kinematiği ve gripper'ı aynıdır. Her iki parmak ucunun iç yüzüne birer sıcaklık sensörü linki eklendi (<code>rk6_thermal.xacro</code>); <code>thermal:=true</code> verilmezse vize modeli değişmez. <code>gazebo.launch.py</code> dosyasına bu seçenek ve penceresiz çalıştırma (<code>gui:=false</code>) eklendi.</li>
<li><code>rk6_thermal</code> paketi yazıldı: sanal sensör, ham veri çevirici, geçerlilik denetimi, durum makineli karar düğümü, yerleşimler ve otomatik değerlendirme.</li>
<li>Aynı sensör modelinin Gazebo C++ eklentisi (<code>rk6_fingertip_thermometer</code>) karşılaştırma için eklendi; varsayılan kaynak sanal sensör düğümüdür.</li>
<li><code>rk6_control</code> ve <code>rk6_manipulation</code> (ters kinematik, kavrama) vizedeki hâliyle kullanıldı.</li>
</ul>

<h3>1.3 Sensör modeli</h3>
<p><code>virtual_thermometer</code> düğümü parmak ucu konumunu TF'ten, küplerin canlı konumunu Gazebo'dan alır. Her sensör tek düğümlü bir ısıl kütle olarak modellenmiştir; ısı iletimi sensör ile küp yüzeyi arasındaki en kısa uzaklığa (d) bağlıdır:</p>
<div class="eq"><i>dT/dt</i> = <i>G</i><sub>ortam</sub> (<i>T</i><sub>ortam</sub> − <i>T</i>) + Σ<sub>i</sub> <i>G</i>(<i>d</i><sub>i</sub>) (<i>T</i><sub>i</sub> − <i>T</i>)</div>
{tablo(['Uzaklık', 'İletim G(d)', 'Durum', 'Ölçüm'], [
    ['d ≤ 1,5 mm', '1/τ<sub>temas</sub> − G<sub>ortam</sub>, τ<sub>temas</sub> = 0,15 s', '<code>TEMAS</code>', 'geçerli'],
    ['1,5 – 20 mm', '1,9 · G<sub>ortam</sub> · (1 − d / 20 mm)²', '<code>YAKIN_ALAN</code>', 'geçersiz'],
    ['d ≥ 20 mm', '0 (yalnız ortam)', '<code>NESNE_YOK</code>', 'geçersiz']])}
<p>Burada G<sub>ortam</sub> = 1/τ<sub>ortam</sub> ve τ<sub>ortam</sub> = 4 s'dir. Temasta toplam iletim 1/τ<sub>temas</sub> olur; denge okumasındaki ortama doğru sapma k = τ<sub>temas</sub>/τ<sub>ortam</sub> = 0,0375'tir (Bölüm 1.6).</p>
<p><b>Algılama mesafesi.</b> Karar için iki parmağın da küpe 1,5 mm ya da daha yakın olması gerekir. 20 mm'ye kadar okuma nesneye doğru zayıfça kayar ama karar için kullanılmaz; daha uzakta sensör yalnız oda sıcaklığını (20 °C) okur.</p>
<p><b>Geçersiz ölçüm.</b> <code>thermal_monitor</code> her ölçümle birlikte <code>/gripper_temperature/valid</code> ve <code>/status</code> yayınlar; geçersiz ölçümde <code>variance</code> alanı −1 olur. Bir parmaktan 0,5 s veri gelmezse durum <code>SENSOR_YOK</code> olur. Karar düğümü yalnız geçerli örnekleri sayar; en az 5 geçerli örnek yoksa <code>GECERSIZ</code> durumuna geçer, bir kez yeniden dener ve nesneyi atlar.</p>

<h3>1.4 Gürültü modeli</h3>
<p>Model gerçek devredeki zinciri izler: 5 V besleme, 10 kΩ sabit direnç, 10 kΩ NTC (B = 3950) ve 10 bit ADC.</p>
<div class="eq"><i>R</i> = <i>R</i><sub>0</sub>(1 + <i>e</i>) · exp[<i>B</i>(1/<i>T</i> − 1/<i>T</i><sub>0</sub>)] &nbsp;&nbsp;&nbsp; ADC = round(1023 · <i>R</i>/(10 kΩ + <i>R</i>) + <i>n</i>), &nbsp; <i>n</i> ~ N(0, σ²), σ = 0,5 LSB</div>
<ul>
<li><b>Gauss gürültüsü (n):</b> her örnekte bağımsız; 25 °C'de yaklaşık 0,045 °C, 85 °C'de yaklaşık 0,18 °C eder.</li>
<li><b>Nicemleme:</b> bir ADC adımı 24 °C'de 0,09 °C, 85 °C'de 0,36 °C'dir (NTC eğrisi sıcakta yatıklaşır).</li>
<li><b>Tolerans hatası (e):</b> sabit ve sistematik; sol parmakta +%0,4, sağ parmakta −%0,6.</li>
</ul>
<p>Ham ADC <code>/gripper_tip/&lt;left|right&gt;/adc</code> konusunda, çevrilmiş sıcaklık <code>/gripper_tip/&lt;left|right&gt;/temperature</code>, iki parmağın ortalaması <code>/gripper_temperature</code> konusunda yayınlanır (20 Hz).</p>

<h3>1.5 Karar mekanizması ve durum diyagramı</h3>
<p>Karar ayrı bir düğümde (<code>thermal_pick</code>) verilir ve yalnız işlenmiş sıcaklığı kullanır. 12 durumlu durum makinesinin geçişleri kodda bir tablo olarak tanımlıdır; Şekil 2 bu tablodan üretilir. Anlık durum <code>/thermal/state</code> konusunda yayınlanır.</p>
{sekil('sekiller/soru1_durum_diyagrami.svg', 'Durum diyagramı. Kırmızı kesikli oklar <code>hareket_hatasi</code> olayı, gri kesikli oklar geçersiz ölçüm yoludur. Durum ve olay adları koddaki gibidir (Türkçe karakter kullanılmaz).', 90)}

<h3>1.6 Gürültüye dayanıklılık</h3>
{tablo(['Yöntem', 'Gerekçe'], [
    ['İki parmağın ortalaması', 'Bağımsız ADC gürültüsünü √2 kat azaltır; ters işaretli tolerans hataları kısmen birbirini götürür.'],
    ['Geçerlilik kapısı', 'Temas yokken gelen okuma nesnenin sıcaklığı değildir; karara katılmaz.'],
    ['0,5 s kayan ortalama (10 örnek)', 'Beyaz gürültüyü yaklaşık √10 kat azaltır; süre τ<sub>temas</sub> değerinin üç katı olduğu için oturmuş değeri fazla geciktirmez.'],
    ['Oturma koşulu: |dT/dt| &lt; 0,15 °C/s', '85 °C küpe dokunurken okuma 20 °C\'den yükselirken ılık ve sıcak aralıklarından geçer. Karar okuma oturunca verilir; oturmazsa en çok 8 s beklenir (deneylerde 40 küpün hepsinde oturdu).'],
    ['Temas kaybı düzeltmesi (k = 0,0375)', 'Temaslı sensör dengede ortama doğru %3,75 eksik okur (85 °C → 82,6 °C). Düzeltilmezse eşik yakınındaki küpler yanlış sınıflanır.'],
    ['Eşik koruma bandı 0,5 °C', 'Tahmin bir eşiğe 0,5 °C\'den yakınsa ölçüm 2 s\'ye uzatılır.'],
    ['Histerezis 0,5 °C', 'Sürekli yayınlanan canlı kademede sınır çevresindeki titremeyi önler. Küp başına tek karar verildiği için karar düğümünde kullanılmaz; orada yalnız sapma eklerdi.']], 'bol')}
{sekil('sekiller/soru1_sicaklik_izi.png', 'Bir görev boyunca <code>/gripper_temperature</code> (yerleşim 1, video kaydı). Yeşil alanlar geçerli ölçüm (iki parmak temasta), kesikli çizgiler eşikler, noktalar kararda kullanılan düzeltilmiş tahminlerdir.', 96)}

<h3>1.7 Deney sonuçları</h3>
<p>Senaryo beş farklı yerleşimle, yerleşim başına bir kez çalıştırıldı. <b>{TOPLAM} küpün {DOGRU}'ı doğru sınıflandırıldı (%{tr(100 * DOGRU / TOPLAM, 0)}); ortalama görev süresi {tr(SIM)} s simülasyon zamanıdır</b> ({tr(DUVAR)} s duvar saati). Görev süresi, kontrolcüler hazır olduktan sonra oda sıcaklığı ölçümünden kolun başlangıç pozuna dönüşüne kadar geçen süredir.</p>
{t_kosu}
<p>İç yay r = 0,27 m, dış yay r = 0,32 m'dir; küpler bu iki yaydaki 14 noktaya dağıtılmıştır. Hiçbir koşuda hareket, alma ya da bırakma hatası olmadı. Karışıklık matrisi (satır gerçek sınıf, sütun karar):</p>
{t_matris}
<ul>
<li>Düzeltilmiş sıcaklık tahmininin gerçek değerden mutlak farkı ortalama {tr(ort(HATA), 3)} °C, en çok {tr(max(HATA), 3)} °C.</li>
<li>Taşınan {len(TASINAN)} küp hedefinden ortalama {tr(ort(TASINAN))} mm, en çok {tr(max(TASINAN))} mm uzağa bırakıldı; uyarı verilen {len(DURAN)} küp yerinden oynamadı.</li>
<li>Tepki durumunda geçen ortalama süre: {', '.join(f'{SINIF[k]} {tr(ort(TEPKI[k]))} s' for k in SIRA)}. Hızlı tepkilerin çarpanı sıcakta 1,6, çok sıcakta 2,0'dır; eklem hızı 1,0 rad/s ile sınırlandığı için gerçekleşen süre ılığa göre {tr(ort(TEPKI['ilik']) / ort(TEPKI['sicak']))} kat, çok soğuğa göre {tr(ort(TEPKI['cok_soguk']) / ort(TEPKI['cok_sicak']))} kat kısadır.</li>
</ul>
<p>Değerlendirmeye katılmayan ek denemeler:</p>
{tablo(['Deneme', 'Sonuç'], [
    ['Eşiklerin iki yanında 0,5 °C uzaktaki 8 küp', f'{d_n(esik[0])} doğru'],
    ['Eşiğe yakın 6 küp (−1; −0,5; 14,5; 30,5; 51; 51,5 °C)', f'{d_n(esik[1])} doğru'],
    ['Geçersiz ölçüm: küp olmayan bir hedefe dokunma', f"{bos['n_gecersiz']} örneğin {bos['n_gecersiz']}'i geçersiz sayıldı, hedef atlandı; aynı koşudaki 2 küp doğru"],
    ['Rastgele konumlar (<code>seed:=7</code>)', f'{d_n(seed7)} doğru'],
    ['Sensör kaynağı olarak Gazebo C++ eklentisi', f'{d_n(ekl)} doğru, kararlar sanal sensörle aynı']])}
<p><b>Sınırlar.</b> Küplerin sıcaklığı zamanla değişmez ve dokunma küpü soğutup ısıtmaz. Temas kaybı katsayısı sensör modelinden alınmıştır; gerçek donanımda iki referans sıcaklıkla kalibre edilmesi gerekir.</p>

<h3>1.8 Derleme ve çalıştırma</h3>
<p>ROS 2 Lyrical (desktop), Gazebo Jetty, <code>ros_gz</code>, <code>gz_ros2_control</code> ve <code>ros2_controllers</code> kurulu olmalıdır; depodaki <code>kurulum_wsl.sh</code> bunları kurar. Final için birkaç ek paket gerekir. Çalışma alanı bir kez kurulur (iki soru için ortaktır):</p>
<pre><code>sudo apt install -y ros-lyrical-teleop-twist-keyboard \\
    python3-yaml python3-pil python3-pytest
source /opt/ros/lyrical/setup.bash
mkdir -p ~/rt_final_ws
git clone -b final-isi-sensoru \\
    https://github.com/mahmutkucukakyuz-iuc/robotik_vize.git ~/rt_final_ws/src
cd ~/rt_final_ws
colcon build --symlink-install --packages-up-to rk6_thermal
source install/setup.bash</code></pre>
<p>Açılan <b>her yeni terminalde</b> önce <code>source ~/rt_final_ws/install/setup.bash</code> çalıştırılır (iki soru için de geçerlidir).</p>
<pre><code>ros2 launch rk6_thermal thermal_demo.launch.py                      # yerleşim 1
ros2 launch rk6_thermal thermal_demo.launch.py layout:=yerlesim_3   # başka yerleşim (1..5)
ros2 launch rk6_thermal thermal_demo.launch.py seed:=7              # rastgele konumlar
ros2 run rk6_thermal soru1_degerlendir --out ~/rk6_results/soru1    # 5 koşu ve özet tablo
ros2 topic echo /thermal/state                                      # durum makinesini izleme</code></pre>

<h2>Soru 2. 2B Doluluk Izgarası Haritalama</h2>
<h3>2.1 Robot ve sensörler</h3>
<p><code>rk6_diffbot</code> bu proje için tasarlanmış diferansiyel sürüşlü bir robottur: gövde 0,32 × 0,26 m, teker yarıçapı 0,05 m, tekerler arası 0,30 m. Lazer tarayıcı 360° görür, 1440 ışınlıdır (0,25°), menzili 0,12–12 m, hızı 10 Hz'dir.</p>
<p><b>Gürültüsüzlük.</b> Odometri, Gazebo'nun gerçek dünya pozundan 50 Hz ile yayınlanır; teker kayması karışmaz. Lazerde gürültü tanımı yoktur ve robot dururken ardışık taramalar arasındaki fark 0 ölçüldü. Rastgele gürültü olmasa da GPU tabanlı lazerin sabit ölçüm hataları vardır: 0,5 m'den büyük hataların çoğu her taramada aynı dört ışında (±45°, ±135°) ve duvarı sıyıran ışınlarda çıkar. Bu ışınlar haritalamada maskelenir ve filtrelenir (Bölüm 2.3).</p>

<h3>2.2 Ortam</h3>
<p>Dünya hazır alınmadı, bu proje için üretildi: 14 m × 10 m bina, ortada 2 m genişliğinde bir koridor, 1,2 m kapılarla koridora açılan 5 oda, 6 kutu ve 5 silindir engel; hepsi statiktir. Gazebo dünyası ve karşılaştırmada kullanılan gerçek plan aynı <code>config/ortam.yaml</code> dosyasından üretilir, bu yüzden ikisi birbirinden ayrışamaz.</p>
{sekil('../sonuclar/soru2_gazebo_egik.png', 'Gazebo ortamı.', 74)}

<h3>2.3 Haritalama algoritması</h3>
<p>Haritalama düğümü (<code>haritalama</code>; <code>mapper_node.py</code> ve <code>grid.py</code>) bu proje için yazıldı; hazır SLAM ya da haritalama paketi kullanılmadı. Yöntem, bilinen pozlarla log-odds doluluk ızgarasıdır. Her taramada:</p>
<ol>
<li><b>Poz eşleştirme.</b> Taramanın zaman damgasındaki robot pozu, iki odometri örneği arasında ara değerlenir; robot dönerken duvarlar bulaşmaz.</li>
<li><b>Filtre.</b> Dört sabit hatalı ışın atlanır; yüzeye 10°'den küçük açıyla sıyırarak gelen dönüşler atılır.</li>
<li><b>Işın izleme.</b> Lazerin hücresinden uç hücreye Bresenham çizgisi çizilir. Işının geçtiği hücreler boş, geçerli bir engel dönüşünün uç hücresi dolu gözlem alır. Menzil dışı ışında uç hücre dolu sayılmaz.</li>
<li><b>Güncelleme.</b> Bir taramada her hücre en çok bir kez güncellenir; dolu gözlenen hücreye aynı taramada boş gözlem verilmez.</li>
</ol>
<div class="eq"><i>L</i> ← sınırla(<i>L</i> + <i>l</i>, −2,0, 3,5), &nbsp; <i>l</i><sub>dolu</sub> = +0,85, &nbsp; <i>l</i><sub>boş</sub> = −0,40 &nbsp;&nbsp;&nbsp;&nbsp; <i>p</i> = 1 / (1 + e<sup>−<i>L</i></sup>)</div>
<p>Log-odds değerinin sınırlanması hücrelerin doymasını önler; yanlış bir gözlem sonradan düzeltilebilir. Hiç gözlenmeyen hücre ayrı bir maskeyle izlenir ve −1 (bilinmeyen) olarak yayınlanır. Harita <code>/map</code> konusunda <code>nav_msgs/msg/OccupancyGrid</code> tipinde, simülasyon saatiyle 1 Hz yayınlanır; değer, hücrenin doluluk olasılığının yüzdesidir (log-odds sınırları yüzünden 12–97).</p>

<h3>2.4 Kullanılan paketler ve parametreler</h3>
{tablo(['Paket / düğüm', 'Görev'], [
    ['<code>rk6_mapping</code>', 'Robot, dünya, <code>haritalama</code>, <code>harita_kaydet</code>, <code>kesif</code> ve değerlendirme araçları (bu proje için yazıldı)'],
    ['<code>rk6_demo</code>', 'İki soruyu tarayıcıdan başlatan ve robotu ok tuşlarıyla sürdüren demo paneli (bu proje için yazıldı)'],
    ['<code>ros_gz_sim</code>, <code>ros_gz_bridge</code>', 'Gazebo\'yu başlatma; <code>/scan</code>, <code>/odom</code>, <code>/tf</code>, <code>/clock</code>, <code>/cmd_vel</code> köprüsü'],
    ['<code>teleop_twist_keyboard</code>', 'Terminalden elle sürüş'],
    ['<code>rosbag2</code>, <code>rviz2</code>', 'Sürüş kaydı ve canlı görüntüleme']])}
{tablo(['Parametre', 'Değer', 'Anlamı'], [
    ['<code>resolution</code>', '0,05 m', 'hücre boyu'],
    ['<code>width × height</code>', '16 × 12 m', 'harita boyutu (320 × 240 hücre)'],
    ['<code>l_occ</code> / <code>l_free</code>', '+0,85 / −0,40', 'dolu ve boş gözlem artışı (p = 0,70 / 0,40)'],
    ['<code>l_min</code> / <code>l_max</code>', '−2,0 / 3,5', 'log-odds sınırları (p = 0,12 / 0,97)'],
    ['<code>max_range</code>', '10 m', 'daha uzak dönüşler engel sayılmaz'],
    ['<code>beam_step</code>', '1', 'ışın alt örnekleme (1440 ışının hepsi)'],
    ['<code>min_incidence_deg</code>', '10°', 'sıyırma filtresi'],
    ['<code>publish_rate</code>', '1 Hz', '<code>/map</code> yayın hızı']])}

<h3>2.5 Gezinim</h3>
<p><b>Elle sürüş.</b> Robot klavyeyle sürülür: demo panelindeki ok tuşlarıyla ya da terminalde <code>teleop_twist_keyboard</code> ile. Sürüş <code>rosbag2</code> ile kaydedilir; gezinim bitince harita <code>.pgm</code> ve <code>.yaml</code> olarak kaydedilir. {TUR_CUMLE + ' Robot koridoru ve beş odanın hepsini gezdi: 79,7 m yol, ilk hareketten sonuncusuna 318 s simülasyon süresi.' if ELLE else ''} Panelde ek olarak, haritadan seçilen noktaya robotun kendisinin gittiği bir mod vardır; rapordaki sonuçlarda kullanılmamıştır.</p>
<p><b>Otomatik keşif (bonus).</b> <code>kesif</code> düğümü sınır (frontier) tabanlı bir keşif algoritmasıdır. Haritada bilinmeyen hücreye komşu boş hücreleri kümeler, her küme için onu görebilen bir bakış noktası seçer, Dijkstra ile yol planlar ve yolu izler. Robot hedefe vardığı hâlde sınır temizlenmezse küme atılmaz, başka bir bakış noktasından en çok üç kez denenir. Ulaşılabilir sınır kalmayınca keşif kendiliğinden biter.</p>
<p>Keşif bütün binayı 415 s simülasyon süresinde, 99,9 m yol ve 42 hedefle tamamladı. Bakış noktasından yeniden deneme eklenmeden önceki koşuda engel arkalarında 117 boş hücre bilinmeyen kalmıştı; eklendikten sonra 3 hücre kaldı. Bedeli keşif süresinin 337 s'den 415 s'ye uzamasıdır (ayar başına birer koşu).</p>
{sekil('../sonuclar/soru2_kesif_yol.png', 'Otomatik keşifte robotun yolu ve kaydedilen harita.', 66)}

<h3>2.6 Sonuç haritası ve gerçek planla karşılaştırma</h3>
{ELLE_KUTU}
<p>Harita, <code>nav2_map_server</code> ile aynı biçimi yazan <code>harita_kaydet</code> düğümüyle kaydedilir (dolu eşiği 0,65, boş eşiği 0,25) ve gerçek planla hücre hücre karşılaştırılır. Duvar ve engel içleri hiçbir sensörle görülemediği için recall hesabına yalnız boş alana bakan dolu hücreler girer. Bilinen hücrelerin yaklaşık %95'i boş olduğundan doğruluk tek başına yanıltıcıdır; asıl ölçüt dolu hücre IoU değeridir. Kapsama, lazerin görebileceği hücrelerin (boş zemin ile duvar ve engel yüzeyleri) haritada bilinen payıdır; bina dışı ile duvar ve engel içleri bu hesaba girmez.</p>
{t_harita}
{sekil('../sonuclar/soru2_elle_ust_uste.png', f'{TUR}: harita ile gerçek planın üst üste çizimi. Siyah: doğru dolu; beyaz: doğru boş; mor: gerçekte dolu, haritada boş; turuncu: görülebilir ama haritada dolu değil; gri: engel içi.', 82) if ELLE else ''}
{sekil('../sonuclar/soru2_elle_yol.png', f'{TUR}: robotun yolu ve kaydedilen harita.', 66) if ELLE else ''}
{sekil('../sonuclar/soru2_kesif_ust_uste.png', 'Otomatik keşif haritası ile gerçek planın üst üste çizimi. Siyah: doğru dolu; beyaz: doğru boş; mor: gerçekte dolu, haritada boş; turuncu: görülebilir ama haritada dolu değil; gri: engel içi.', 82)}
{f'<p>İki harita birbirine yakındır: dolu IoU {tr(E["dolu_iou"], 3)} ve {tr(K["dolu_iou"], 3)}, kapsama {tr(E["kapsama"], 4)} ve {tr(K["kapsama"], 4)}. İki koşunun da haritasında bina içinde bilinmeyen kalan boş alan yok denecek kadar azdır ({BB}).</p>' if ELLE else ''}
<p>Keşif haritasındaki hatanın çoğu ince yüzey kaybıdır: kaçırılan 296 dolu hücrenin 177'si boş, 119'u bilinmeyen işaretlenmiştir. Çizimde bunlar daha çok koridorun iki yanındaki duvarlarda görülür. Bir hücre toleransla dolu recall {tr(K['dolu_recall'], 3)} değerinden {tr(K['dolu_recall_tol1'], 3)} değerine çıkar. Olası neden, duvarı sıyırarak geçen ışınların yüzey hücresini boşaltmasıdır. Bu doğrudan ölçülmedi, ama parametre karşılaştırması bununla uyumludur: boş gözlem ağırlığı zayıflatılınca recall {tr(P['BOS_ZAYIF']['dolu_recall'], 3)}, menzil 4 m'ye indirilince {tr(P['MENZIL4']['dolu_recall'], 3)} olur (Bölüm 2.7).</p>

<h3>2.7 Parametrelerin harita kalitesine etkisi</h3>
<p>Aynı sürüş kaydı 8 farklı ayarla yeniden haritalandı; böylece farklar yalnız parametreden gelir. {f'İlk tablo {TUR.lower()} kaydından, ikinci tablo otomatik keşif kaydındandır.' if ELLE else 'Tablo otomatik keşif kaydındandır.'}</p>
{f'<p class="tb"><b>{TUR} kaydı</b></p>' + t_param(EP) if ELLE else ''}
<p class="tb"><b>Otomatik keşif kaydı</b></p>
{t_param(P)}
<p>{'Aşağıdaki sayılar otomatik keşif kaydındandır; ' + TUR.lower() + ' kaydında da eğilimler aynıdır: 0,20 m çözünürlük, güçlü boş gözlem ağırlığı ve filtrenin kapatılması IoU değerini düşürür.' if ELLE else ''}</p>
<ul>
<li><b>Çözünürlük.</b> 0,05 m'den 0,20 m'ye geçince dolu IoU {tr(P['R005']['dolu_iou'], 3)} değerinden {tr(P['R020']['dolu_iou'], 3)} değerine düşer: 0,15 m'lik duvarlar ve küçük engeller birkaç hücreye indirgenir. Hücre sayısı 16 kat azalır.</li>
<li><b>Boş gözlem ağırlığı.</b> Güçlü ağırlık (−1,0) duvar hücrelerini siler (recall {tr(P['BOS_GUCLU']['dolu_recall'], 3)}). Zayıf ağırlık (−0,1) recall değerini {tr(P['BOS_ZAYIF']['dolu_recall'], 3)} yapar, ama yanlış dolu hücre {int(P['R005']['yanlis_dolu_hucre'])}'ten {int(P['BOS_ZAYIF']['yanlis_dolu_hucre'])}'a çıkar ve bir hücrenin boş sayılması için daha çok gözlem gerekir. Varsayılan değer ölçümlerden önce seçildiği için sonuçlara bakılarak değiştirilmedi.</li>
<li><b>Işın filtresi.</b> En etkili ayardır: kapatılınca {int(P['FILTRE_YOK']['dis_bolgede_bilinen'])} hücre bina dışında bilinir hâle gelir ve doğruluk {tr(P['FILTRE_YOK']['dogruluk'], 3)} değerine düşer.</li>
<li><b>Menzil ve ışın sayısı.</b> 4 m menzil bu ortamda biraz daha iyi sonuç verir (IoU {tr(P['MENZIL4']['dolu_iou'], 3)}); 360 ışın da 1440 ışına yakın bir harita üretir (IoU {tr(P['ISIN4']['dolu_iou'], 3)}).</li>
</ul>
{param_sekli()}
<p><b>Sınırlar.</b> Haritalama robot pozunun doğru bilindiğini varsayar; poz hatası olan gerçek bir robotta tarama eşleştirme gerekir.</p>

<h3>2.8 Derleme ve çalıştırma</h3>
<p>Çalışma alanı Bölüm 1.8'deki gibi kurulduktan sonra:</p>
<pre><code>cd ~/rt_final_ws
colcon build --symlink-install --packages-up-to rk6_demo     # rk6_mapping'i de derler
source install/setup.bash</code></pre>
<p>Demo paneliyle (tarayıcıda <code>http://127.0.0.1:8765</code>; iki soru da buradan başlatılır):</p>
<pre><code>ros2 run rk6_demo demo_paneli</code></pre>
<p>Terminalden elle sürüş, harita kaydı ve değerlendirme (her terminalde önce <code>source ~/rt_final_ws/install/setup.bash</code>; <code>kayit</code> klasörü önceden var olmamalıdır, yeni turda başka ad verilir):</p>
<pre><code># Terminal 1: Gazebo + haritalama + RViz + sürüş kaydı
ros2 launch rk6_mapping haritalama.launch.py rviz:=true kayit:=$HOME/elle_surus
# Terminal 2: elle sürüş
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.8
# Terminal 3: gezinim bitince haritayı kaydet, sonra Terminal 1'i Ctrl+C ile kapat
ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/harita
ros2 run rk6_mapping harita_degerlendir --harita ~/harita.yaml --cikti ~/soru2 --bag ~/elle_surus
ros2 run rk6_mapping parametre_karsilastir --bag ~/elle_surus --cikti ~/soru2_param</code></pre>
<p>Otomatik keşif (bonus):</p>
<pre><code>ros2 launch rk6_mapping haritalama.launch.py kesif:=true rviz:=true</code></pre>
</body></html>
"""


def main():
    global H
    # sayi ile birimi ayni satirda tut (kod kutulari haric)
    parca = re.split(r'(<pre>.*?</pre>)', H, flags=re.S)
    H = ''.join(p if p.startswith('<pre>') else re.sub(r'(?<=\d) (?=(?:°C|mm|kΩ|LSB|Hz|m|s)\b)', '\u00a0', p) for p in parca)
    if '§' in H:
        raise SystemExit('raporda § isareti var')
    html = os.path.join(BU, 'rapor_final.html')
    with open(html, 'w', encoding='utf-8', newline='\n') as f:
        f.write(H)
    pdf = os.path.join(BU, '4801260209.pdf' if ELLE and TAM else '4801260209_TASLAK.pdf')
    edge = next((p for p in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
                             r'C:\Program Files\Microsoft\Edge\Application\msedge.exe') if os.path.exists(p)), None)
    if not edge:
        raise SystemExit('Microsoft Edge bulunamadi; rapor_final.html dosyasini tarayicidan PDF olarak kaydedin')
    if os.path.exists(pdf):
        os.remove(pdf)
    subprocess.run([edge, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf}', 'file:///' + html.replace('\\', '/').replace(' ', '%20')],
                   timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(pdf):
        raise SystemExit('PDF olusmadi')
    print(('ELLE SURUS VAR: teslim dosyasi ' if TAM else 'ELLE SURUS EKSIK (kapsama < 0.95): taslak ' if ELLE
           else 'ELLE SURUS YOK: taslak ') + pdf, os.path.getsize(pdf) // 1024, 'KB')
    print(f'soru 1: {DOGRU}/{TOPLAM}, sim {SIM:.2f} s, duvar {DUVAR:.2f} s, hata ort {ort(HATA):.4f} en cok {max(HATA):.4f}, '
          f'tasinan {len(TASINAN)}, kod {KOD}, bos hedef {bos["n_gecersiz"]}/{bos["n_gecerli"]}')


if __name__ == '__main__':
    main()
