#!/usr/bin/env python3
"""mix_audio: compose_video'nun yazdigi ses isaretlerinden (~/rk6_video/cues.json) videonun ses izini
uretir (~/rk6_video/rk6_audio.wav, 48 kHz, 16 bit, stereo). Sesler numpy ile sentezlenir; indirilen
ya da lisansli dosya yok. Tek tek efektler de ~/rk6_video/sfx/ altina yazilir.

Sesler (olay -> ses):
  dokun          parmak kupe degdi: notr kisa tik
  karar (kademe) kademeye gore ton: cok soguk/soguk tiz, ilik orta, sicak tok
  reddet, uyari  cok soguk / cok sicak: cift uyari bipi (uyari: /thermal/warning ani)
  birak          kup bolgeye birakildi: yumusak yerlestirme sesi
  adim           okuma zinciri aciklamasinda yeni adim: hafif arayuz tiki
  sonuc          sonuc karti: kisa kapanis akoru (do-mi-sol)

Kullanim: python3 -m rk6_thermal.mix_audio [--out ~/rk6_video]
Sonra:    ffmpeg -i rk6_final_demo_sessiz.mp4 -i rk6_audio.wav -map 0:v -map 1:a -c:v copy -c:a aac ...
"""
import argparse
import json
import os
import wave

import numpy as np

SR = 48000
# kademe 0..4: cok soguk, soguk, ilik, sicak, cok sicak
LEVEL_HZ = [1320.0, 1046.5, 784.0, 587.3, 440.0]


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


def sfx_dokun():
    rng = np.random.default_rng(7)
    n = int(SR * 0.05)
    click = rng.standard_normal(n) * _env(n, 0.0005, 0.004)
    return 0.35 * (0.6 * click + tone(1800, 0.05, 0.012, (1.0,)))


def sfx_karar(level):
    return 0.40 * tone(LEVEL_HZ[level], 0.22, 0.07)


def sfx_reddet(level):
    hz = 1320.0 if level == 0 else 660.0
    beep = tone(hz, 0.11, 0.2, (1.0, 0.0, 0.3, 0.0, 0.15), attack=0.003)
    beep *= np.minimum(1, (len(beep) - np.arange(len(beep))) / (SR * 0.01))   # sonu yumusak
    gap = np.zeros(int(SR * 0.07))
    return 0.45 * np.concatenate([beep, gap, beep])


def sfx_birak():
    t = _t(0.16)
    f = 160 * np.exp(-t / 0.08) + 70                  # perdesi duserek "tok" yerlesme
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.002, 0.05)
    rng = np.random.default_rng(3)
    s += 0.15 * rng.standard_normal(len(t)) * _env(len(t), 0.001, 0.01)
    return 0.55 * s


def sfx_adim():
    return 0.20 * tone(2400, 0.03, 0.008, (1.0,), attack=0.001)


def sfx_sonuc():
    out = np.zeros(int(SR * 1.3))
    for k, hz in enumerate((523.25, 659.25, 783.99)):
        s = tone(hz, 1.0, 0.35, (1.0, 0.2, 0.05), attack=0.01)
        i = int(SR * 0.09 * k)
        out[i:i + len(s)] += 0.28 * s
    return out


def make(cue):
    k = cue['kind']
    if k == 'dokun':
        return sfx_dokun()
    if k == 'karar':
        return sfx_karar(cue['level'])
    if k in ('reddet', 'uyari'):        # uyari: /thermal/warning yayinlandigi an (Soru 1 videosu)
        return sfx_reddet(cue['level'])
    if k == 'birak':
        return sfx_birak()
    if k == 'adim':
        return sfx_adim()
    if k == 'sonuc':
        return sfx_sonuc()
    return None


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
    ap.add_argument('--out', default='~/rk6_video')
    args, _ = ap.parse_known_args()
    out = os.path.expanduser(args.out)
    with open(os.path.join(out, 'cues.json'), encoding='utf-8') as f:
        data = json.load(f)
    track = np.zeros(int(SR * data['duration']) + SR)
    for c in data['cues']:
        s = make(c)
        if s is None:
            continue
        i = int(SR * c['t'])
        j = min(len(track), i + len(s))
        track[i:j] += s[:j - i]
    track = track[:int(SR * data['duration'])]
    peak = float(np.max(np.abs(track))) if len(track) else 0.0
    lim = 10 ** (-3 / 20)                               # tepe -3 dBFS
    if peak > lim:
        track *= lim / peak
    write_wav(os.path.join(out, 'rk6_audio.wav'), track)
    # tek tek efektler (kutuphane icin)
    sdir = os.path.join(out, 'sfx')
    os.makedirs(sdir, exist_ok=True)
    singles = {'dokunma-tik': sfx_dokun(), 'adim-tik': sfx_adim(), 'birakma-tok': sfx_birak(),
               'kapanis-akor': sfx_sonuc(), 'uyari-cift-bip-soguk': sfx_reddet(0),
               'uyari-cift-bip-sicak': sfx_reddet(4)}
    for lv, name in enumerate(['cok-soguk', 'soguk', 'ilik', 'sicak', 'cok-sicak']):
        singles[f'kademe-ton-{name}'] = sfx_karar(lv)
    for name, s in singles.items():
        write_wav(os.path.join(sdir, f'{name}.wav'), s)
    kinds = {}
    for c in data['cues']:
        kinds[c['kind']] = kinds.get(c['kind'], 0) + 1
    print(f'{len(data["cues"])} isaret {kinds}; tepe {20 * np.log10(max(peak, 1e-9)):.1f} dBFS '
          f'(sinir -3); {data["duration"]:.1f} s -> {out}/rk6_audio.wav; {len(singles)} efekt -> {sdir}')


if __name__ == '__main__':
    main()
