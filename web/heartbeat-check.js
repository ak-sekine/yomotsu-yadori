// Package the exact game samples as standard PCM WAV for direct playback,
// independently of the emulator or Web Audio context.
(() => {
  const players = [
    [document.getElementById('current'), window.YOMOTSU_HEART_SAMPLES],
    [document.getElementById('heavy'), window.YOMOTSU_HEART_HEAVY],
  ];
  for (const [player, samples] of players) {
    const rate = samples.rate;
    const frames = Math.round(1.65 * rate);
    const wav = new Uint8Array(44 + frames * 2);
    const view = new DataView(wav.buffer);
    function tag(offset, text) {
      for (const [i, c] of [...text].entries()) wav[offset + i] = c.charCodeAt(0);
    }
    tag(0, 'RIFF');
    view.setUint32(4, wav.length - 8, true);
    tag(8, 'WAVEfmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, rate, true);
    view.setUint32(28, rate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    tag(36, 'data');
    view.setUint32(40, frames * 2, true);
    const clips = samples.pcm.map(b => Uint8Array.from(atob(b), c => c.charCodeAt(0)));
    for (let pair = 0; pair < 3; ++pair) {
      const offset = 0.05 + pair * 0.62;
      for (let beat = 0; beat < 2; ++beat) {
        const sample = Math.round(rate * (offset + beat * 7 * 70224 / 4194304));
        wav.set(clips[beat], 44 + 2 * sample);
      }
    }
    player.src = URL.createObjectURL(new Blob([wav], {type:'audio/wav'}));
    player.addEventListener('play', () => {
      for (const [other] of players) if (other !== player) other.pause();
    });
  }
})();
