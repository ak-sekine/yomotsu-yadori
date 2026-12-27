"""Convert the existing CC0 heartbeat recording to ROM-resident DMG wave blocks.

Source: James Heilman, MD, HROgg.ogg (CC0), previously edited for the game's
Web preview. No downloads, third-party libraries or Web output are required.
"""
import base64
import json
import math
import struct
import sys
from pathlib import Path

RATE = 1024
BLOCK = 32


def db(out, values):
    out.append("    db " + ",".join(f"${value:02x}" for value in values))


def strike(encoded, input_rate, start, blocks, strength, hold):
    raw = base64.b64decode(encoded)
    source = struct.unpack("<" + "h" * (len(raw) // 2), raw)
    count = blocks * BLOCK
    samples = []
    for n in range(count):
        p = (start + n / RATE) * input_rate
        i = int(p)
        a = source[i] if i < len(source) else 0
        b = source[i + 1] if i + 1 < len(source) else 0
        samples.append((a + (b - a) * (p - i)) / 32768)
    # Keep the same bias in silence and in the recording, avoiding a
    # large DC step at each beat. Use a gentle compression curve to
    # retain the low pressure wave without harsh clipped harmonics.
    # Smooth after compression to remove artificial high harmonics.
    # A symmetric low-pass kernel keeps the recorded pressure waves.
    shaped = [math.tanh(x * 2.6) for x in samples]
    radius = 8
    cutoff = 145 / RATE
    kernel = []
    for k in range(-radius, radius + 1):
        sinc = 2 * cutoff if k == 0 else math.sin(2 * math.pi * cutoff * k) / (math.pi * k)
        kernel.append(sinc * (0.5 + 0.5 * math.cos(math.pi * k / (radius + 1))))
    scale = sum(kernel)
    filtered = [sum(weight * shaped[min(count - 1, max(0, n + k))]
                    for k, weight in zip(range(-radius, radius + 1), kernel)) / scale
                for n in range(count)]
    result = []
    for n, sample in enumerate(filtered):
        t = n / RATE
        attack = math.sin(min(1, t / .009) * math.pi / 2) ** 2
        release = math.cos(max(0, (t - hold) / ((count - 1) / RATE - hold)) * math.pi / 2) ** 2
        signal = strength * sample * attack * release
        result.append(max(0, min(15, round(8 + 7 * signal))))
    return result


def main():
    source_path = Path(__file__).resolve().parents[1] / 'assets/heartbeat-recording.json'
    source = json.loads(source_path.read_text())
    out = ['PUSHS', 'SECTION "Heartbeat recording data", ROMX']
    # Keep the gradual rise of S1 and a shorter, softer S2, so the pair
    # reads as one heartbeat rather than two equally hard footfalls.
    # Preserve the 93.75ms / 62.5ms playback and frame-based cadence.
    for name, encoded, start, blocks, strength, hold in zip(
        ('First', 'Second'), source['pcm'], (.006, .027), (3, 2), (1, .85), (.067, .033)
    ):
        samples = strike(encoded, source['rate'], start, blocks, strength, hold)
        out.append(f"Heartbeat{name}SamplesROM:")
        for i in range(0, len(samples), BLOCK):
            wave = samples[i:i + BLOCK]
            db(out, [0x20] + [(a << 4) | b for a, b in zip(wave[::2], wave[1::2])])
        out.append(f"Heartbeat{name}SamplesEndROM:")
        db(out, [0])
    out += ["ASSERT @ - HeartbeatFirstSamplesROM == HEARTBEAT_DATA_SIZE", "POPS"]
    path = Path(sys.argv[1])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
