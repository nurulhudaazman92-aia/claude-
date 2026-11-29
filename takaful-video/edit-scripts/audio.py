"""Builds the final audio: cut + cleaned voice, synthesized music bed (ducked), synthesized SFX."""
import subprocess, numpy as np, wave, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from timeline import *

SR = 48000
rng = np.random.default_rng(7)
OUT = os.path.join(HERE, "build"); os.makedirs(OUT, exist_ok=True)

def read_src_audio():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-af",
                          "highpass=f=80,lowpass=f=14000,afftdn=nf=-30,"
                          "equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=250:t=q:w=1:g=-2,"
                          "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=3",
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def cut_voice(a):
    parts = []
    f = int(0.008 * SR)
    ramp = np.linspace(0, 1, f)
    for s, e in KEEP:
        seg = a[int(s * SR):int(e * SR)].copy()
        seg[:f] *= ramp; seg[-f:] *= ramp[::-1]
        parts.append(seg)
    return np.concatenate(parts)

def env(n, a=0.002, d=0.3, curve=4.0):
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    return att * np.exp(-curve * np.maximum(t - a, 0) / d)

def bandnoise(n, lo, hi):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(X, n)

def sweep_noise(dur, f0, f1, q=0.35):
    """Noise through a moving band — a 'whoosh'."""
    n = int(dur * SR); x = rng.standard_normal(n)
    out = np.zeros(n); blk = 1024
    for i in range(0, n, blk):
        p = i / n
        fc = f0 * (f1 / f0) ** p
        seg = x[i:i + blk]
        X = np.fft.rfft(seg, blk); fr = np.fft.rfftfreq(blk, 1 / SR)
        X *= np.exp(-((np.log(fr + 1) - np.log(fc)) ** 2) / (2 * q ** 2))
        out[i:i + blk] = np.fft.irfft(X, blk)[:len(seg)]
    t = np.linspace(0, 1, n)
    return out * np.sin(np.pi * t) ** 1.5

def norm(x, peak=1.0):
    m = np.max(np.abs(x)) or 1
    return x / m * peak

def sfx_whoosh(dur=0.45, up=True):
    return norm(sweep_noise(dur, 300, 6000) if up else sweep_noise(dur, 6000, 300), 0.6)

def sfx_boom():
    n = int(0.9 * SR); t = np.arange(n) / SR
    f = 38 + 70 * np.exp(-t * 18)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.5)
    click = bandnoise(n, 1500, 9000) * env(n, 0.0005, 0.02)
    return norm(np.tanh(1.6 * body) + 0.5 * click, 0.9)

def sfx_pop():
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 500 + 1400 * (t / t[-1])
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.05), 0.55)

def bell(freq, dur=1.2, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * dcy)
            for r, a, dcy in [(1, 1, 3), (2.76, .45, 6), (5.4, .25, 9), (8.9, .12, 14)])
    return y * amp * np.clip(t / 0.002, 0, 1)

def sfx_ding(f=1568):
    return norm(bell(f, 1.3), 0.45)

def sfx_kaching():
    a = bell(2093, 1.0) + bell(2637, 1.0) * 0.8
    pad = np.zeros(int(0.07 * SR))
    b = np.concatenate([pad, bell(3136, 1.0)])[:len(a)]
    n = len(a)
    rattle = bandnoise(n, 3000, 12000) * env(n, 0.001, 0.08)
    return norm(a + b * 0.8 + rattle * 0.6, 0.6)

def sfx_rewind(dur=1.1):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 900 + 700 * np.sin(2 * np.pi * 7 * t) + 1500 * t / dur
    tone = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25
    hiss = bandnoise(n, 2000, 10000) * 0.5
    e = np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.15, 0, 1)
    return norm((tone + hiss) * e * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t)), 0.45)

