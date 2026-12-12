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
assert.equal(rom[0x147], 0x1b); // MBC5 + RAM + battery (no rumble)
assert.equal(rom[0x148], 0x00); // 32 KiB ROM
assert.equal(rom[0x149], 0x02); // 8 KiB SRAM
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
  // Exercise cartridge SRAM from the test harness, not from game code.
  const ramEnable = enabled => emu._emulator_write_mem(e, 0x0000, enabled ? 0x0a : 0);
  const withSramBuffer = fn => {
    const data = emu._ext_ram_file_data_new(e);
    try {
      assert.equal(emu._get_file_data_size(data), 8192);
      const base = emu._get_file_data_ptr(data);
      return fn(data, emu.HEAPU8.subarray(base, base + 8192));
    } finally {
      emu._file_data_delete(data);
      emu._free(data);
    }
  };
  assert.equal(read(0xa000), 0xff, 'SRAM is disabled after boot');
  ramEnable(true);
  emu._emulator_write_mem(e, 0xa000, 0x5a);
  emu._emulator_write_mem(e, 0xbfff, 0xa5);
  assert.equal(read(0xa000), 0x5a);
  assert.equal(read(0xbfff), 0xa5);
  ramEnable(false);
  emu._emulator_write_mem(e, 0xa000, 0x11); // disallowed while disabled
  assert.equal(read(0xa000), 0xff);
  const storedSram = withSramBuffer((data, bytes) => {
    emu._emulator_write_ext_ram(e, data);
    return Buffer.from(bytes);
  });
  assert.equal(storedSram[0], 0x5a);
  assert.equal(storedSram.at(-1), 0xa5);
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
  withSramBuffer((data, bytes) => {
    bytes.set(storedSram);
    emu._emulator_read_ext_ram(e, data);
  });
  assert.equal(read(0xa000), 0xff, 'loading external RAM does not enable access');
  ramEnable(true);
  assert.equal(read(0xa000), 0x5a, 'saved SRAM reloads in a new emulator instance');
  assert.equal(read(0xbfff), 0xa5);
  ramEnable(false);
  assert.equal(val('wState'), 4); // intro
  assert.equal(val('wLocation'), 0xff); // opening key still
  const map = () => (read(0xff40) & 8) ? 0x9c00 : 0x9800;
  const background = () => {
    // Sample in mid-VBlank, after the ROM has finished that frame's VRAM
    // writes and map swap. Reading at an LCD mode boundary can return $ff.
    for (let guard = 0; read(0xff44) < 148 || read(0xff44) > 151; ++guard) {
      assert.ok(guard < 310, 'LCD reaches mid-VBlank');
      emu._emulator_run_until_f64(e, emu._emulator_get_ticks_f64(e) + 256);
    }
    return Array.from({length:360}, (_,idx) => read(map() + Math.floor(idx/20)*32 + idx%20));
  };
  const width = 20, viewRows = 8, textRows = 10;
  const viewTiles = width * viewRows;
  const textTiles = width * textRows;
  const glyphWidth = tile => {
    let mask = 0;
    for (let i = 0; i < 16; ++i) mask |= read(0x8000 + tile * 16 + i);
    const columns = Array.from({length:8}, (_, i) => i).filter(i => mask & (128 >> i));
    return columns.at(-1) - columns[0] + 1;
  };
  const panel = name => rom.subarray(symbol('DemoText' + name), symbol('DemoText' + name) + textTiles);
  const panelShows = (name, cursor = null, near = false) => {
    const actual = Buffer.from(background().slice(viewTiles));
    const expected = Buffer.from(panel(name));
    if (cursor !== null) {
      const index = (2 + cursor * 2) * 20 + 1;
      assert.notEqual(actual[index], expected[index], 'selection marker is visible');
      actual[index] = expected[index];
    }
    if (near) expected.set(panel('MenuNear').subarray(7*width, 9*width), 7*width);
    assert.deepEqual(actual, expected, name);
  };
  const keys = (...sequence) => sequence.forEach(press);
  panelShows('IntroKey');
  const keyStill = background().slice(0,viewTiles);
  assert.ok(new Set(keyStill).size > 5, 'the key still is drawn, not a blank screen');
  shot('16-intro-key');
  press('down');
  assert.equal(val('wFacing'), 0, 'direction input cannot skip the opening');
  panelShows('IntroKey');
  const opening = [
    ['IntroTag', 0xff, 0], ['IntroJourney', 0xff, 0],
    ['IntroWelcome', 0, 0], ['IntroSister', 0, 0],
    ['IntroRoom', 0xfe, 0], ['IntroNames', 0xfe, 0], ['IntroLeave', 3, 0],
    ['IntroDoor', 4, 1], ['IntroLock', 4, 1], ['IntroEscape', 0, 2],
  ];
  for (const [caption, location, facing] of opening) {
    press('A');
    assert.equal(val('wState'), 4, 'the chase waits until the opening is read');
    assert.equal(val('wTimer'), 0, 'the player can read at their own pace');
    assert.equal(val('wLocation'), location);
    assert.equal(val('wFacing'), facing);
    panelShows(caption);
    if (caption === 'IntroRoom') {
      assert.notDeepEqual(background().slice(0,viewTiles), keyStill, 'the room has a different still');
    }
    shot(caption);
  }
  press('A');
  assert.equal(val('wState'), 2);
  panelShows('ChaseStart');
  shot('03-warning');
  const checkpoint = ['wLocation','wFacing','wEnemy','wTimer'].map(val);
  assert.deepEqual(checkpoint.slice(0,3), [0,2,4]);
  press('start');
  assert.equal(val('wPaused'), 1);
  panelShows('Paused');
  for (const i of [1, 2, 3, 4, 5]) {
    assert.equal(glyphWidth(background()[(viewRows+4)*width+i]), 7, 'START letters are seven dots wide');
  }
  const frozen = val('wTimer');
  run(280);
  assert.equal(val('wTimer'), frozen);
  press('start');
  press('A');
  panelShows('Commands', 0, true);
  shot('19-menu-warning');
  run(260);
  assert.equal(val('wState'), 5, 'standing still in the menu allows capture');
  assert.equal(val('wMenu'), 0, 'capture closes the menu');
  panelShows('Caught');
  shot('07-caught');
  press('A');
  assert.equal(val('wState'), 2, 'retry skips the intro');
  assert.deepEqual(['wLocation','wFacing','wEnemy','wTimer'].map(val), checkpoint,
                   'retry restores position, facing, pursuer and time');
  panelShows('ChaseStart');
  const tileModes = new Set([read(0xff40) & 0x10]);
  for (const key of ['up', 'right', 'up', 'right', 'up']) {
    press(key);
    tileModes.add(read(0xff40) & 0x10);
    panelShows('ChaseFar');
  }
  assert.equal(tileModes.size, 2, 'the route draws through both BG address modes');
  assert.equal(val('wLocation'), 3);
  assert.equal(val('wFacing'), 0);
  shot('04-closet');
  keys('A', 'down', 'A');
  panelShows('HideCloset', 0);
  assert.equal(val('wState'), 2, 'choosing Hide only opens the target list');
  const timerInMenu = val('wTimer');
  run(10);
  assert.equal(val('wTimer'), timerInMenu - 10, 'chase continues in the target menu');
  press('A');
  assert.equal(val('wState'), 3);
  panelShows('Hidden');
  shot('05-hidden');
  run(130);
  assert.equal(val('wState'), 0, 'surviving automatically returns to exploration');
  assert.equal(val('wLocation'), 3, 'recovery leaves the player by the same closet');
  panelShows('Recovered');
  shot('06-recovered');
  press('A');
  panelShows('Commands', 0);
  press('B');
  keys('right', 'up', 'left'); // walk independently back to the desk
  assert.deepEqual(['wLocation','wFacing'].map(val), [0,0]);
  const initial = background();
  assert.notEqual(initial[viewTiles], initial[viewTiles+width]); // upper frame vs side border
  panelShows('ArrivalDesk');
  shot('01-desk');
  press('down');
  assert.equal(val('wFacing'), 2);
  assert.equal(val('wLocation'), 0, 'Down turns in place even with an open path behind');
  panelShows('ArrivalDesk');
  const reverse = background();
  const pixel = (x,y,frame = reverse) => {
    const tile = frame[Math.floor(y/8)*20+Math.floor(x/8)];
    const addr = (read(0xff40) & 0x10) || tile >= 128
      ? 0x8000+tile*16 : 0x9000+tile*16;
    const mask = 128 >> (x%8);
    const row = addr+2*(y%8);
    return Number(Boolean(read(row) & mask)) + 2*Number(Boolean(read(row+1) & mask));
  };
  assert.equal(pixel(4,6), 3, 'left front edge is visible');
  assert.equal(pixel(14,6), 3, 'left front edge stays horizontal');
  assert.equal(pixel(155,6), 1, 'no near wall on the right');
  assert.equal(pixel(127,23), 3, 'right shows a farther wall');
  shot('09-desk-back');
  press('down');
  assert.equal(val('wFacing'), 0);
  assert.equal(val('wLocation'), 0);
  press('A');
  assert.equal(val('wState'), 0, 'opening the menu does not inspect the register');
  assert.deepEqual(background().slice(0,viewTiles), initial.slice(0,viewTiles));
  panelShows('Commands', 0);
  shot('10-commands');
  const target = () => press('A');
  press('down'); // Hide has no target at the desk.
  panelShows('Commands', 1);
  assert.equal(val('wFacing'), 0);
  target();
  panelShows('NoTargets');
  target();
  panelShows('NoTargets');
  press('B');
  panelShows('Commands', 1);
  press('down');
  panelShows('Commands', 2);
  target();
  panelShows('Items', 0);
  shot('12-items');
  target();
  panelShows('LookKey');
  assert.equal(val('wMenu'), 0);
  assert.equal(val('wState'), 0);
  press('A');
  press('up'); // first to last, and last to first
  panelShows('Commands', 2);
  press('down');
  panelShows('Commands', 0);
  press('B');
  panelShows('ArrivalDesk');
  keys('down', 'up');
  panelShows('ArrivalHall');
  shot('13-arrival-hall');
  press('right');
  panelShows('ArrivalHall'); // turning in place does not replace the description
  press('up');
  panelShows('ArrivalCorner');
  press('right');
  press('up');
  panelShows('ArrivalRoom');
  shot('14-arrival-room');
  keys('right', 'up');
  panelShows('ArrivalDesk');
  keys('left');
  keys('A', 'A');
  panelShows('InspectDesk', 0);
  shot('11-targets');
  press('down');
  panelShows('InspectDesk', 1);
  press('A');
  panelShows('LookBell');
  assert.equal(val('wState'), 0, 'inspecting the bell does not start the chase');
  press('right');
  panelShows('ArrivalDesk');
  press('up');
  assert.equal(val('wLocation'), 4);
  panelShows('ArrivalEntry');
  press('up');
  panelShows('ArrivalEntry'); // trying to move into a wall does not change the caption
  keys('A', 'A');
  panelShows('InspectDoor', 0);
  press('B');
  panelShows('Commands', 0);
  press('B');
  panelShows('ArrivalEntry'); // cancelling the menu restores the description
  press('right');
  assert.equal(val('wFacing'), 2, 'entrance looking south, as in the reported screenshot');
  const entranceSouth = background();
  for (let y = 6; y <= 57; ++y) {
    assert.equal(pixel(139, y, entranceSouth), 3, 'vertical outline connects ceiling to floor');
  }
  assert.equal(pixel(140, 32, entranceSouth), 1, 'right-hand passage stays visible');
  shot('15-entrance-south');
  press('right');
  keys('up', 'right');
  panelShows('ArrivalDesk');
  assert.equal(val('wLocation'), 0);
  assert.equal(val('wFacing'), 0);
  const openBook = () => keys('A', 'A', 'A');
  openBook();
  assert.equal(val('wState'), 1);
  panelShows('Book');
  const book = background();
  const fourthMarkRow = (viewRows+7)*width;
  const fourthTextRow = (viewRows+8)*width;
  assert.notEqual(book[fourthMarkRow+4], book[fourthMarkRow+5], 'fourth line has its own dakuten row');
  assert.equal(glyphWidth(book[fourthTextRow+1]), 7, 'fourth line A prompt is visible');
  assert.notEqual(book[17*width], book[fourthTextRow], 'bottom frame remains below the fourth line');
  shot('02-book');
  press('A');
  assert.equal(val('wState'), 0, 'reading the register does not replay the first chase');
  panelShows('ArrivalDesk');
  emu._emulator_delete(e);
  emu._joypad_delete(pad);
  // binjgb owns the ROM buffer.
  console.log('DMG MBC5 ROM: 8 KiB SRAM round trip, all 8 buttons, two-level menus, arrival descriptions and chase priority, framed text, intro, chase/pause, continued exploration and checkpoint retry verified in binjgb.');
})().catch(error => { console.error(error); process.exitCode = 1; });
