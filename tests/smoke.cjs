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
  let ptr = emu._malloc(rom.length);
  emu.HEAP8.set(rom, ptr);
  let e = emu._emulator_new_simple(ptr, rom.length, 48000, 4096, 2);
  assert.ok(e, 'ROM loads in the bundled binjgb WASM');
  let pad = emu._joypad_new();
  emu._emulator_set_default_joypad_callback(e, pad);
  const run = frames => {
    const until = emu._emulator_get_ticks_f64(e) + frames * 70224;
    for (let guard = 0; emu._emulator_get_ticks_f64(e) < until; ++guard) {
      assert.ok(guard < frames * 4 + 20, 'emulator advances');
      emu._emulator_run_until_f64(e, until);
    }
  };
  const read = addr => emu._emulator_read_mem(e, addr);
  const val = name => read(symbol(name));
  const shot = name => {
    if (!process.env.CAPTURE_DIR) return;
    const ptr = emu._get_frame_buffer_ptr(e);
    const size = emu._get_frame_buffer_size(e);
    assert.equal(size, 160*144*4);
    fs.writeFileSync(path.join(process.env.CAPTURE_DIR, name + '.rgba'),
                     Buffer.from(emu.HEAP8.buffer, ptr, size));
  };
  const press = key => {
    const set = emu['_set_joyp_' + key];
    set(e, 1);
    run(1);
    set(e, 0);
    run(8);
  };
  run(12);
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
  // The direction buttons in the input test can move the player. Reset the
  // emulator before testing the exact intended path through the prototype.
  emu._emulator_delete(e);
  emu._joypad_delete(pad);
  ptr = emu._malloc(rom.length);
  emu.HEAP8.set(rom, ptr);
  e = emu._emulator_new_simple(ptr, rom.length, 48000, 4096, 2);
  assert.ok(e);
  pad = emu._joypad_new();
  emu._emulator_set_default_joypad_callback(e, pad);
  run(12);
  assert.equal(val('wState'), 0);
  assert.equal(val('wLocation'), 0);
  const map = () => (read(0xff40) & 8) ? 0x9c00 : 0x9800;
  const background = () => {
    // Reads through the emulator bus are blocked in LCD mode 3.
    for (let guard = 0; (read(0xff41) & 3) === 3; ++guard) {
      assert.ok(guard < 20, 'LCD leaves mode 3');
      emu._emulator_run_until_f64(e, emu._emulator_get_ticks_f64(e) + 32);
    }
    return Array.from({length:360}, (_,idx) => read(map() + Math.floor(idx/20)*32 + idx%20));
  };
  const initial = background();
  assert.notEqual(initial[10*20], initial[11*20]); // upper frame vs side border
  assert.notEqual(initial[11*20+5], initial[11*20+4]); // dakuten in its own tile
  const glyphWidth = tile => {
    let mask = 0;
    for (let i = 0; i < 16; ++i) mask |= read(0x8000 + tile * 16 + i);
    const columns = Array.from({length:8}, (_, i) => i).filter(i => mask & (128 >> i));
    return columns.at(-1) - columns[0] + 1;
  };
  assert.equal(glyphWidth(initial[14*20+1]), 7, 'initial A is seven dots wide');
  shot('01-desk');
  press('down');
  assert.equal(val('wFacing'), 2);
  assert.equal(val('wLocation'), 0, 'Down turns in place even with an open path behind');
  const reverse = background();
  const pixel = (x,y) => {
    const tile = reverse[Math.floor(y/8)*20+Math.floor(x/8)];
    const addr = (read(0xff40) & 0x10) || tile >= 128
      ? 0x8000+tile*16 : 0x9000+tile*16;
    const mask = 128 >> (x%8);
    const row = addr+2*(y%8);
    return Number(Boolean(read(row) & mask)) + 2*Number(Boolean(read(row+1) & mask));
  };
  assert.equal(pixel(4,8), 3, 'left front edge is visible');
  assert.equal(pixel(14,8), 3, 'left front edge stays horizontal');
  assert.equal(pixel(155,8), 1, 'no near wall on the right');
  assert.equal(pixel(127,29), 3, 'right shows a farther wall');
  shot('09-desk-back');
  press('down');
  assert.equal(val('wFacing'), 0);
  assert.equal(val('wLocation'), 0);
  press('A');
  assert.equal(val('wState'), 1);
  assert.deepEqual(background().slice(0,200), initial.slice(0,200));
  assert.notDeepEqual(background().slice(200), initial.slice(200));
  shot('02-book');
  press('A');
  assert.equal(val('wState'), 2);
  shot('03-warning');
  press('start');
  assert.equal(val('wPaused'), 1);
  for (const i of [1, 2, 3, 4, 5]) {
    assert.equal(glyphWidth(background()[14*20+i]), 7, 'START letters are seven dots wide');
  }
  const frozen = val('wTimer');
  run(180);
  assert.equal(val('wTimer'), frozen);
  press('start');
  const tileModes = new Set([read(0xff40) & 0x10]);
  for (const key of ['down', 'up', 'right', 'up', 'right', 'up']) {
    press(key);
    tileModes.add(read(0xff40) & 0x10);
    if (val('wLocation') === 1 && val('wFacing') === 2) shot('08-hall');
  }
  assert.equal(tileModes.size, 2, 'the route draws through both BG address modes');
  assert.equal(val('wLocation'), 3);
  assert.equal(val('wFacing'), 0);
  shot('04-closet');
  press('A');
  assert.equal(val('wState'), 3);
  shot('05-hidden');
  run(130);
  assert.equal(val('wState'), 4);
  shot('06-clear');
  press('A');
  assert.equal(val('wState'), 0);
  assert.equal(val('wLocation'), 0);
  press('A'); press('A');
  run(220);
  assert.equal(val('wState'), 5); // standing still at desk allows capture
  shot('07-caught');
  press('A');
  assert.equal(val('wState'), 0);
  assert.equal(val('wLocation'), 0);
  emu._emulator_delete(e);
  emu._joypad_delete(pad);
  // binjgb owns the ROM buffer.
  console.log('DMG ROM: all 8 buttons, framed text, chase/pause, hide/clear, capture and retry verified in binjgb.');
})().catch(error => { console.error(error); process.exitCode = 1; });
