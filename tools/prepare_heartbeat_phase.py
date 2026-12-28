"""Optional offline preparation of the approved DMG heartbeat data.

Requires numpy and scipy; normal game builds only use the checked-in JSON.
Run: python3 tools/prepare_heartbeat_phase.py /tmp/heartbeat-phase.json
"""
import base64
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/heartbeat-recording.json"
PREVIOUS_APPROVED_ROM_SHA256 = "c0d129194686d10b92d29721196e5f66f7e1036e71002891c1fcc513c5ee5f89"


def restore_body(groups):
    """E: retain A's recorded cycles while reinforcing their attack/body.

    Keep the asymmetrical recording-derived wave; do not substitute a
    synthesized oscillator. Shorten the barely audible beginning/end.
    """
    result = []
    gains = ([1.5, 1.25, 1, .92, .8, .55], [0, 0, 0, 1.35, 1.4, 1.1, .75, 0])
    times = ([.75, 1, 1, 1, .95, .8], [.3, .3, .3, 1, 1, 1, .9, .8])
    for index, strikes in enumerate(groups):
        assert len(strikes) == len(gains[index]) == len(times[index])
        modified = []
        for i, strike in enumerate(strikes):
            v = np.array([v for b in strike["wave"] for v in (b >> 4, b & 15)], dtype=float)-8
            duration = (2048-strike["frequency"])/65536
            spectrum = np.fft.rfft(v)
            hz = np.fft.rfftfreq(32, duration/32)
            boost = (1+0.95*np.exp(-.5*((hz-130)/43)**2))*np.exp(-.5*(hz/300)**4)
            vv = np.fft.irfft(spectrum*boost, 32)
            if np.max(abs(vv)) > 7:
                vv *= 7/np.max(abs(vv))
            v = vv*gains[index][i]
            duration *= times[index][i]
            if np.max(abs(v)) > 7:
                v *= 7/np.max(abs(v))
            target = 8+v
            target[:2] = target[-2:] = 8
            q = np.rint(target).astype(int).clip(0, 15)
            fr = np.fft.rfftfreq(256, duration/32)
            mask = fr >= 320

            def cost(x):
                spec = np.fft.rfft(x-8, 256)
                hf = np.sum(abs(spec[mask])**2*np.sinc(fr[mask]*duration/32)**2)/256
                return np.sum((x-target)**2)+10*hf

            for _ in range(6):
                for pos in range(2, 30):
                    old = q[pos]
                    best, bc = old, cost(q)
                    for candidate in (old-1, old+1):
                        if 0 <= candidate <= 15 and abs(candidate-target[pos]) <= 1.3:
                            q[pos] = candidate
                            c = cost(q)
                            if c < bc:
                                best, bc = candidate, c
                    q[pos] = best
            frequency = max(0, min(2047, 2048-round(duration*65536)))
            period = 2*(2048-frequency)
            modified.append(dict(
                frequency=frequency,
                gate_wait_iterations=max(1, round((period+32-64)/28)),
                body_wait_iterations=max(1, round((period*30-120)/28)),
                wave=[int(v) for v in (q[::2]<<4)|q[1::2]],
            ))
        result.append(modified)
    return result


def deepen_body(groups):
    """Lower and round the recording-derived E heartbeat.

    Change the actual wave-channel frequencies instead of changing the
    browser audio. The voiced periods stay within 38–58 Hz and the
    brighter overtones decay smoothly. Preserve the strong asymmetric
    peaks of the original recording rather than using a new oscillator.
    """
    pitches = ([58, 46, 46, 44, 38, 45], [None, None, None, 58, 54, 45, 48, None])
    gains = ([1.05, 1.1, 1.08, 1, .85, .65], [1, 1, 1, .90, .83, .75, .62, 1])
    output = []
    for index, strikes in enumerate(groups):
        modified = []
        for i, strike in enumerate(strikes):
            hz = pitches[index][i]
            if hz is None:
                modified.append(strike)
                continue
            frequency = 2048-round(65536/hz)
            duration = (2048-frequency)/65536
            v = np.array([v for b in strike["wave"] for v in (b >> 4, b & 15)], dtype=float)-8
            spectrum = np.fft.rfft(v)
            f = np.fft.rfftfreq(32, duration/32)
            # Preserve the fundamental and rounded second harmonic. Take
            # out the sharper parts which can resemble chirps on a small speaker.
            attenuation = np.exp(-.5*(f/160)**4)
            vv = np.fft.irfft(spectrum*attenuation,32)
            if np.max(abs(vv))>0:
                vv *= min(7, np.max(abs(v))*gains[index][i])/np.max(abs(vv))
            target = 8+vv
            target[:2] = target[-2:] = 8
            q = np.rint(target).astype(int).clip(0, 15)
            fr = np.fft.rfftfreq(256, duration/32)
            mask = fr >= 250

            def cost(x):
                spec = np.fft.rfft(x-8,256)
                hf = np.sum(abs(spec[mask])**2*np.sinc(fr[mask]*duration/32)**2)/256
                return np.sum((x-target)**2)+16*hf

            for _ in range(8):
                for pos in range(2,30):
                    old = q[pos]
                    best, bc = old, cost(q)
                    for candidate in (old-1, old+1):
                        if 0 <= candidate <= 15 and abs(candidate-target[pos]) <= 1.4:
                            q[pos] = candidate
                            c = cost(q)
                            if c < bc:
                                best,bc = candidate,c
                    q[pos] = best
            period = 2*(2048-frequency)
            modified.append(dict(
                frequency=frequency,
                gate_wait_iterations=max(1,round((period+32-64)/28)),
                body_wait_iterations=max(1,round((period*30-120)/28)),
                wave=[int(v) for v in (q[::2]<<4)|q[1::2]],
            ))
        output.append(modified)
    return output


