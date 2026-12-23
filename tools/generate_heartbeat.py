"""Generate a smooth DMG wave and fixed-pitch volume envelopes for two heart sounds."""
import math
import sys
from pathlib import Path

def db(out, values):
    out.append("    db " + ",".join(f"${value:02x}" for value in values))


def main():
    out = ["HeartbeatWave:"]
    # A rounded pressure pulse, with only a small second harmonic.
    wave = []
    for i in range(32):
        phase = math.tau * i / 32
        wave.append(round(7.5 + 6.65 * math.sin(phase) + 1.4 * math.sin(phase * 2)))
    db(out, [(a << 4) | b for a, b in zip(wave[::2], wave[1::2])])

    # At 256 envelope steps per second: reach the body in ~12 ms,
    # then lose energy so the oscillator is heard as a hit. The peak is
    # already the DMG maximum; strengthen the body and decay within the
    # existing seven-frame separation between the two beats.
    for name, hz, levels in (
        ("First", 116, [0, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 1, 0, 0]),
        ("Second", 106, [0, 6, 7, 7, 7, 7, 7, 7, 7, 7, 6, 6, 5, 4, 4, 3, 3, 2, 1, 0, 0]),
    ):
        period = 2048 - round(65536 / hz)
        out.append(f"HeartbeatCurve{name}:")
        db(out, [period & 0xff, period >> 8])
        db(out, [level * 0x11 for level in levels] + [0xff])

    path = Path(sys.argv[1])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
