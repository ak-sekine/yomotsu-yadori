"""Generate a smooth DMG wave and slow pitch/volume controls for two heart sounds."""
import math
import sys
from pathlib import Path

CONTROL_HZ = 256


def db(out, values):
    out.append("    db " + ",".join(f"${value:02x}" for value in values))


def main():
    out = ["HeartbeatWave:"]
    # A rounded pressure pulse, with only a small second harmonic.
    wave = []
    for i in range(32):
        phase = math.tau * i / 32
        wave.append(round(7.5 + 7.2 * math.sin(phase) + .6 * math.sin(phase * 2)))
    db(out, [(a << 4) | b for a, b in zip(wave[::2], wave[1::2])])

    for name, pitch, levels in (
        ("First", 164, [0, 1, 3, 5, 6, 7, 7, 7, 7, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 0, 0]),
        ("Second", 149, [0, 1, 3, 5, 6, 7, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 0]),
    ):
        out.append(f"HeartbeatCurve{name}:")
        for i, level in enumerate(levels):
            hz = 82 + (pitch - 82) * math.exp(-i / (CONTROL_HZ * .024))
            period = 2048 - round(65536 / hz)
            db(out, [level * 0x11, period & 0xff, period >> 8])
        db(out, [0xff])

    path = Path(sys.argv[1])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