def main():
    source = json.loads(SOURCE.read_text())
    rate = source["rate"]
    clips = []
    for i, encoded in enumerate(source["pcm"]):
        x = np.frombuffer(base64.b64decode(encoded), "<i2") / 32768
        y = signal.sosfiltfilt(
            signal.butter(3, [28, 165], fs=rate, btype="bandpass", output="sos"), x
        )
        n = min(60, len(y) // 2)
        y[:n] *= np.linspace(0, 1, n)
        y[-n:] *= np.linspace(1, 0, n)
        clips.append(y * (1 if i == 0 else .85))
    peak = max(np.max(abs(x)) for x in clips)
    groups = []
    for x in clips:
        z = np.where((x[:-1] < 0) & (x[1:] >= 0))[0] + 1
        bounds = [0] + [int(k) for k in z if 36 < k < len(x)-36] + [len(x)-1]
        fixed = [bounds[0]]
        for b in bounds[1:]:
            if b-fixed[-1] < 50 and b != bounds[-1]:
                continue
            if b-fixed[-1] > 360:
                fixed.append((b+fixed[-1])//2)
            fixed.append(b)
        if len(fixed) > 2 and fixed[-1]-fixed[-2] < 50:
            fixed.pop(-2)
        strikes = []
        for a, b in zip(fixed, fixed[1:]):
            duration = (b-a)/rate
            w = np.interp(np.linspace(a, b, 32, endpoint=False), np.arange(len(x)), x)
            target = 8+7*w/peak
            target[:2] = target[-2:] = 8
            q = np.rint(target).astype(int).clip(0, 15)
            fr = np.fft.rfftfreq(256, duration/32)
            mask = fr >= 320

            def cost(v):
                spectrum = np.fft.rfft(v-8, 256)
                hf = np.sum(np.abs(spectrum[mask])**2*np.sinc(fr[mask]*duration/32)**2)/256
                return np.sum((v-target)**2)+8*hf

            for _ in range(8):
                changed = False
                for pos in range(2, 30):
                    old = q[pos]
                    best, bv = old, cost(q)
                    for candidate in (old-1, old+1):
                        if not 0 <= candidate <= 15 or abs(candidate-target[pos]) > 1.5:
                            continue
                        q[pos] = candidate
                        v = cost(q)
                        if v < bv-1e-8:
                            bv, best = v, candidate
                    q[pos] = best
                    changed |= best != old
                if not changed:
                    break
            frequency = max(0, min(2047, 2048-round(duration*4194304/64)))
            period = 2*(2048-frequency)
            strikes.append(dict(
                frequency=frequency,
                gate_wait_iterations=max(1, round((period+32-64)/28)),
                body_wait_iterations=max(1, round((period*30-120)/28)),
                wave=[int((u << 4) | v) for u, v in zip(q[::2], q[1::2])],
            ))
        groups.append(strikes)
    result = dict(
        source=SOURCE.name,
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        previous_approved_test_rom_sha256=PREVIOUS_APPROVED_ROM_SHA256,
        method="E recording-derived cycles, voiced periods lowered to 38–58 Hz, upper harmonics softened, strong peaks retained; 4-bit requantization optimized above 250 Hz",
        strikes=deepen_body(restore_body(groups)),
    )
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
