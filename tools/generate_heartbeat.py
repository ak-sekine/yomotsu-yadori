"""Create the original two low, damped heartbeat hits for the DMG PCM player."""
import math
import sys
from pathlib import Path

RATE = 4096


def impact(duration, strength, first_pitch):
    samples = []
    for i in range(round(duration * RATE)):
        t = i / RATE
        attack = min(1.0, t / 0.006)
        attack = (1.0 - math.cos(math.pi * attack)) / 2
        tail = min(1.0, (duration - t) / 0.015)
        decay = math.exp(-max(0.0, t - 0.019) / 0.092) * tail
        # A struck membrane drops quickly in pitch and leaves a low tail.
        phase = math.tau * (82 * t + (first_pitch - 82) * .024 *
                            (1 - math.exp(-t / .024)))
        body = 0.79 * math.sin(phase) + 0.21 * math.sin(phase * 1.92)
        body = math.tanh(1.8 * body) / math.tanh(1.8)
        # Unsigned PCM; ramp the baseline and the waveform in together.
        value = round(strength * attack * decay * (0.50 + 0.49 * body))
        samples.append(value * 0x11)  # equal output level left and right
    return samples + [0, 0xff]


def main():
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for label, args in (
        ("HeartbeatPCMFirst", (.101, 7, 167)),
        ("HeartbeatPCMSecond", (.086, 7, 151)),
    ):
        lines.append(label + ":")
        samples = impact(*args)
        lines.extend("    db " + ",".join(f"${n:02x}" for n in samples[i:i + 16])
                     for i in range(0, len(samples), 16))
    out.write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
