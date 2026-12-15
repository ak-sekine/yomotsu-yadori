// The game remains the source of timing; the browser supplies only the sound.
(() => {
  const BASE = 0xc700;
  const MAGIC = 0x48;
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

    prepare(context) {
      const samples = window.YOMOTSU_HEART_SAMPLES;
      if (!samples || samples.pcm.length !== 2) return false;
      try {
        this.buffers = samples.pcm.map((encoded) => {
          const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
          const data = new DataView(bytes.buffer);
          const out = context.createBuffer(1, bytes.length / 2, samples.rate);
          const pcm = out.getChannelData(0);
          for (let i = 0; i < pcm.length; ++i) pcm[i] = data.getInt16(i * 2, true) / 32768;
          return out;
        });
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
      // Samples are peak-limited by the asset generator. Match the
      // comparison page, without inheriting the emulator effects gain.
      gain.gain.value = 1;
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
  window.GameHeartbeat = GameHeartbeat;
})();
