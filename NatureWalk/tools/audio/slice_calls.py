"""Cut short, clean bird calls out of the CC0 woodland beds.

Each call is found as a burst of energy in the 1.6-9 kHz band well above the
recording's running background, lightly denoised by spectral subtraction,
high-passed, faded and written as a small mono MP3 with an index file.
Run from the NatureWalk folder:  python3 tools/audio/slice_calls.py
"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BEDS = ['quiet-woodland', 'morning-grove', 'distant-birds', 'leafy-shelter', 'soft-forest']   # CC0 only
# Hand-picked from the spectrogram review: distinct, clean phrases only
# (the morning-grove singer repeats one phrase, so three copies suffice).
KEEP = {'morning-grove-1', 'morning-grove-3', 'morning-grove-7', 'leafy-shelter-1', 'leafy-shelter-2', 'leafy-shelter-3',
        'leafy-shelter-6', 'soft-forest-1', 'distant-birds-1'}
SR = 48000
OUT = os.path.join(ROOT, 'assets', 'audio', 'calls')
N, HOP = 1024, 256


def decode(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def stft(x):
    win = np.hanning(N).astype(np.float32)
    frames = 1 + (len(x) - N) // HOP
    idx = np.arange(N)[None, :] + HOP * np.arange(frames)[:, None]
    return np.fft.rfft(x[idx] * win, axis=1), win


def istft(S, win, length):
    frames = S.shape[0]
    out = np.zeros(length + N, dtype=np.float64)
    norm = np.zeros(length + N, dtype=np.float64)
    y = np.fft.irfft(S, n=N, axis=1)
    for i in range(frames):
        out[i * HOP:i * HOP + N] += y[i] * win
        norm[i * HOP:i * HOP + N] += win * win
    norm[norm < 1e-6] = 1
    return (out / norm)[:length]


def running_median(v, width):
    half = width // 2
    pad = np.pad(v, half, mode='edge')
    return np.array([np.median(pad[i:i + width]) for i in range(len(v))])


def find_events(x):
    S, _ = stft(x)
    mag = np.abs(S)
    freqs = np.fft.rfftfreq(N, 1 / SR)
    band = (freqs > 1600) & (freqs < 9000)
    e = mag[:, band].sum(axis=1)
    bg = running_median(e, int(3.0 * SR / HOP))
    ratio = e / (bg + 1e-9)
    active = ratio > 3.2
    events = []
    i = 0
    T = HOP / SR
    while i < len(active):
        if not active[i]:
            i += 1
            continue
        j = i
        gap = 0
        while j < len(active) and gap < int(0.24 / T):
            gap = 0 if active[j] else gap + 1
            j += 1
        start, end = i * T - 0.06, (j - gap) * T + 0.12
        dur = end - start
        if 0.4 < dur < 4.0:
            seg = ratio[i:j - gap]
            peak_bin = np.argmax(mag[i:j - gap][:, band].sum(axis=0))
            events.append({'start': max(0, start), 'end': min(len(x) / SR, end), 'snr': float(np.percentile(seg, 80)),
                           'freq': float(freqs[band][peak_bin])})
        i = j
    return events, mag


def clean(seg, noise_profile):
    S, win = stft(np.pad(seg, (N, N)))
    mag, ph = np.abs(S), np.angle(S)
    freqs = np.fft.rfftfreq(N, 1 / SR)
    sub = np.maximum(mag - noise_profile[None, :] * 2.6, mag * 0.04)
    hp = np.clip((freqs - 1000) / 600, 0, 1)
    sub *= hp[None, :]
    y = istft(sub * np.exp(1j * ph), win, len(seg) + 2 * N)[N:N + len(seg)]
    fi, fo = int(0.02 * SR), int(0.09 * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.linspace(1, 0, fo) ** 2
    peak = np.max(np.abs(y)) + 1e-9
    return (y / peak * 0.7).astype(np.float32)


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.mp3'):
            os.remove(os.path.join(OUT, f))
    index = []
    for bed in BEDS:
        x = decode(os.path.join(ROOT, 'assets', 'audio', 'beds', bed + '.mp3'))
        events, mag = find_events(x)
        # Background spectrum from the quietest frames.
        # Steady sounds (crickets, wind) sit near the per-bin median.
        noise_profile = np.percentile(mag, 60, axis=0)
        events.sort(key=lambda e: -e['snr'])
        chosen = []
        for e in events:
            if any(abs(e['start'] - c['start']) < 2.5 for c in chosen):
                continue
            chosen.append(e)
            if e['snr'] < 3.6:
                break
            if len(chosen) >= 8:
                break
        for k, e in enumerate(sorted(chosen, key=lambda e: e['start'])):
            seg = x[int(e['start'] * SR):int(e['end'] * SR)]
            y = clean(seg, noise_profile)
            name = f'{bed}-{k + 1}.mp3'
            if name[:-4] not in KEEP:
                continue
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '64k',
                            os.path.join(OUT, name)], input=y.tobytes(), check=True)
            index.append({'file': name, 'source': bed, 'start': round(e['start'], 2), 'duration': round(len(y) / SR, 2),
                          'freq': round(e['freq']), 'snr': round(e['snr'], 1), 'kind': 'song' if len(y) / SR > 1.1 else 'call'})
        print(bed, len(events), 'events,', len(chosen), 'kept', file=sys.stderr)
    with open(os.path.join(OUT, 'calls.json'), 'w') as fh:
        json.dump({'note': 'Cut from the CC0 bird recordings listed in ../BEDS-ATTRIBUTIONS.txt by tools/audio/slice_calls.py.', 'calls': index}, fh, indent=1)


if __name__ == '__main__':
    main()
