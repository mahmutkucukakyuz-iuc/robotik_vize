#!/usr/bin/env python3
"""Soru 1 degerlendirmesi: senaryoyu farkli yerlesimlerle OTOMATIK calistirir ve ozetler.

Her yerlesim icin bir kosu:
  ros2 launch rk6_thermal thermal_demo.launch.py layout:=<yerlesim> gui:=false show_camera:=false \
      exit_on_done:=true results_dir:=<out> run_id:=<n> noise_seed:=<kosu no>
thermal_pick bitince launch kendiliginden kapanir; kosu zaman asimina ugrarsa yalniz BU kosunun
surec grubu (setsid) durdurulur. Her kosu <out>/soru1_kosu_<n>.csv/.md/.json yazar; sonunda
<out>/soru1_ozet.md ve soru1_ozet.csv (dogru siniflandirma orani, gorev suresi, alma/birakma
hatalari, karisiklik matrisi) uretilir.

  ros2 run rk6_thermal soru1_degerlendir --out ~/rk6_results/soru1           # yerlesim_1..5
  ros2 run rk6_thermal soru1_degerlendir --layouts yerlesim_2 --runs 2       # yalniz 2. kosu
  ros2 run rk6_thermal soru1_ozet --out <dizin>                              # yalniz ozet
Izolasyon icin ROS_DOMAIN_ID / GZ_PARTITION ortam degiskenleri oldugu gibi aktarilir.
"""
import argparse
import csv
import glob
import json
import os
import signal
import subprocess
import time

from rk6_thermal.layout import LEVELS_DEFAULT


