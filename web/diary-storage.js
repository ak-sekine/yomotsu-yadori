// Keep the payload as the cartridge's raw SRAM; only Web wraps it in JSON.
(() => {
  const KEY = 'yomotsu-yadori:diary';
  const LEGACY_KEY = 'yomotsu-yadori:extram';
  const SIZE = 8192;
  const ROM_OFFSET = 0x68;
  const MARKER = [0x59, 0x44, 0x53, 0x56]; // YDSV, followed by SAVE_VERSION
  const validVersion = v => Number.isInteger(v) && v >= 1 && v <= 255;
  const validBytes = data => Array.isArray(data) && data.length === SIZE &&
    data.every(n => Number.isInteger(n) && n >= 0 && n <= 255);

  function romVersion(bytes) {
    const version = bytes[ROM_OFFSET + MARKER.length];
    if (!validVersion(version) || !MARKER.every((n, i) => bytes[ROM_OFFSET + i] === n)) {
      throw new Error('ROM のセーブ形式を確認できません。ページを再読み込みしてください。');
    }
    return version;
  }

  function getRecord(storage) {
    const raw = storage.getItem(KEY);
    if (raw === null) return null;
    const record = JSON.parse(raw);
    if (!record || !validVersion(record.version)) throw new Error('Invalid diary record');
    return record;
  }

  function put(storage, version, data) {
    storage.setItem(KEY, JSON.stringify({ version, data }));
    // Never remove the original before the replacement has been written.
    if (storage.getItem(LEGACY_KEY) !== null) storage.removeItem(LEGACY_KEY);
  }

  function load(storage, version) {
    const empty = status => ({ status, ram: new Uint8Array(0) });
    let record = getRecord(storage);
    if (!record) {
      const raw = storage.getItem(LEGACY_KEY);
      if (raw === null) return empty('none');
      const data = JSON.parse(raw);
      if (!validBytes(data)) throw new Error('Invalid legacy SRAM');
      record = { version: 1, data };
      if (version === 1) {
        try {
          put(storage, version, data);
        } catch (error) {
          // A full or read-only store must not prevent playing the still
          // compatible record. Keep the original until a write succeeds.
          return { status: 'migration-pending', ram: Uint8Array.from(data) };
        }
      }
    }
    if (record.version > version) return empty('newer');
    if (record.version < version) {
      // Clear the obsolete payload while preventing an already open
      // older Web build from replacing it with another obsolete save.
      put(storage, version, null);
      return empty('discarded');
    }
    if (record.data === null) return empty('none');
    if (!validBytes(record.data)) throw new Error('Invalid SRAM');
    return { status: 'loaded', ram: Uint8Array.from(record.data) };
  }

  function save(storage, version, ram) {
    const current = getRecord(storage);
    if (current && current.version > version) return false;
    const data = Array.from(ram);
    if (!validBytes(data)) throw new Error('Invalid SRAM');
    put(storage, version, data);
    return true;
  }

  const api = { romVersion, load, save };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else window.DiaryStorage = api;
})();
