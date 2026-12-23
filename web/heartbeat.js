// The game remains the source of timing; the browser supplies only the sound.
(() => {
  const BASE = 0xc700;
  const MAGIC = 0x48;
  const HEART_GAIN = 5;
  // Start close to the actual valve sound, not the quiet lead-in.
  // Retain the recorded pitch and timing of each impact.
  const HEART_STRIKES = [
    {start: 0.034, duration: 0.055, body: 0.023},
    {start: 0.042, duration: 0.050, body: 0.020},
  ];
  const HEART_CEILING = 0.94;
  const HUB_VERSION = typeof document === 'undefined' ? '' :
    new URL(document.currentScript.src).search;
  class GameHeartbeat {
    constructor(module, emulator) {
      this.module = module;
      this.emulator = emulator;
      this.context = null;
      this.buffers = null;
      this.serial = null;
      this.source = null;
      this.recordedPlays = 0;
      this.lastOutput = null;
      this.captureContext = null;
      this.captureBuffer = null;
      this.captureSerial = null;
      this.captureSource = null;
      this.capturePlays = 0;
      this.hubContext = null;
      this.hubBuffer = null;
      this.hubSource = null;
    }

    read(offset) {
      return this.module._emulator_read_mem(this.emulator, BASE + offset);
    }

    stop() {
      if (!this.source) return;
      const source = this.source;
      this.source = null;
      source.stop();
    }

    stopCapture() {
      if (!this.captureSource) return;
      const source = this.captureSource;
      this.captureSource = null;
      source.stop();
    }

    stopAll() {
      this.stop();
      this.stopCapture();
      this.stopHub();
    }

    stopHub() {
      if (this.hubSource) {
        const source = this.hubSource;
        this.hubSource = null;
        source.stop();
        source.disconnect();
      }
    }

    setHubHost(on) {
      if (this.read(7) !== on) {
        this.module._emulator_write_mem(this.emulator, BASE + 7, on);
      }
    }

    stepHub(context, output) {
      if (!context || context.state !== 'running') {
        this.stopHub();
        this.setHubHost(0);
        return;
      }
      if (this.hubContext !== context) {
        this.stopHub();
        this.setHubHost(0);
        this.hubBuffer = null;
        this.hubContext = context;
        if (typeof fetch !== "function") return;
        fetch('./hub-bgm.wav' + HUB_VERSION)
          .then(response => {
            if (!response.ok) throw new Error('Hub music asset unavailable');
            return response.arrayBuffer();
          })
          .then(bytes => context.decodeAudioData(bytes))
          .then(buffer => {
            if (this.hubContext === context) this.hubBuffer = buffer;
          })
          .catch(() => {}); // native Game Boy audio continues if unavailable
      }
      if (!this.hubBuffer) return;
      this.setHubHost(1);
      if (!this.read(8)) {
        this.stopHub();
        return;
      }
      if (this.hubSource || this.read(9)) return; // wait until native music is silent
      const source = context.createBufferSource();
      source.buffer = this.hubBuffer;
      source.loop = true;
      source.connect(output || context.destination);
      source.start();
      this.hubSource = source;
    }

    decode(context, encoded, rate) {
      const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
      const data = new DataView(bytes.buffer);
      const out = context.createBuffer(1, bytes.length / 2, rate);
      const pcm = out.getChannelData(0);
      for (let i = 0; i < pcm.length; ++i) pcm[i] = data.getInt16(i * 2, true) / 32768;
      return out;
    }

    stepCapture(context, output) {
      const serial = this.read(5);
      const active = this.read(6);
      if (!context || context.state !== 'running') {
        this.captureSerial = serial;
        this.stopCapture();
        return;
      }
      if (this.captureContext !== context || !this.captureBuffer) {
        const sample = window.YOMOTSU_CAPTURE_SAMPLE;
        try {
          this.captureBuffer = sample ? this.decode(context, sample.pcm, sample.rate) : null;
        } catch (_) {
          this.captureBuffer = null;
        }
        this.captureContext = context;
        if (!this.captureBuffer) {
          this.module._emulator_write_mem(this.emulator, BASE + 4, 0);
          return; // let the ROM's capture sound play instead
        }
      }
      if (!this.read(4)) {
        this.module._emulator_write_mem(this.emulator, BASE + 4, 1);
        this.captureSerial = serial;
        return;
      }
      if (!active) this.stopCapture();
      if (serial === this.captureSerial) return;
      this.captureSerial = serial;
      this.stopCapture();
      if (!active) return;
      const source = context.createBufferSource();
      const gain = context.createGain();
      source.buffer = this.captureBuffer;
      gain.gain.value = 1; // keep the approved preview's level
      source.connect(gain);
      gain.connect(output || context.destination);
      this.captureSource = source;
      source.onended = () => {
        source.disconnect();
        gain.disconnect();
        if (this.captureSource === source) this.captureSource = null;
      };
      source.start();
      ++this.capturePlays;
    }

    // Raise the body of the existing recordings without clipping their peaks.
    // Look ahead 0.75 ms and release over about 2.5 ms; a smooth gain envelope
    // retains the low-frequency waveform rather than hard-clipping it.
    limitHeartbeat(buffer, rate) {
      const pcm = buffer.getChannelData(0);
      const radius = Math.max(1, Math.round(rate * 0.00075));
      const release = 1 - Math.exp(-1 / (rate * 0.0025));
      const peaks = new Float32Array(pcm.length);
      for (let i = 0; i < pcm.length; ++i) {
        let peak = 0;
        for (let j = Math.max(0, i - radius); j <= Math.min(pcm.length - 1, i + radius); ++j) {
          peak = Math.max(peak, Math.abs(pcm[j]));
        }
        peaks[i] = peak;
      }
      let envelope = 1;
      for (let i = 0; i < pcm.length; ++i) {
        const target = Math.min(1, HEART_CEILING / (HEART_GAIN * peaks[i] || 1));
        envelope = Math.min(target, envelope + (target - envelope) * release);
        pcm[i] *= envelope;
      }
      return buffer;
    }

    shapeHeartbeat(context, encoded, rate, cue) {
      const original = this.decode(context, encoded, rate).getChannelData(0);
      const {start, duration, body} = HEART_STRIKES[cue];
      const offset = Math.round(start * rate);
      const length = Math.round(duration * rate);
      const buffer = context.createBuffer(1, length, rate);
      const pcm = buffer.getChannelData(0);
      pcm.set(original.subarray(offset, offset + length));
      this.limitHeartbeat(buffer, rate);
      // A brief fade avoids a click. Apply the decay AFTER limiting,
      // otherwise the limiter makes the quiet tail loud again.
      for (let i = 0; i < pcm.length; ++i) {
        const t = duration * i / (pcm.length - 1);
        const attack = Math.sin(Math.min(t / 0.003, 1) * Math.PI / 2);
        const release = Math.cos(Math.max(0, (t - body) / (duration - body)) * Math.PI / 2);
        pcm[i] *= attack * attack * release * release;
      }
      return buffer;
    }

    prepare(context) {
      const samples = window.YOMOTSU_HEART_SAMPLES;
      if (!samples || samples.pcm.length !== 2) return false;
      try {
        this.buffers = samples.pcm.map((encoded, cue) =>
          this.shapeHeartbeat(context, encoded, samples.rate, cue));
        this.context = context;
        return true;
      } catch (_) {
        this.buffers = null;
        return false;
      }
    }

    step(context, output) {
      if (typeof this.module._emulator_read_mem !== 'function' ||
          typeof this.module._emulator_write_mem !== 'function' ||
          this.read(0) !== MAGIC) return;
      this.stepHub(context, output);
      this.stepCapture(context, output);
      const serial = this.read(2);
      const cue = this.read(3);
      if (!this.read(1) && (this.module._emulator_read_mem(this.emulator, 0xff1c) & 0x60)) {
        this.lastOutput = 'ROMの電子音';
      }
      if (!context || context.state !== 'running') {
        this.serial = serial; // do not replay missed beats on foreground resume
        this.stop();
        return;
      }
      if (this.context !== context || !this.buffers) {
        if (!this.prepare(context)) {
          this.module._emulator_write_mem(this.emulator, BASE + 1, 0);
          return; // the native sound remains available if samples cannot load
        }
      }
      if (!this.read(1)) {
        this.module._emulator_write_mem(this.emulator, BASE + 1, 1);
        this.serial = serial;
        return;
      }
      if (serial === this.serial) return;
      this.serial = serial;
      this.stop();
      if (cue !== 1 && cue !== 2) return;
      const source = context.createBufferSource();
      const gain = context.createGain();
      source.buffer = this.buffers[cue - 1];
      // Heartbeat only; neither capture nor emulator effects gain changes.
      gain.gain.value = HEART_GAIN;
      source.connect(gain);
      gain.connect(output || context.destination);
      this.source = source;
      source.onended = () => {
        source.disconnect();
        gain.disconnect();
        if (this.source === source) this.source = null;
      };
      source.start();
      ++this.recordedPlays;
      this.lastOutput = '録音';
    }
  }
  GameHeartbeat.heartGain = HEART_GAIN;
  window.GameHeartbeat = GameHeartbeat;
})();