def run_one(layout, run_id, out, log_dir, timeout, extra, noise_seed=0):
    cmd = ['ros2', 'launch', 'rk6_thermal', 'thermal_demo.launch.py', f'layout:={layout}', 'gui:=false',
           'show_camera:=false', 'exit_on_done:=true', f'results_dir:={out}', f'run_id:={run_id}',
           f'noise_seed:={noise_seed}'] + extra
    log = os.path.join(log_dir, f'soru1_kosu_{run_id}.log')
    print(f'[kosu {run_id}] {layout}: {" ".join(cmd)}\n  log: {log}', flush=True)
    t0 = time.monotonic()
    with open(log, 'w', encoding='utf-8') as f:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=timeout)
            status = 'bitti' if rc == 0 else f'cikis {rc}'
        except subprocess.TimeoutExpired:
            status = 'ZAMAN ASIMI'
            os.killpg(proc.pid, signal.SIGINT)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
    # bu kosunun surec grubunda kalan her sey (gz sunucusu, kopruler) kapatilir
    for sig in (signal.SIGINT, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            break
        time.sleep(5)
    wall = time.monotonic() - t0
    res = os.path.join(out, f'soru1_kosu_{run_id}.json')
    ok = os.path.isfile(res)
    logs = log_counts(log)
    print(f'[kosu {run_id}] {status}, {wall:.0f} s, sonuc dosyasi {"var" if ok else "YOK"}; log: {logs}',
          flush=True)
    meta = {'run_id': run_id, 'layout': layout, 'launch_durumu': status, 'launch_duvar_s': round(wall, 1),
            'sonuc': res if ok else None, **logs}
    if ok:          # log sayimlarini kosu sonucuna da yaz (ozet yeniden uretildiginde kaybolmasin)
        with open(res, encoding='utf-8') as f:
            d = json.load(f)
        d['log'] = dict(logs, launch_durumu=status, launch_duvar_s=round(wall, 1))
        with open(res, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    return meta


def log_counts(log):
    """Kosu logunda: eklem hiz siniri asimi (ros2_control 'out of limits'), Traceback (kapanista
    Python'un 'Exception ignored' diye yuttugu ve cikis kodunu etkilemeyenler ayri sayilir),
    rk6_thermal node'larinin hatali cikisi ('process has died') ve diger sureclerin (gz sim,
    ros_gz_bridge) kapanistaki hatali cikislari."""
    c = {'limit_asimi': 0, 'traceback': 0, 'yutulan_kapanis_istisnasi': 0, 'rk6_surec_hatasi': 0,
         'diger_surec_hatasi': 0}
    prev = ''
    try:
        with open(log, encoding='utf-8', errors='replace') as f:
            for line in f:
                c['limit_asimi'] += 'out of limits' in line
                if 'Traceback' in line:
                    if 'Exception ignored' in prev:
                        c['yutulan_kapanis_istisnasi'] += 1
                    else:
                        c['traceback'] += 1
                if 'process has died' in line:
                    key = 'rk6_surec_hatasi' if 'lib/rk6_thermal' in line else 'diger_surec_hatasi'
                    c[key] += 1
                prev = line
    except OSError:
        pass
    return c


EDGES = [0.0, 15.0, 30.0, 50.0]


def reaction_durations(gecisler):
    """Gecis kaydindan her TEPKI_* durumunda kalinan sure [s, sim] (sirayla)."""
    out = []
    for (t0, _, _, yeni), (t1, d1, _, _) in zip(gecisler, gecisler[1:]):
        if yeni.startswith('TEPKI_') and d1 == yeni:
            out.append((yeni, round(t1 - t0, 2)))
    return out


def summarize(out, runs_meta=None, title='Soru 1 degerlendirme ozeti', prefix='soru1_ozet'):
    files = sorted(glob.glob(os.path.join(out, 'soru1_kosu_*.json')),
                   key=lambda p: (len(p), p))
    rows, objs = [], []
    meta = {str(m['run_id']): m for m in (runs_meta or [])}
    for p in files:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        s = d['ozet']
        if s.get('survey_only'):
            continue
        lg = d.get('log') or meta.get(str(s['run_id']), {})
        s['launch'] = lg.get('launch_durumu', '-')
        for k in ('limit_asimi', 'traceback', 'yutulan_kapanis_istisnasi', 'rk6_surec_hatasi',
                  'diger_surec_hatasi'):
            s[k] = lg.get(k, '-')
        s.setdefault('kup_sayisi', s['nesne_sayisi'])
        s.setdefault('kup_dogru', s['dogru'])
        rows.append(s)
        tep = iter(reaction_durations(d.get('gecisler', [])))
        for o in d['nesneler']:
            o = dict(o, run_id=s['run_id'])
            if o.get('tepki') and o.get('tepki') not in ('atla',):
                nxt = next(tep, None)
                if nxt:
                    o['tepki_durumu'], o['tepki_sure_s'] = nxt
            objs.append(o)
    if not rows:
        print('ozetlenecek kosu yok')
        return None
    n_tot = sum(r['nesne_sayisi'] for r in rows)
    ok_tot = sum(r['dogru'] for r in rows)
    sims = [r['sure_sim_s'] for r in rows if r.get('sure_sim_s')]
    walls = [r['sure_duvar_s'] for r in rows if r.get('sure_duvar_s')]

    def mean(v):
        return sum(v) / len(v) if v else float('nan')

    with open(os.path.join(out, prefix + '.csv'), 'w', newline='', encoding='utf-8') as f:
        cols = ['run_id', 'yerlesim', 'nesne_sayisi', 'dogru', 'dogru_orani', 'kup_sayisi', 'kup_dogru',
                'bos_hedef_sayisi', 'gecersiz_tespit', 'sure_sim_s', 'sure_duvar_s', 'alma_hata',
                'birakma_hata', 'gecersiz_olcum', 'hareket_hatasi', 'limit_asimi', 'traceback',
                'rk6_surec_hatasi', 'diger_surec_hatasi', 'yutulan_kapanis_istisnasi', 'tamamlandi',
                'ortam_olculen_C', 'kod_ozeti', 'tarih']
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    kods = sorted({str(r.get('kod_ozeti', '-')) for r in rows})
    tarih = sorted(str(r.get('tarih', '-')) for r in rows)
    L = [f'# {title}', '',
         f'Kosu sayisi: {len(rows)}; toplam nesne: {n_tot}; dogru siniflandirilan: {ok_tot} '
         f'(**{100 * ok_tot / n_tot:.1f} %**).',
         f'Kod ozeti (rk6_thermal/*.py sha256, ilk 12): {", ".join(kods)}; kosu tarihleri '
         f'{tarih[0]} .. {tarih[-1]}.',
         f'Ortalama gorev suresi: simulasyon {mean(sims):.1f} s, duvar saati {mean(walls):.1f} s '
         f'(nesne basina simulasyon {mean(sims) / (n_tot / len(rows)):.1f} s).', '',
         '| Kosu | Yerlesim | Nesne | Dogru | Oran | Kup dogru | Gecersiz tespit | Sure sim [s] | '
         'Sure duvar [s] | Alma hatasi | Birakma hatasi | Gecersiz olcum | Hareket hatasi | '
         'Hiz siniri asimi (log) | Traceback (log) | rk6 node hatali cikis (log) | Tamamlandi |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']

    def tot(k):
        v = [r.get(k) for r in rows if isinstance(r.get(k), int)]
        return sum(v) if v else '-'
    for r in rows:
        bos = f"{r.get('gecersiz_tespit')}/{r.get('bos_hedef_sayisi')}" if r.get('bos_hedef_sayisi') else '-'
        L.append(f"| {r['run_id']} | {r['yerlesim']} | {r['nesne_sayisi']} | {r['dogru']} | "
                 f"{100 * r['dogru_orani']:.1f} % | {r['kup_dogru']}/{r['kup_sayisi']} | {bos} | "
                 f"{r['sure_sim_s']} | {r['sure_duvar_s']} | {r['alma_hata']} | "
                 f"{r['birakma_hata']} | {r['gecersiz_olcum']} | {r['hareket_hatasi']} | {r['limit_asimi']} | "
                 f"{r['traceback']} | {r['rk6_surec_hatasi']} | {'evet' if r['tamamlandi'] else 'HAYIR'} |")
    L.append(f"| **Toplam** | | {n_tot} | {ok_tot} | {100 * ok_tot / n_tot:.1f} % | {tot('kup_dogru')}/"
             f"{tot('kup_sayisi')} | | ort. {mean(sims):.1f} | ort. {mean(walls):.1f} | {tot('alma_hata')} | "
             f"{tot('birakma_hata')} | {tot('gecersiz_olcum')} | {tot('hareket_hatasi')} | "
             f"{tot('limit_asimi')} | {tot('traceback')} | {tot('rk6_surec_hatasi')} | |")
    L += ['', f"Log notu: kapanista Python'un yuttugu (cikis kodunu etkilemeyen) istisna "
              f"{tot('yutulan_kapanis_istisnasi')}, gz sim / ros_gz_bridge'in kapanista hatali cikisi "
              f"{tot('diger_surec_hatasi')} (launch kapatirken; sonuclar daha once yazilir)."]

    # yerlesimlerin sicakliklari ve en yakin esige uzaklik
    L += ['', '## Yerlesimlerdeki sicakliklar ve en yakin esige uzaklik', '',
          f'Esikler {EDGES} C. Uzaklik = |T_nesne - en yakin esik|; kucuk uzaklik zor siniflama demektir.', '',
          '| Kosu | Yerlesim | Sicakliklar [C] | En yakin esige min uzaklik [C] (nesne) |', '|---|---|---|---|']
    for r in rows:
        mine = [o for o in objs if o['run_id'] == r['run_id'] and isinstance(o.get('gercek_C'), (int, float))
                and o.get('gercek_sinif') != 'gecersiz']
        if not mine:
            continue
        dist = [(min(abs(o['gercek_C'] - e) for e in EDGES), o) for o in mine]
        dmin, omin = min(dist, key=lambda x: x[0])
        temps = ', '.join(f"{o['gercek_C']:g}" for o in sorted(mine, key=lambda o: o['gercek_C']))
        L.append(f"| {r['run_id']} | {r['yerlesim']} | {temps} | {dmin:.1f} ({omin['nesne']}) |")

    # karisiklik matrisi (gercek sinif -> karar)
    cls = LEVELS_DEFAULT + ['gecersiz', '-']
    m = {(a, b): 0 for a in LEVELS_DEFAULT for b in cls}
    for o in objs:
        m[(o.get('gercek_sinif'), o.get('karar_sinif', '-'))] = m.get(
            (o.get('gercek_sinif'), o.get('karar_sinif', '-')), 0) + 1
    used = [b for b in cls if any(m.get((a, b), 0) for a in LEVELS_DEFAULT)]
    L += ['', '## Karisiklik matrisi (satir: gercek sinif, sutun: karar)', '',
          '| Gercek \\ Karar | ' + ' | '.join(used) + ' |', '|---|' + '---|' * len(used)]
    for a in LEVELS_DEFAULT:
        L.append(f'| {a} | ' + ' | '.join(str(m.get((a, b), 0)) for b in used) + ' |')

    # sinif bazinda olculen temas okumasi
    L += ['', '## Sinif bazinda temas okumasi (tum kosular)', '',
          '| Nesne sicakligi [C] | Sinif | n | Ortalama okuma [C] | Min | Max | Ortalama oturma [s] |',
          '|---|---|---|---|---|---|---|']
    by_t = {}
    for o in objs:
        if isinstance(o.get('temas_C'), (int, float)):
            by_t.setdefault((o['gercek_C'], o['gercek_sinif']), []).append(o)
    L[-2] = ('| Nesne sicakligi [C] | Sinif | n | Ham okuma ort. [C] | Tahmin ort. [C] | Tahmin hatasi '
             'min..max [C] | Ortalama oturma [s] | Uzatilmis olcum (2 s) |')
    L[-1] = '|---|---|---|---|---|---|---|---|'
    for (t, c), lst in sorted(by_t.items()):
        vals = [o['temas_C'] for o in lst]
        est = [o['tahmin_C'] for o in lst if isinstance(o.get('tahmin_C'), (int, float))]
        err = [e - t for e in est]
        st = [o['oturma_s'] for o in lst if isinstance(o.get('oturma_s'), (int, float))]
        ext = sum(1 for o in lst if (o.get('karar_pencere_s') or 0) > 0.6)
        L.append(f'| {t:g} | {c} | {len(lst)} | {mean(vals):.2f} | '
                 + (f'{mean(est):.2f} | {min(err):+.2f}..{max(err):+.2f}' if est else '- | -')
                 + f' | {mean(st):.2f} | {ext} |')
    allerr = [o['tahmin_C'] - o['gercek_C'] for o in objs if isinstance(o.get('tahmin_C'), (int, float))]
    if allerr:
        L += ['', f'Tum nesnelerde tahmin hatasi (tahmin - gercek): ortalama {mean(allerr):+.3f} C, '
                  f'mutlak en fazla {max(abs(e) for e in allerr):.3f} C (n = {len(allerr)}).']
    # tasima / reddetme dogrulugu (Gazebo'dan okunan son konumlar)
    perr = [o['konum_hata_mm'] for o in objs if isinstance(o.get('konum_hata_mm'), (int, float))]
    stay = [o['yer_degisimi_mm'] for o in objs if isinstance(o.get('yer_degisimi_mm'), (int, float))]
    L += ['', '## Tasima ve reddetme (Gazebo\'daki son konumlar)', '']
    if perr:
        L.append(f'- Tasinan {len(perr)} kup: hedef yuvaya uzaklik ortalama {mean(perr):.1f} mm, en fazla '
                 f'{max(perr):.1f} mm (basari esigi 20 mm).')
    if stay:
        L.append(f'- Reddedilen (uyari) {len(stay)} kup: yerinden kayma ortalama {mean(stay):.1f} mm, en fazla '
                 f'{max(stay):.1f} mm.')
    by_cls = {}
    for o in objs:
        if isinstance(o.get('sure_sim_s'), (int, float)):
            by_cls.setdefault(o.get('karar_sinif'), []).append(o['sure_sim_s'])
    tep = {}
    for o in objs:
        if isinstance(o.get('tepki_sure_s'), (int, float)):
            tep.setdefault(o.get('karar_sinif'), []).append(o['tepki_sure_s'])
    if by_cls:
        L += ['', '| Karar | n | Nesne basina ortalama sure (sim) [s] | Tepki durumunda ortalama sure (sim) [s] |',
              '|---|---|---|---|']
        for c in LEVELS_DEFAULT + ['gecersiz', '-']:
            if c in by_cls:
                tp = f'{mean(tep[c]):.1f} (min {min(tep[c]):.1f}, max {max(tep[c]):.1f})' if c in tep else '-'
                L.append(f'| {c} | {len(by_cls[c])} | {mean(by_cls[c]):.1f} | {tp} |')
    wrong = [o for o in objs if not o.get('dogru')]
    L += ['', '## Yanlis / basarisiz nesneler', '']
    if wrong:
        for o in wrong:
            L.append(f"- kosu {o['run_id']}, {o['nesne']} ({o['gercek_C']} C, {o['gercek_sinif']}): karar "
                     f"{o.get('karar_sinif')}, ham okuma {o.get('temas_C')}, tahmin {o.get('tahmin_C')}, "
                     f"sonuc: {o.get('sonuc')}")
    else:
        L.append('- yok')
    path = os.path.join(out, prefix + '.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print('\n'.join(L))
    print(f'\nOzet: {path}')
    return path


def main():
    ap = argparse.ArgumentParser(description='Soru 1: 5 yerlesimle otomatik kosu + ozet')
    ap.add_argument('--layouts', nargs='+', default=[f'yerlesim_{i}' for i in range(1, 6)])
    ap.add_argument('--runs', nargs='+', default=None, help='kosu numaralari (varsayilan 1..N)')
    ap.add_argument('--out', default='~/rk6_results/soru1')
    ap.add_argument('--log-dir', default='~/rk6_results/soru1_log')
    ap.add_argument('--timeout', type=float, default=1500.0, help='kosu basina en fazla [s]')
    ap.add_argument('--extra', nargs='*', default=[], help='ek launch argumanlari (orn. sensor_source:=gazebo)')
    ap.add_argument('--title', default='Soru 1 degerlendirme ozeti')
    ap.add_argument('--prefix', default='soru1_ozet', help='ozet dosyasi adi (uzantisiz)')
    ap.add_argument('--noise-seeds', nargs='+', type=int, default=None,
                    help='kosu basina gurultu tohumu (varsayilan: kosu numarasi, sayi degilse sira no)')
    a = ap.parse_args()
    out = os.path.expanduser(a.out)
    log_dir = os.path.expanduser(a.log_dir)
    os.makedirs(out, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)
    ids = a.runs or [str(i) for i in range(1, len(a.layouts) + 1)]
    meta = []
    for k, (lay, rid) in enumerate(zip(a.layouts, ids), start=1):
        seed = int(rid) if str(rid).isdigit() else k        # gurultu tohumu = kosu numarasi
        if a.noise_seeds:
            seed = a.noise_seeds[k - 1]
        meta.append(run_one(lay, rid, out, log_dir, a.timeout, a.extra, noise_seed=seed))
        time.sleep(5)
    with open(os.path.join(log_dir, 'kosular.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    summarize(out, meta, a.title, a.prefix)


def summarize_main():
    ap = argparse.ArgumentParser(description='Soru 1 kosu sonuclarini ozetle')
    ap.add_argument('--out', default='~/rk6_results/soru1')
    ap.add_argument('--title', default='Soru 1 degerlendirme ozeti')
    ap.add_argument('--prefix', default='soru1_ozet')
    a = ap.parse_args()
    summarize(os.path.expanduser(a.out), title=a.title, prefix=a.prefix)


if __name__ == '__main__':
    main()
