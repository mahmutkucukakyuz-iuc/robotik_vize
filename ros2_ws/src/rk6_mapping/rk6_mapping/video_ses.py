#!/usr/bin/env python3
"""video_ses: video_kurgu'nun yazdigi ses isaretlerinden (cues.json) Soru 2 videosunun ses izini
uretir (soru2_ses.wav, 48 kHz, 16 bit, stereo). Sesler numpy ile sentezlenir; indirilen ya da
lisansli dosya, muzik yok. Tek tek efektler sfx/ altina da yazilir.

Isaret -> ses:
  lazer_bas..lazer_son  kesif boyunca lazer taramasi hissi: cok kisik, 10 Hz'de nabiz atan suzulmus gurultu
  hedef                 kesif hedefine ulasildi: kisa, yumusak tik
  kayit                 harita kaydedildi: iki notali yukselen "kaydet" sesi
  adim                  algoritma adimi / kart gecisi: hafif arayuz tiki
  sonuc                 sonuc karti: do-mi-sol kapanis akoru (uzun sonumlu; kartin suresine gore 7-12 s)
  acilis                acilis karti: cok kisik, yavas yukselen tek giris tonu (196 Hz + harmonik; muzik degil);
                        acilis karti boyunca surer ('gri' isaretine kadar, en az 3 s, en cok 14 s)
  gri                   harita griye donerken: kisik, asagi kayan tek ton

Kullanim: ros2 run rk6_mapping video_ses [--out ~/rk6_q2_video]
"""
import argparse
import json
import os
import wave

import numpy as np

SR = 48000


def _t(dur):
    return np.arange(int(SR * dur)) / SR


def _env(n, attack=0.004, decay=0.08):
    t = np.arange(n) / SR
    a = np.clip(t / attack, 0, 1) if attack > 0 else np.ones(n)
    return a * np.exp(-t / decay)


def tone(hz, dur, decay, harm=(1.0, 0.25, 0.08), attack=0.004):
    t = _t(dur)
    s = sum(a * np.sin(2 * np.pi * hz * (k + 1) * t) for k, a in enumerate(harm))
    return s * _env(len(t), attack, decay)


def bandpass(x, lo, hi):
    """FFT ile bant gecirici (yumusak kenarli)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    g = np.clip((f - lo * 0.7) / (lo * 0.3), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    return np.fft.irfft(X * g, len(x))

def sfx_lazer(dur, seed=11):
    """Kisik tarama dokusu: bant sinirli gurultu, 10 Hz'de hafif nabiz (gpu_lidar 10 Hz)."""
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    w = rng.standard_normal(n)
    b = bandpass(w, 1500.0, 6000.0)
    t = np.arange(n) / SR
    puls = 0.55 + 0.45 * np.exp(-((t * 10.0) % 1.0) / 0.18)
    fade = np.minimum(1, np.minimum(t / 0.6, (dur - t) / 0.6))
    s = b * puls * np.clip(fade, 0, 1)
    s /= max(np.max(np.abs(s)), 1e-9)
    return 0.035 * s                                   # yaklasik -29 dBFS tepe


def sfx_hedef():
    rng = np.random.default_rng(5)
    n = int(SR * 0.06)
    click = rng.standard_normal(n) * _env(n, 0.0005, 0.003)
    return 0.22 * (0.4 * click + tone(1568, 0.06, 0.015, (1.0, 0.15)))


def sfx_kayit():
    a = tone(880, 0.16, 0.08, (1.0, 0.2))
    b = tone(1318.5, 0.3, 0.14, (1.0, 0.2))
    out = np.zeros(int(SR * 0.5))
    out[:len(a)] += a
    i = int(SR * 0.11)
    out[i:i + len(b)] += b
    return 0.38 * out


def sfx_adim():
    return 0.20 * tone(2400, 0.03, 0.008, (1.0,), attack=0.001)


def sfx_sonuc(dur=7.0):
    """Kapanis akoru; dur uzadikca sonum zaman sabiti ayni oranda uzar (7 s icin 1,9 s)."""
    out = np.zeros(int(SR * (dur + 0.4)))
    for k, hz in enumerate((523.25, 659.25, 783.99)):
        s = tone(hz, dur, 1.9 * dur / 7.0, (1.0, 0.2, 0.05), attack=0.01)
        s *= np.clip((dur - _t(dur)) / 1.0, 0, 1)          # sonda tiksiz kapanis
        i = int(SR * 0.09 * k)
        out[i:i + len(s)] += 0.22 * s
    return out


