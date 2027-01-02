"""Pokhara full-valley aerial tour ambience: 30.0 s stereo 48 kHz, ~-14 LUFS.

Ambience only (no music), fixed seed 42, deterministic. Beats follow the camera edit:
0-3.5 s Phewa reveal (lake lap + birds + bell), 3.5-12 s Sarangkot/paragliders/Peace Pagoda/
Pumdikot (wind swell, whoosh at 5.2 s, chime shimmer 8.4 s, deep bell 10.8 s), 12-16.5 s city
market bed, 16.5-21.5 s Seti gorge waterfall roar peaking at 19.2 s, 21.5-26 s faint POX
turboprop hum + bus pass, 26-30 s high serene wind + birds + final chime.
Writes audio/final_audio.wav. Run from any cwd:
    python3 bounce/clips/pokhara/valley/make_audio.py
"""
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
SFX = os.path.join(ENGINE, "assets", "sfx")
SR = 48000
DUR = 30.0
TARGET_LUFS = -14.0
FADE_IN = 0.5
FADE_OUT = 1.5
OUT = os.path.join(HERE, "audio", "final_audio.wav")


def _smooth(x, n):
    """Box-filter x with a window of n samples in O(len(x))."""
    n = max(1, int(n))
    if n == 1:
        return x
    pad = n // 2
    xp = np.concatenate([np.full(pad, x[0]), x, np.full(n - pad - 1, x[-1])])
    c = np.concatenate([[0.0], np.cumsum(xp)])
    return (c[n:n + len(x)] - c[:len(x)]) / n


def _load_wav(path):
    w = wave.open(path)
    sr, ch = w.getframerate(), w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    w.close()
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


def _load_sfx(name):
    """Load assets/sfx/<name>, or None when the file is absent/unreadable."""
    p = os.path.join(SFX, name)
    if not os.path.exists(p):
        return None
    try:
        return _load_wav(p)
    except Exception:
        return None


def _bed(n, x, xf=0.6):
    """Tile mono loop x to n samples with equal-power crossfades (deterministic)."""
    x = np.asarray(x, dtype=np.float32)
    if len(x) == 0:
        return np.zeros(n, dtype=np.float32)
    if len(x) >= n:
        return x[:n].copy()
    xf_n = min(int(xf * SR), len(x) // 4)
    out = np.zeros(n + len(x), dtype=np.float32)
    pos = 0
    idx = 0
    while pos < n:
        seg = x.copy()
        if idx > 0 and xf_n:
            ramp = np.linspace(0.0, 1.0, xf_n, dtype=np.float32)
            seg[:xf_n] *= np.sqrt(ramp)
            out[pos:pos + xf_n] *= np.sqrt(1.0 - ramp)
        out[pos:pos + len(seg)] += seg
        pos += len(x) - xf_n
        idx += 1
    return out[:n]


def _bell(f0, dur, gain, decay=1.5):
    tt = np.arange(int(dur * SR)) / SR
    parts = [(1.0, 1.0, 1.5), (2.02, 0.5, 2.2), (2.76, 0.34, 3.0), (4.10, 0.20, 4.2), (5.43, 0.12, 5.5)]
    x = sum(a * np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * d * decay) for r, a, d in parts)
    x *= (1 - np.exp(-tt * 500))
    return x / (np.abs(x).max() + 1e-9) * gain


