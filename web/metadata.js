'use strict';

(() => {
  const label = document.getElementById('build-metadata');
  fetch('./build-info.json', {cache: 'no-store'})
    .then(response => {
      if (!response.ok) throw new Error('Local preview without build metadata');
      return response.json();
    })
    .then(({source_sha, rom_sha256}) => {
      if (!/^[0-9a-f]{40}$/.test(source_sha) || !/^[0-9a-f]{64}$/.test(rom_sha256)) return;
      label.textContent = '開発版 · ' + source_sha.slice(0, 7) + ' · ROM ' + rom_sha256.slice(0, 12);
      label.title = 'source ' + source_sha + '\nROM SHA-256 ' + rom_sha256;
    })
    .catch(() => {}); // Local preview also works without CI metadata.
})();
