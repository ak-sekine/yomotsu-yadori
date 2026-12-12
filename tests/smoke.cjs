const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '..');
const romPath = path.join(root, 'build/web/rom/yomotsu-yadori.gb');
const vendor = path.join(root, 'build/web/vendor');
const rom = fs.readFileSync(romPath);
const symbols = fs.readFileSync(path.join(root, 'obj/yomotsu-yadori.sym'), 'utf8');
const symbol = name => parseInt(symbols.match(new RegExp(`^00:([0-9a-f]+) ${name}$`, 'm'))[1], 16);
assert.deepEqual(rom, fs.readFileSync(path.join(root, 'build/yomotsu-yadori.gb')));
assert.equal(rom.length, 32768);
assert.equal(rom[0x143], 0); // DMG-only flag
assert.equal(rom[0x147], 0); // ROM-only; mapper is not a project decision
let checksum = 0;
for (let i = 0x134; i <= 0x14c; ++i) checksum = (checksum - rom[i] - 1) & 0xff;
assert.equal(rom[0x14d], checksum);
const player = fs.readFileSync(path.join(vendor, 'binjgb-simple.js'), 'utf8');
assert.match(player, /ROM_FILENAME = '\.\/rom\/yomotsu-yadori\.gb'/);
assert.doesNotMatch(player, /pocket.?sweeper/i);

(async () => {
  const emu = await require(path.join(vendor, 'binjgb.js'))({
    locateFile: () => 'data:application/wasm;base64,' + fs.readFileSync(path.join(vendor, 'binjgb.wasm')).toString('base64'),
  });
  const ptr = emu._malloc(rom.length);
  emu.HEAP8.set(rom, ptr);
  const e = emu._emulator_new_simple(ptr, rom.length, 48000, 4096, 2);
  assert.ok(e, 'ROM loads in the bundled binjgb WASM');
  const pad = emu._joypad_new();
  emu._emulator_set_default_joypad_callback(e, pad);
  const run = frames => {
    const until = emu._emulator_get_ticks_f64(e) + frames * 70224;
    for (let guard = 0; emu._emulator_get_ticks_f64(e) < until; ++guard) {
      assert.ok(guard < 100, 'emulator advances');
      emu._emulator_run_until_f64(e, until);
    }
  };
  const read = addr => emu._emulator_read_mem(e, addr);
  run(3);
  assert.equal(read(0xff40) & 0x80, 0x80);
  assert.equal(read(0xff47), 0xe4);
  for (const [index, key] of ['right','left','up','down','A','B','select','start'].entries()) {
    const set = emu['_set_joyp_' + key];
    set(e, 1);
    run(1);
    assert.equal(read(symbol('wJoyCurrent')), 1 << index, key);
    assert.equal(read(symbol('wJoyPressed')), 1 << index, key);
    run(1);
    assert.equal(read(symbol('wJoyPressed')), 0, key + ' held');
    set(e, 0);
    run(1);
    assert.equal(read(symbol('wJoyCurrent')), 0, key + ' released');
  }
  assert.equal(read(0xff47), 0x1b, 'A reverses the palette once');
  emu._emulator_delete(e);
  emu._joypad_delete(pad);
  emu._free(ptr);
  console.log('DMG ROM booted; all 8 buttons and A palette change verified in binjgb.');
})().catch(error => { console.error(error); process.exitCode = 1; });
