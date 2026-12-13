"""Original synthesizer patches, drum samples and 16-bar tracker patterns.

The SNES receives native BRR data and register writes, no streaming audio
or music logic is needed in the web player.
"""

from math import ceil, exp, log2, sin, tanh, tau
from random import Random
from struct import pack

from pixels import OUT

# SPC700 mailbox at $0200. The 65816 writes the register/value first,
# then strobes port 0. Return the sequence number only after the DSP write.
DRIVER = bytes(
    [
        0xE4,
        0xF4,  # mov a,$f4
        0xC4,
        0x00,  # mov $00,a
        0x8F,
        0x55,
        0xF4,  # mov $f4,#$55
        0xE4,
        0xF4,  # poll: mov a,$f4
        0x64,
        0x00,  # cmp a,$00
        0xF0,
        0xFA,  # beq poll
        0xC4,
        0x00,  # mov $00,a
        0xFA,
        0xF5,
        0xF2,  # mov $f2,$f5
        0xFA,
        0xF6,
        0xF3,  # mov $f3,$f6
        0xC4,
        0xF4,  # mov $f4,a
        0x2F,
        0xEE,  # bra poll
    ]
)


def brr(values, loop=False):
    """Filter zero, with a block-adaptive range and a quiet terminal block."""
    out = bytearray()
    values = [round(23000 * max(-1, min(1, v))) for v in values]
    if not loop:
        values.extend([0] * 16)
    values.extend([0] * (-len(values) % 16))
    for i in range(0, len(values), 16):
        block = values[i : i + 16]
        shift = max(0, ceil(log2(max(1, max(map(abs, block))) / 7)))
        last = i == len(values) - 16
        out.append((shift << 4) | (3 if last and loop else int(last)))
        nibs = [round(v / (1 << shift)) & 15 for v in block]
        out.extend((a << 4) | b for a, b in zip(nibs[::2], nibs[1::2]))
    return out


def soundbank():
    rng = Random(1117)

    def noise():
        return rng.uniform(-1, 1)

    def drum(n, gen):
        return brr(gen(i / 12000) for i in range(n))

    def wave(n, gen):
        return brr((gen(i * tau / n) for i in range(n)), True)

    def electric(t):
        return 0.7 * sin(t) + 0.19 * sin(2 * t) + 0.08 * sin(4 * t) + 0.05 * sin(7 * t)

    def ring(t, notes, step):
        pos = t / step
        return sum(
            0.8 * sin(tau * n * (t - i * step)) * exp(-6 * (pos - i))
            for i, n in enumerate(notes)
            if pos >= i
        )

    def payphone(t):
        # Four alternating strikes on two brass bells, each with a short
        # metallic overtone. The street scene plays this burst twice.
        sound = 0
        for i, hz in enumerate((994, 1228, 994, 1228)):
            age = t - i / 32
            if age >= 0:
                phase = tau * hz * age
                sound += 0.65 * sin(phase) * exp(-53 * age)
                sound += 0.3 * sin(2.63 * phase) * exp(-94 * age)
        return sound

    patches = [
        drum(2256, lambda t: tanh(1.6 * sin(tau * (52 * t - 2.2 * exp(-80 * t)))) * exp(-17 * t)),
        drum(2064, lambda t: 0.48 * sin(tau * 177 * t) * exp(-45 * t) + noise() * 0.88 * exp(-21 * t)),
        drum(1008, lambda t: (noise() - 0.3 * sin(tau * 3701 * t)) * exp(-39 * t)),
        wave(128, lambda t: 0.8 * tanh(1.6 * sin(t) + 0.32 * sin(2 * t)) + 0.13 * sin(3 * t)),
        wave(128, lambda t: 0.75 * electric(t) + 0.2 * sin(3 * t)),
        wave(128, lambda t: 0.6 * sin(t) + 0.19 * sin(2 * t) + 0.11 * sin(3 * t) + 0.07 * sin(5 * t)),
        wave(
            256,
            lambda t: (
                0.36 * sin(t)
                + 0.28 * sin(2 * t)
                + 0.18 * sin(4 * t)
                + 0.12 * sin(9 * t)
                + 0.1 * noise()
            ),
        ),
        wave(64, lambda t: 0.72 * sin(t) + 0.11 * sin(3 * t)),
        # Effects 1..16 on DSP voice 7.
        drum(1024, lambda t: ring(t, (523, 784), 0.041)),
        drum(1648, lambda t: (noise() * 0.7 + 0.32 * sin(520 * t)) * exp(-25 * t)),
        drum(
            4512,
            lambda t: (noise() * 0.88 + 0.5 * sin(tau * (65 * t - 1.2 * exp(-20 * t)))) * exp(-8 * t),
        ),
        drum(2848, lambda t: 0.79 * sin(tau * (90 * t - 25 * exp(-20 * t))) * exp(-13 * t)),
        drum(2304, lambda t: ring(t, (1047, 1568, 2093), 0.05)),
        drum(4512, lambda t: ring(t, (523.25, 659.25, 784, 1046.5), 0.085)),
        drum(
            2224, lambda t: (noise() * 0.34 + 0.27 * sin(tau * (160 * t + 1700 * t * t))) * exp(-15 * t)
        ),
        drum(
            2048,
            lambda t: (0.47 * noise() + 0.51 * sin(tau * (62 * t - 1.3 * exp(-75 * t)))) * exp(-18 * t),
        ),
        # Distinct arcade accents for each selectable item and the patrol.
        drum(1328, lambda t: (0.8 * noise() + 0.5 * sin(tau * 221 * t)) * exp(-40 * t)),
        drum(816, lambda t: (0.65 * noise() + 0.4 * sin(tau * 416 * t)) * exp(-63 * t)),
        drum(1600, lambda t: (noise() + 0.68 * sin(tau * 108 * t)) * exp(-30 * t)),
        drum(
            2976,
            lambda t: (0.5 * noise() + 0.6 * sin(tau * (96 * t + 920 * t * t))) * exp(-12 * t),
        ),
        drum(1200, lambda t: (0.44 * noise() + 0.45 * sin(tau * 659 * t)) * exp(-37 * t)),
        # Passenger door latch, then a two-note cab chime.
        drum(1728, lambda t: (0.55 * noise() + 0.55 * sin(tau * 78 * t)) * exp(-39 * t)),
        drum(
            3520,
            lambda t: 0.48 * sin(tau * 698 * t) * exp(-27 * t)
            + (0.55 * sin(tau * 1046 * (t - 0.046)) * exp(-28 * (t - 0.046)) if t > 0.046 else 0),
        ),
        drum(2048, payphone),
    ]
    data = bytearray(DRIVER.ljust(512, b"\0"))
    for i, sample in enumerate(patches):
        addr = 0x200 + len(data)
        data[256 + 4 * i : 260 + 4 * i] = pack("<HH", addr, addr)
        data.extend(sample)
    # A multiple of 256 makes the final IPL token unambiguous.
    data.extend([0] * (-len(data) % 256))
    assert len(data) < 0xF000
    (OUT / "audio.bin").write_bytes(data)

    regs = [
        (0x6C, 0x60),
        (0x5C, 255),
        (0x4C, 0),
        (0x2D, 0),
        (0x3D, 0),
        (0x4D, 0),
        (0x2C, 0),
        (0x3C, 0),
        (0x0C, 100),
        (0x1C, 100),
        (0x5D, 3),
    ]
    # (sample, left/right volume, starting pitch, ADSR)
    voices = [
        (0, 73, 73, 1536, 0, 0),
        (2, 31, 39, 1900, 0, 0),
        (3, 53, 52, 0, 0x9F, 0x96),
        (4, 32, 19, 0, 0xAE, 0x51),
        (5, 28, 38, 0, 0x9E, 0x74),
        (6, 25, 25, 1250, 0, 0),
        (7, 21, 18, 4330, 0, 0),
        (8, 68, 68, 1536, 0, 0),
    ]
    for ch, (src, left, right, pitch, a, b) in enumerate(voices):
        for n, val in enumerate((left, right, pitch & 255, pitch >> 8, src, a, b, 127)):
            regs.append((ch * 16 + n, val))
    regs.extend([(0x5C, 0), (0x6C, 0x20)])
    (OUT / "dsp.bin").write_bytes(bytes(v for pair in regs for v in pair))


