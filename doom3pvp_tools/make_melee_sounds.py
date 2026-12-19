"""
doom3-pvp: synthesizes the sword and mace sound effects (16-bit mono WAV).

Made entirely from code (noise and sine waves), so they are ours to ship.
Run:  python doom3pvp_tools/make_melee_sounds.py   (from the RBDOOM-3-BFG folder)
"""
import math
import os
import random
import struct
import wave

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base", "sound", "doom3pvp", "melee")


def write(name, samples):
    peak = max(1e-6, max(abs(s) for s in samples))
    gain = 0.9 / peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * gain)) * 32767)) for s in samples))


def noise(rnd):
    return rnd.random() * 2 - 1


def swoosh(seconds, low, high, seed):
    """band-passed noise whose center frequency sweeps up then down: a blade cutting air"""
    rnd = random.Random(seed)
    n = int(seconds * RATE)
    out = []
    y1 = y2 = 0.0
    for i in range(n):
        t = i / n
        env = math.sin(math.pi * t) ** 2.2
        f = low + (high - low) * math.sin(math.pi * min(1.0, t * 1.2))
        # resonant 2-pole band-pass
        r = 0.985
        c = 2 * r * math.cos(2 * math.pi * f / RATE)
        x = noise(rnd)
        y = x * (1 - r) + c * y1 - r * r * y2
        y2, y1 = y1, y
        out.append(y * env)
    return out


def thud(seconds, freq, seed, squelch=0.6, crack=0.3):
    """body hit: a falling low sine knock, a wet noise burst and a short crack"""
    rnd = random.Random(seed)
    n = int(seconds * RATE)
    out = []
    lp = 0.0
    phase = 0.0
    for i in range(n):
        t = i / RATE
        f = freq * (1.0 + 1.5 * math.exp(-t * 40))
        phase += 2 * math.pi * f / RATE
        knock = math.sin(phase) * math.exp(-t * 18)
        lp += 0.25 * (noise(rnd) - lp)
        wet = lp * math.exp(-t * 22) * squelch
        hi = noise(rnd) * math.exp(-t * 180) * crack
        out.append(knock + wet + hi)
    return out


def clang(seconds, base, seed, bright=1.0):
    """metal on metal: inharmonic partials ringing out, with a noisy strike at the start"""
    rnd = random.Random(seed)
    partials = [(1.0, 1.0, 6), (2.76, 0.6, 9), (5.40, 0.4, 13), (8.93, 0.25 * bright, 18), (13.3, 0.15 * bright, 25)]
    n = int(seconds * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        s = 0.0
        for ratio, amp, decay in partials:
            s += amp * math.sin(2 * math.pi * base * ratio * t + ratio) * math.exp(-t * decay)
        s += noise(rnd) * math.exp(-t * 120) * 0.8
        out.append(s)
    return out


def mix(*parts):
    n = max(len(p) for p in parts)
    return [sum(p[i] for p in parts if i < len(p)) for i in range(n)]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("sword_swing1", swoosh(0.28, 700, 3200, 1))
    write("sword_swing2", swoosh(0.26, 800, 3600, 2))
    write("sword_hit_flesh", mix(thud(0.35, 90, 3, squelch=0.9, crack=0.5), [0.4 * s for s in swoosh(0.12, 2000, 5000, 9)]))
    write("sword_hit_metal", clang(0.9, 620, 4))
    write("mace_swing", swoosh(0.45, 260, 1300, 5))
    write("mace_hit_flesh", thud(0.5, 55, 6, squelch=0.7, crack=0.8))
    write("mace_hit_metal", clang(0.8, 240, 7, bright=0.5))
    print("wrote", sorted(os.listdir(OUT)))
