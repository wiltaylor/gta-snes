"""Precompute a coastal sunset and sunrise using the SNES background palette."""

from itertools import pairwise

from pixels import bgr15, rgb, words


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def grade(col, mult, shift):
    return tuple(
        max(0, min(255, round(channel * gain + bias))) for channel, gain, bias in zip(col, mult, shift)
    )


def cycle(palettes):
    # The first two sets of CGRAM entries include all text and instrumentation.
    # Entries 4,8 and 12 are transparent on BG3 but used by the road surface.
    colors = [rgb(c) for p in palettes for c in p.split()]
    dusk, night, dawn = [], [], []
    for i, original in enumerate(colors):
        d = n = m = original
        if i >= 32 or i in (4, 8, 12):
            d = grade(original, (1.13, 0.76, 0.72), (13, -1, 20))
            n = grade(original, (0.46, 0.52, 0.76), (2, 3, 15))
            m = grade(original, (0.85, 0.78, 0.92), (15, 8, 21))
            if i == 4:  # Deep purple asphalt
                d, n, m = rgb("47334e"), rgb("202440"), rgb("393855")
            if 48 <= i < 56:  # Keep water distinct from the road
                d = grade(original, (1.2, 0.56, 0.72), (33, 9, 42))
                n = grade(original, (0.30, 0.52, 0.72), (2, 5, 16))
            if i >= 64 and (i % 16) in (12, 15):
                # Keep the block's own neon awning and window highlights.
                d = n = m = original
            if i >= 64 and i % 16 == 14:  # Selected windows switch on after dusk.
                glow = ["ff9652", "66e4ea", "ffdc83", "fa839d"][i // 16 - 4]
                n = rgb(glow)
            if i in (44, 46, 47):  # Traffic signals
                d = n = m = original
        dusk.append(d)
        night.append(n)
        dawn.append(m)
    stops = [
        (0, colors),
        (19, colors),
        (40, dusk),
        (61, night),
        (86, night),
        (108, dawn),
        (124, colors),
        (128, colors),
    ]
    frames = bytearray()
    for (a, start), (b, end) in pairwise(stops):
        for tick in range(a, b):
            t = (tick - a) / (b - a)
            frames.extend(words(bgr15(mix(u, v, t)) for u, v in zip(start, end)))
    assert len(frames) == 32768
    return frames