def pitch(midi):
    if not midi:
        return 0
    # Melody wavetables loop every 128 samples at 32 kHz.
    hz = 440 * 2 ** ((midi - 69) / 12)
    return min(0x3FFF, round(4096 * hz / 250))


def score():
    # Low Tide FM, Night Shift, then the title drive. A row is a sixteenth.
    roots = [
        (38, 34, 41, 36, 38, 34, 36, 33),
        (33, 33, 36, 38, 41, 40, 38, 36),
        (40, 36, 43, 38, 40, 36, 38, 35),
    ]
    minors = [(1, 0, 0, 0, 1, 0, 0, 0), (1, 1, 0, 1, 0, 1, 1, 0), (1, 0, 0, 0, 1, 0, 0, 0)]
    drum_patterns = [
        ("K...S.K.K.K.S...", "K..KS...K.K.S.K."),
        ("K.K.S..KK..KS.K.", "K..KS.K.K...SK.S"),
        ("K...S.K.K...S.K.", "K.K.S...K..KS.K."),
    ]
    bass_patterns = [
        {0: 0, 3: 0, 6: 12, 8: 0, 10: 7, 14: 12},
        {0: 0, 2: 7, 4: 12, 6: 0, 9: 7, 11: 12, 14: 7},
        {0: 0, 3: 7, 6: 12, 8: 0, 11: 7, 14: 0},
    ]
    melody = [(0, 7, 12, 14, 12, 7, 3, 7), (7, 3, 0, 3, 7, 10, 12, 10), (12, 7, 3, 2, 0, 7, 10, 12)]
    track = bytearray()
    for song in range(3):
        for bar in range(16):
            root = roots[song][bar % 8]
            minor = minors[song][bar % 8]
            third = 3 if minor else 4
            chord = (0, third, 7, 12, 7, third, 14, 7)
            rhythm = drum_patterns[song][int(bar % 4 == 3)]
            for t in range(16):
                drum = rhythm[t]
                hi = t % 4 == 2 or (t % 2 == 0 and song == 1) or (bar % 4 == 3 and t in (13, 15))
                offset = bass_patterns[song].get(t)
                bass = 0 if offset is None else root + offset
                keys = root + 12 + chord[(t // 2 + bar // 4) % 8] if t % 2 == 0 else 0
                lead = 0
                if (bar % 8 >= 2 or song == 2) and t in (0, 3, 7, 10, 14):
                    n = melody[song][((t // 2) + bar // 2) % 8]
                    if n == 3:
                        n = third
                    if n == 10 and not minor:
                        n = 9
                    lead = root + 24 + n
                if bar >= 8 and t == 15:
                    lead = root + 19
                flags = (
                    (drum != ".")
                    | (hi << 1)
                    | ((bass > 0) << 2)
                    | ((keys > 0) << 3)
                    | ((lead > 0) << 4)
                )
                track.extend(
                    pack("<BBHHH", flags, int(drum == "S"), pitch(bass), pitch(keys), pitch(lead))
                )
    (OUT / "songs.bin").write_bytes(track)


def build():
    soundbank()
    score()