def sfx_riser(dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 200 * (8 ** (t / dur))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + sweep_noise(dur, 400, 9000, 0.5) * 3
    return norm(y * (t / dur) ** 2, 0.45)

def sfx_shimmer(dur=1.4):
    n = int(dur * SR); y = np.zeros(n)
    for _ in range(22):
        st = int(rng.uniform(0, dur * 0.7) * SR)
        b = bell(rng.choice([2093, 2349, 2637, 3136, 3520, 4186]), 0.6, rng.uniform(.3, 1))
        L = min(len(b), n - st); y[st:st + L] += b[:L]
    return norm(y, 0.35)

def sfx_stamp():
    b = sfx_boom()[: int(0.5 * SR)]
    n = len(b); click = bandnoise(n, 800, 5000) * env(n, 0.0005, 0.03)
    return norm(b + click, 0.85)

# ---------------- music bed (original, synthesized) ----------------
BPM = 100.0
BEAT = 60 / BPM
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
# Am - F - C - G  (2 bars each... 1 bar per chord, 4 beats)
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]

def music(total, kick_from, hats_from, filt_until, filt_range):
    n = int(total * SR); t = np.arange(n) / SR
    pad = np.zeros(n); arp = np.zeros(n); drums = np.zeros(n); bass = np.zeros(n)
    bar = 4 * BEAT
    nbars = int(total / bar) + 2
    for b in range(nbars):
        ch = CHORDS[b % 4]; s0 = int(b * bar * SR); L = int(bar * SR)
        if s0 >= n: break
        L = min(L, n - s0); tt = np.arange(L) / SR
        e = np.clip(tt / 0.25, 0, 1) * np.clip((bar - tt) / 0.25, 0, 1)
        for m in ch:
            for det in (-0.08, 0.08):
                f = NOTE(m + 12) * 2 ** (det / 12)
                pad[s0:s0 + L] += np.sin(2 * np.pi * f * tt) * e * 0.12 + np.sin(2 * np.pi * 2 * f * tt) * e * 0.03
        fb = NOTE(ch[0] - 12)
        bass[s0:s0 + L] += np.sin(2 * np.pi * fb * tt) * e * 0.35
        # arpeggio, 8th notes
        seq = [ch[0] + 24, ch[1] + 24, ch[2] + 24, ch[1] + 24 + 12 * 0, ch[2] + 24, ch[0] + 36, ch[2] + 24, ch[1] + 24]
        for k, m in enumerate(seq):
            st = s0 + int(k * BEAT / 2 * SR); ln = int(0.5 * SR)
            if st >= n: break
            ln = min(ln, n - st); tk = np.arange(ln) / SR
            arp[st:st + ln] += (np.sin(2 * np.pi * NOTE(m) * tk) + 0.3 * np.sin(2 * np.pi * NOTE(m) * 2 * tk)) * np.exp(-tk * 7) * 0.16
    # drums
    k_n = int(0.35 * SR); tk = np.arange(k_n) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-tk * 30)) / SR) * np.exp(-tk * 9)
    h_n = int(0.06 * SR); hat = bandnoise(h_n, 7000, 16000) * np.exp(-np.arange(h_n) / SR * 70)
    clap_n = int(0.2 * SR); clap = bandnoise(clap_n, 900, 6000) * np.exp(-np.arange(clap_n) / SR * 25)
    nb = int(total / BEAT) + 1
    for i in range(nb):
        tb = i * BEAT; st = int(tb * SR)
        if tb >= kick_from and st + k_n < n:
            drums[st:st + k_n] += kick * 0.55
            if i % 2 == 1 and tb >= hats_from and st + clap_n < n:
                drums[st:st + clap_n] += clap * 0.18
        if tb >= hats_from:
            so = int((tb + BEAT / 2) * SR)
            if so + h_n < n: drums[so:so + h_n] += hat * 0.12
    # intro/emotional part: only pad + soft arp; arp fades in
    arp *= np.clip((t - 1.0) / 3, 0.25, 1)
    mix = pad + bass * 0.7 + arp + drums
    # flashback "muffled" section via FFT low-pass on that window
    a, b = int(filt_range[0] * SR), int(filt_range[1] * SR)
    seg = mix[a:b]
    X = np.fft.rfft(seg); fr = np.fft.rfftfreq(len(seg), 1 / SR); X[fr > 700] *= 0.12
    mf = np.fft.irfft(X, len(seg)); fl = int(0.12 * SR); r = np.linspace(0, 1, fl)
    mf[:fl] = mf[:fl] * r + seg[:fl] * (1 - r); mf[-fl:] = mf[-fl:] * r[::-1] + seg[-fl:] * (1 - r[::-1])
    mix[a:b] = mf
    # stop drums / swell at end
    fade = np.clip((total - t) / 1.2, 0, 1)
    return mix * fade