def sfx_acilis(dur=3.0):
    """Acilis karti icin cok kisik giris tonu: 196 Hz + 2. harmonik, yavas atak, yumusak sonus."""
    t = _t(dur)
    s = np.sin(2 * np.pi * 196.0 * t) + 0.25 * np.sin(2 * np.pi * 392.0 * t)
    env = np.clip(t / 0.9, 0, 1) * np.clip((dur - t) / 1.2, 0, 1)
    return 0.045 * s * env


def sfx_gri(dur=0.6):
    """Harita griye donerken: 660 -> 330 Hz asagi kayan kisik ton."""
    t = _t(dur)
    f = 660.0 * (0.5 ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.clip(t / 0.03, 0, 1) * np.exp(-t / 0.25)
    return 0.09 * (np.sin(ph) + 0.2 * np.sin(2 * ph)) * env


def write_wav(path, mono):
    pcm = (np.clip(mono, -1, 1) * 32767).astype('<i2')
    st = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='~/rk6_q2_video')
    args, _ = ap.parse_known_args()
    out = os.path.expanduser(args.out)
    with open(os.path.join(out, 'cues.json'), encoding='utf-8') as f:
        data = json.load(f)
    track = np.zeros(int(SR * data['duration']) + 2 * SR)
    cues = data['cues']
    t_l0 = next((c['t'] for c in cues if c['kind'] == 'lazer_bas'), None)
    t_l1 = next((c['t'] for c in cues if c['kind'] == 'lazer_son'), None)
    if t_l0 is not None and t_l1 is not None and t_l1 > t_l0:
        s = sfx_lazer(t_l1 - t_l0)
        i = int(SR * t_l0)
        track[i:i + len(s)] += s[:len(track) - i]
    # kart sureleri okunacak metne gore degisir: acilis tonu ve kapanis akoru kartin suresine uyar
    t_ac = next((c['t'] for c in cues if c['kind'] == 'acilis'), None)
    t_gri = next((c['t'] for c in cues if c['kind'] == 'gri'), None)
    t_son = next((c['t'] for c in cues if c['kind'] == 'sonuc'), None)
    d_ac = float(np.clip(t_gri - t_ac, 3.0, 14.0)) if t_ac is not None and t_gri is not None else 3.0
    d_son = float(np.clip(data['duration'] - t_son - 0.5, 7.0, 12.0)) if t_son is not None else 7.0
    make = {'hedef': sfx_hedef, 'kayit': sfx_kayit, 'adim': sfx_adim, 'sonuc': lambda: sfx_sonuc(d_son),
            'acilis': lambda: sfx_acilis(d_ac), 'gri': sfx_gri}
    for c in cues:
        fn = make.get(c['kind'])
        if fn is None:
            continue
        s = fn()
        i = int(SR * c['t'])
        j = min(len(track), i + len(s))
        track[i:j] += s[:j - i]
    track = track[:int(SR * data['duration'])]
    peak = float(np.max(np.abs(track))) if len(track) else 0.0
    lim = 10 ** (-3 / 20)                               # tepe -3 dBFS
    if peak > lim:
        track *= lim / peak
    write_wav(os.path.join(out, 'soru2_ses.wav'), track)
    sdir = os.path.join(out, 'sfx')
    os.makedirs(sdir, exist_ok=True)
    singles = {'lazer-tarama-doku-4s': sfx_lazer(4.0), 'hedef-tik': sfx_hedef(), 'harita-kayit': sfx_kayit(),
               'adim-tik': sfx_adim(), 'kapanis-akor': sfx_sonuc(), 'acilis-giris': sfx_acilis(),
               'gri-gecis': sfx_gri()}
    for name, s in singles.items():
        write_wav(os.path.join(sdir, f'{name}.wav'), s)
    kinds = {}
    for c in cues:
        kinds[c['kind']] = kinds.get(c['kind'], 0) + 1
    print(f'{len(cues)} isaret {kinds}; tepe {20 * np.log10(max(peak, 1e-9)):.1f} dBFS (sinir -3); '
          f'{data["duration"]:.1f} s -> {out}/soru2_ses.wav; {len(singles)} efekt -> {sdir}; '
          f'acilis tonu {d_ac:.1f} s, kapanis akoru {d_son:.1f} s')


if __name__ == '__main__':
    main()
