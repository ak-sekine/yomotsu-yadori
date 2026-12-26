"""Generate a one-shot DMG pressure transient and two heart sound envelopes."""
import math
import sys
from pathlib import Path

def db(out, values):
    out.append("    db " + ",".join(f"${value:02x}" for value in values))


def main():
    out = ["HeartbeatWave:"]
    # CH3 plays the wave only ONCE at about 33 Hz (30 ms). The samples
    # describe a damped low-frequency pressure impact, not a repeating
    # musical note. Start/end at the center value to reduce clicks.
    wave = []
    for i in range(32):
        t = i / 32
        attack = min(1, i / 2)
        tail = min(1, (31 - i) / 6)
        body = math.sin(math.tau * 2.9 * t) + 0.22 * math.sin(math.tau * 5.8 * t)
        wave.append(max(0, min(15, round(8 + 9.2 * attack * tail * math.exp(-4.1 * t) * body))))
    db(out, [(a << 4) | b for a, b in zip(wave[::2], wave[1::2])])

    # Seven 256 Hz control steps = 27.3 ms. The pressure wave is already
    # close to its midpoint by then; silence before the waveform wraps.
    # The first strike is stronger than the second.
    for name, hz, levels in (
        ("First", 34, [7, 7, 7, 7, 6, 4, 2]),
        ("Second", 33, [6, 6, 6, 5, 4, 3, 1]),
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