def duck_curve(voice, n):
    win = int(0.05 * SR)
    e = np.sqrt(np.convolve(np.pad(voice, (0, max(0, n - len(voice))))[:n] ** 2, np.ones(win) / win, "same"))
    talk = (e > 0.01).astype(float)
    sm = int(0.25 * SR)
    talk = np.convolve(talk, np.ones(sm) / sm, "same")
    return 1.0 - 0.72 * np.clip(talk * 1.5, 0, 1)

def main():
    total = TOTAL
    n = int(total * SR) + SR
    voice = cut_voice(read_src_audio())
    voice = voice / (np.max(np.abs(voice)) + 1e-9) * 0.89
    O = src_to_out
    fb0, fb1 = O(6.51) - 0.25, O(8.37)
    mus = music(total, kick_from=O(8.5) - 0.05, hats_from=O(15.35) - 0.05, filt_until=fb1, filt_range=(fb0, fb1 + 0.15))
    mus = mus[:n] if len(mus) >= n else np.pad(mus, (0, n - len(mus)))
    duck = duck_curve(voice, n)
    end_t = TALK_DUR
    tt = np.arange(n) / SR
    mus_level = 0.30 * duck
    mus_level = np.where(tt >= end_t, 0.55 * np.clip((tt - end_t) / 0.4, 0, 1) + mus_level * np.clip(1 - (tt - end_t) / 0.4, 0, 1), mus_level)
    mix = np.zeros(n)
    mix[:len(voice)] += voice
    mix += mus * mus_level

    sfx = np.zeros(n)
    def put(t, clip, g=1.0):
        s = int(t * SR)
        if s < 0: clip = clip[-s:]; s = 0
        L = min(len(clip), n - s); sfx[s:s + L] += clip[:L] * g
    put(0.0, sfx_boom(), 0.7)
    put(0.02, sfx_whoosh(0.4, False), 0.6)
    put(O(1.82) - 0.02, sfx_stamp(), 0.75)
    put(O(3.64) - 0.03, sfx_kaching(), 0.85)
    put(O(5.78), sfx_pop(), 0.8)
    put(O(5.78) + 0.05, sfx_shimmer(1.0), 0.5)
    put(O(6.51) - 0.3, sfx_rewind(1.1), 0.8)
    put(O(8.50) - 0.25, sfx_whoosh(0.5), 0.9)
    put(O(9.94) - 0.15, sfx_shimmer(1.6), 0.8)
    put(O(12.8) - 1.2, sfx_riser(1.2), 0.7)
    put(O(12.8), sfx_ding(2093), 0.6)
    put(O(14.16), sfx_boom(), 0.6)
    put(O(15.35) - 0.3, sfx_whoosh(0.45), 0.7)
    put(O(16.46), sfx_pop(), 0.8)
    put(O(19.64), sfx_pop(), 0.8)
    put(O(20.30), sfx_pop(), 0.8)
    put(O(20.94) - 0.2, sfx_whoosh(0.35), 0.6)
    put(O(21.92), sfx_stamp(), 0.7)
    put(O(23.2) - 0.3, sfx_whoosh(0.5), 0.6)
    put(O(23.46), sfx_boom(), 0.55)
    put(O(26.6), sfx_pop(), 0.7)
    put(O(27.5), sfx_ding(1568), 0.6)
    put(O(27.88), sfx_ding(2093), 0.6)
    put(end_t - 0.3, sfx_whoosh(0.5), 0.9)
    put(end_t + 0.15, sfx_boom(), 0.7)
    for k in range(3):
        put(end_t + 0.9 + 0.3 * k, sfx_pop(), 0.7)
    put(end_t + 1.9, sfx_kaching(), 0.6)
    mix += sfx * 0.55
    mix = mix[:int(total * SR)]
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, "mix_raw.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(OUT, "mix_raw.wav"),
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=9", "-ar", "48000", "-ac", "2",
                    os.path.join(OUT, "mix.wav")], check=True)
    print("audio ok", total, TALK_DUR)

if __name__ == "__main__":
    main()
