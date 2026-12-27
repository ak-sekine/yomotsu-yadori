"""Encode the approved zero-crossing heartbeat cycles for the DMG timer.

Source: James Heilman, MD, HROgg.ogg (CC0), stored in
assets/heartbeat-recording.json. The approved 4-bit cycles are saved in
assets/heartbeat-phase.json for reproducible, dependency-free builds.
See docs/music-sources.md for the preparation and verification.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    phase = json.loads((ROOT / "assets/heartbeat-phase.json").read_text())
    source = ROOT / "assets/heartbeat-recording.json"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == phase["source_sha256"]
    out = ['PUSHS', 'SECTION "Heartbeat recording data", ROMX']
    for name, strikes in zip(("First", "Second"), phase["strikes"]):
        out.append(f"Heartbeat{name}SamplesROM:")
        for strike in strikes:
            frequency = strike["frequency"]
            # The approved standalone test waited one sample for the first
            # fetch, then approximately 30 sample clocks. Replace the busy
            # loops with timer IRQs: 65536 Hz for the gate, 4096 Hz for body.
            # Include IRQ/reload overhead; the ends of every wave are quiet.
            gate_ticks = max(1, round((strike["gate_wait_iterations"] * 28 - 160) / 64))
            body_ticks = max(1, round((strike["body_wait_iterations"] * 28 - 100) / 1024))
            wave = strike["wave"]
            assert len(wave) == 16 and wave[0] == wave[-1] == 0x88
            assert 0 < gate_ticks < 256 and 0 < body_ticks < 256
            assert 0 <= frequency < 2048
            row = [256-gate_ticks, 256-body_ticks, frequency & 255, frequency >> 8, *wave]
            out.append("    db " + ",".join(f"${v:02x}" for v in row))
        out += [f"Heartbeat{name}SamplesEndROM:", "    db 0",
                f"ASSERT @ - Heartbeat{name}SamplesROM == HEARTBEAT_{name.upper()}_SIZE"]
    out += ["POPS"]
    path = Path(sys.argv[1])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
