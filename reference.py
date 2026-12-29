"""Nominal volumes and masses for the six-hole panel in the test report."""

from math import pi


def volume_mm3(diameter_mm):
    base = 1500 * 900 * 10
    stiffeners = 2 * 1480 * 120 * 8
    frames = 2 * (900 * 240 - 3 * pi * (diameter_mm / 2) ** 2) * 10
    brackets = 2 * (150 * 150 / 2) * 8
    return base + stiffeners + frames + brackets


if __name__ == "__main__":
    density_g_mm3 = 7800 / 1_000_000
    for diameter in (120, 140):
        volume = volume_mm3(diameter)
        print(f"{diameter} mm | {volume:,.2f} mm^3 | {volume * density_g_mm3:,.2f} g")