def _smoothstep(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def build(out=OUT):
    N = int(DUR * SR)
    rs = np.random.RandomState(42)
    t = np.arange(N) / SR
    buf = np.zeros((2, N), dtype=np.float32)

    def place(x, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= N or i < 0:
            return
        m = min(len(x), N - i)
        l = np.sqrt(0.5 * (1 - pan))
        r = np.sqrt(0.5 * (1 + pan))
        buf[0, i:i + m] += x[:m] * gain * l
        buf[1, i:i + m] += x[:m] * gain * r

    # aerial weight: high over the hills/lakes at head and tail, dipped over city/gorge
    interior = _smoothstep((t - 7.5) / 2.5) * (1.0 - _smoothstep((t - 25.0) / 2.5))
    aerial = 1.0 - interior

    # ---------------- continuous wind bed: brown-ish filtered noise, slow gusts
    gust_env = 0.055 + 0.115 * aerial
    for ch in range(2):
        brown = np.cumsum(rs.randn(N)).astype(np.float32)
        brown -= _smooth(brown, int(0.12 * SR))
        brown = _smooth(brown, 70)
        brown /= (np.abs(brown).max() + 1e-9)
        gust = (0.55 + 0.28 * np.sin(2 * np.pi * 0.09 * t + ch * 1.7 + 0.4)
                + 0.17 * np.sin(2 * np.pi * 0.23 * t + 0.6 * ch))
        buf[ch] += brown * gust * gust_env
        w = _smooth(rs.randn(N), 220) - _smooth(rs.randn(N), 900)
        w /= (np.abs(w).max() + 1e-9)
        buf[ch] += w * (0.5 + 0.5 * gust) * gust_env * 0.35

    # ---------------- faint distant rotor hum (whole clip)
    trem = 0.80 + 0.20 * np.sin(2 * np.pi * 0.18 * t)
    hum = (np.sin(2 * np.pi * 92.0 * t) + 0.3 * np.sin(2 * np.pi * 184.0 * t)) * trem * 0.010
    buf[0] += hum.astype(np.float32)
    buf[1] += hum.astype(np.float32)

    # ---------------- 0-5 s: gentle Phewa lake laps
    lap_env = _smoothstep((t - 0.0) / 0.8) * (1.0 - _smoothstep((t - 4.2) / 1.3))
    for ch in range(2):
        lap = _smooth(rs.randn(N), 1900) - _smooth(rs.randn(N), 5200)
        lap /= (np.abs(lap).max() + 1e-9)
        swash = 0.55 + 0.45 * np.sin(2 * np.pi * 0.42 * t + ch * 1.3)
        buf[ch] += lap * swash * lap_env * 0.06

    # ---------------- 12-16.5 s: city / market below
    street = _load_sfx("amb_street.wav")
    if street is not None:
        lvl = 0.03 + 0.07 * _smoothstep((t - 11.0) / 1.5) * (1.0 - _smoothstep((t - 15.5) / 1.5))
        buf[0] += _bed(N, street) * lvl
        buf[1] += _bed(N, np.roll(street, int(0.011 * SR))) * lvl
    crowd = _load_sfx("amb_basantapur.wav")
    if crowd is not None:
        cenv = _smoothstep((t - 11.5) / 1.5) * (1.0 - _smoothstep((t - 16.0) / 2.0))
        for ch in range(2):
            c = _bed(N, np.roll(crowd, int(0.13 * ch * SR)), xf=0.4)
            buf[ch] += c * (0.015 + 0.14 * cenv)

    # ---------------- 16.5-21.5 s: Seti gorge waterfall / rapids roar peaking 19.2 s
    roar_env = (0.35 * _smoothstep((t - 16.0) / 1.2) * (1.0 - _smoothstep((t - 21.0) / 1.6))
                + 0.65 * np.exp(-((t - 19.2) / 1.15) ** 2))
    for ch in range(2):
        rn = _smooth(rs.randn(N), 26) - _smooth(rs.randn(N), 90)
        rn /= (np.abs(rn).max() + 1e-9)
        flut = 0.82 + 0.18 * np.sin(2 * np.pi * 1.7 * t + ch * 0.9)
        buf[ch] += rn * flut * roar_env * 0.17

    # ---------------- 21.5-26 s: faint POX turboprop hum + bus pass
    prop_env = _smoothstep((t - 21.0) / 2.0) * (1.0 - _smoothstep((t - 25.0) / 2.0))
    prop = (np.sin(2 * np.pi * 78.0 * t) + 0.45 * np.sin(2 * np.pi * 156.0 * t)
            + 0.2 * np.sin(2 * np.pi * 234.0 * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 6.0 * t))
    prop = _smooth(prop.astype(np.float32), 60) * prop_env * 0.035
    buf[0] += prop
    buf[1] += np.roll(prop, int(0.004 * SR))
    bus = _load_sfx("bus_pass.wav")
    if bus is not None:
        place(_smooth(bus, 12), 23.2, 0.055, 0.35)

    # ---------------- sparse birds (shore/tail) + wind swells
    birds = [b for b in (_load_sfx("bird_%d.wav" % k) for k in range(4)) if b is not None]
    if birds:
        def bird_span(t0, t1, step_lo, step_hi, g_lo, g_hi):
            tb = t0
            while tb < t1:
                b = birds[int(rs.randint(0, len(birds)))]
                place(b, tb, rs.uniform(g_lo, g_hi), rs.uniform(-0.75, 0.75))
                tb += rs.uniform(step_lo, step_hi)
        bird_span(0.6, 5.2, 1.4, 2.6, 0.055, 0.090)
        bird_span(26.2, 29.0, 1.6, 2.5, 0.050, 0.085)

    # ---------------- bells / chimes per beat
    place(_bell(523.25, 4.2, 0.20), 0.8, 1.0, -0.30)          # Phewa temple bell
    whoosh = _load_sfx("whoosh_light.wav")
    if whoosh is not None:
        place(whoosh, 5.2, 0.12, -0.25)                       # paraglider pass
    for j in range(4):                                        # Peace Pagoda shimmer
        f = [784.0, 1046.5, 1318.5, 1568.0][j]
        place(_bell(f, rs.uniform(1.2, 1.8), rs.uniform(0.018, 0.032), decay=3.2),
              8.4 + j * rs.uniform(0.28, 0.55), 1.0, rs.uniform(-0.7, 0.7))
    place(_bell(261.63, 4.5, 0.18), 10.8, 1.0, 0.15)          # Pumdikot deep bell
    place(_bell(523.25, 4.0, 0.15), 15.4, 1.0, 0.30)          # Bindhyabasini bell
    place(_bell(1046.5, 3.2, 0.055, decay=2.6), 28.2, 1.0, -0.20)   # soft final chime
    place(_bell(784.0, 3.6, 0.040, decay=2.6), 28.75, 1.0, 0.25)

    # ---------------- master: peak normalise, tanh glue, then ffmpeg loudnorm + limiter + fades
    buf /= (np.abs(buf).max() + 1e-9)
    buf = (np.tanh(buf * 1.3) / np.tanh(1.3) * 0.9).astype(np.float32)

    odir = os.path.dirname(out)
    os.makedirs(odir, exist_ok=True)
    raw = os.path.join(odir, "amb_raw.wav")
    pcm = (np.clip(buf.T, -1, 1) * 32767).astype(np.int16)
    w = wave.open(raw, "w")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
    w.close()

    fade_out_st = DUR - FADE_OUT
    chain = (f"highpass=f=30,loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11,"
             f"afade=t=in:st=0:d={FADE_IN},afade=t=out:st={fade_out_st}:d={FADE_OUT}")
    mid = out + ".loudnorm.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain,
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", mid], check=True)
    os.remove(raw)
    # separate pass at final 48 kHz so the limiter catches inter-sample peaks (<= -1.5 dBTP)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mid, "-af",
                    "alimiter=limit=0.78:level=disabled",
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", out], check=True)
    os.remove(mid)

    # verify loudness; one corrective linear gain if single-pass loudnorm is off by > 0.15 LU
    lufs = measure_loudness(out)
    if abs(lufs - TARGET_LUFS) > 0.15:
        diff = TARGET_LUFS - lufs
        tmp = out + ".tmp.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af",
                        f"volume={diff:.2f}dB,alimiter=limit=0.78:level=disabled",
                        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", tmp], check=True)
        os.replace(tmp, out)
        lufs = measure_loudness(out)

    w = wave.open(out)
    dur = w.getnframes() / w.getframerate()
    sr, ch = w.getframerate(), w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    w.close()
    peak_db = 20.0 * np.log10(float(np.abs(x).max()) + 1e-9)
    print(f"audio -> {out} ({dur:.2f}s {sr}Hz {ch}ch, peak {peak_db:.2f} dBFS, {lufs:.2f} LUFS)")
    return out


def measure_loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise RuntimeError("could not parse loudness from ffmpeg:\n" + r.stderr[-600:])
    return float(json.loads(m.group(0))["input_i"])


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else OUT)
