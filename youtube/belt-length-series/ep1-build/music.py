"""Generate royalty-free background music + reveal SFX for the EP1 body (synthesized, no samples).
Usage: python3 music.py <timing.json> <bed_out.wav> <voice_out.wav>
Music bed + SFX follow the scene/line times in timing.json; voice lines are placed on their own track.
"""
import sys, wave, json
import numpy as np

SR = 48000
T = json.load(open(sys.argv[1], encoding='utf-8'))
out, vout = sys.argv[2], sys.argv[3]
DUR = T['total']
SC = T['scenes']
Lt = lambda sid, k: SC[sid]['lines'][k]['a']
N = int(SR * DUR)
t = np.arange(N) / SR
mix = np.zeros(N)

def note(f): return 440.0 * 2 ** ((f - 69) / 12)
def add(sig, start):
    i = int(start * SR); j = min(N, i + len(sig))
    if i < N: mix[i:j] += sig[: j - i]

BPM = 100; BEAT = 60 / BPM; BAR = 4 * BEAT
# Am - F - C - G (midi roots), 2 bars each
CHORDS = [(57, [0, 3, 7]), (53, [0, 4, 7]), (48, [0, 4, 7]), (55, [0, 4, 7])]

# pad
pad = np.zeros(N)
seg = 2 * BAR
for k in range(int(DUR / seg) + 1):
    root, iv = CHORDS[k % 4]
    s = k * seg; L = int((seg + 0.6) * SR); tt = np.arange(L) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, np.maximum(0, (seg + 0.6 - tt) / 0.6))
    sig = np.zeros(L)
    for x in iv:
        f = note(root + x)
        for det in (-0.6, 0.6):
            sig += np.sin(2 * np.pi * (f + det) * tt) + 0.15 * np.sin(4 * np.pi * (f + det) * tt)
    i = int(s * SR); j = min(N, i + L)
    if i < N: pad[i:j] += (sig * env)[: j - i]
mix += 0.035 * pad

# pluck arpeggio (eighth notes)
step = BEAT / 2
for k in range(int(DUR / step)):
    root, iv = CHORDS[int(k * step / seg) % 4]
    pattern = [0, 1, 2, 1, 0, 2, 1, 2]
    f = note(root + 12 + iv[pattern[k % 8]])
    L = int(0.45 * SR); tt = np.arange(L) / SR
    sig = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 9) * np.minimum(1, tt / 0.004)
    add(0.06 * sig, k * step)

# soft kick on beats 1 & 3, light hat on off-beats
for k in range(int(DUR / BEAT)):
    if k % 2 == 0:
        L = int(0.3 * SR); tt = np.arange(L) / SR
        f = 45 + 75 * np.exp(-tt * 30)
        add(0.22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14), k * BEAT)
    L = int(0.05 * SR); tt = np.arange(L) / SR
    nz = np.diff(np.random.default_rng(k).standard_normal(L + 1))
    add(0.012 * nz * np.exp(-tt * 70), k * BEAT + BEAT / 2)

# SFX
def pop(at, f0=900, f1=1500, a=0.16):
    L = int(0.09 * SR); tt = np.arange(L) / SR
    f = f0 + (f1 - f0) * tt / tt[-1]
    add(a * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 35), at)
def whoosh(at, a=0.10):
    L = int(0.45 * SR); tt = np.arange(L) / SR
    nz = np.random.default_rng(int(at * 10)).standard_normal(L)
    nz = np.convolve(nz, np.ones(12) / 12, mode='same')
    env = np.sin(np.pi * tt / tt[-1]) ** 2
    add(a * 3 * nz * env, at - 0.25)
def ding(at, a=0.14):
    L = int(1.2 * SR); tt = np.arange(L) / SR
    sig = sum(np.sin(2 * np.pi * note(m) * tt) for m in (76, 81, 88)) * np.exp(-tt * 3.5)
    add(a * sig, at)
def thud(at, a=0.4):
    L = int(0.4 * SR); tt = np.arange(L) / SR
    f = 40 + 120 * np.exp(-tt * 25)
    add(a * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9), at)

for sid in ('s2', 's3', 's4', 's5', 's6'): whoosh(SC[sid]['start'])
for sid, k in [('s1',1),('s1',2),('s1',3),('s2',1),('s2',2),('s2',3),('s3',0),('s3',1),('s3',2),('s3',3),('s4',1),('s5',3),('s6',2)]:
    pop(Lt(sid, k))
for sid, k in [('s1',4),('s4',2)]: pop(Lt(sid, k), 600, 400, 0.2)
for i in range(7): pop(SC['s6']['start'] + 0.3 + i * 0.2, 1100, 1600, 0.08)
ding(Lt('s3', 4)); thud(Lt('s5', 2))

# fades + normalize
mix *= np.minimum(1, t / 0.3) * np.minimum(1, (DUR - t) / 1.5)
mix = mix / np.max(np.abs(mix)) * 0.5
st = np.stack([mix, mix], axis=1)
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype('<i2').tobytes())
# voice track
def readwav(f):
    with wave.open(f) as w:
        assert w.getframerate() == SR and w.getnchannels() == 2
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32768
V = np.zeros((N, 2))
for v in T['voice']:
    x = readwav(v['file']); i = int(v['at'] * SR); j = min(N, i + len(x)); V[i:j] += x[: j - i]
with wave.open(vout, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(V, -1, 1) * 32767).astype('<i2').tobytes())
print('ok', out, vout, DUR)
