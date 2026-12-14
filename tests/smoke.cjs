const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '..');
const romPath = path.join(root, 'build/web/rom/yomotsu-yadori.gb');
const vendor = path.join(root, 'build/web/vendor');
const rom = fs.readFileSync(romPath);
const symbols = fs.readFileSync(path.join(root, 'obj/yomotsu-yadori.sym'), 'utf8');
const entry = name => {const m=symbols.match(new RegExp(`^([0-9a-f]+):([0-9a-f]+) ${name}$`,'m')); return [parseInt(m[1],16),parseInt(m[2],16)];};
const symbol = name => entry(name)[1];
const romOffset = name => {const [bank,addr]=entry(name); return bank ? bank*0x4000+addr-0x4000 : addr;};
assert.deepEqual(rom, fs.readFileSync(path.join(root, 'build/yomotsu-yadori.gb')));
assert.equal(rom.length, 1048576);
assert.equal(rom[0x143], 0); // DMG-only flag
assert.equal(rom[0x147], 0x1b); // MBC5 + RAM + battery (no rumble)
assert.equal(rom[0x148], 0x05); // 1 MiB ROM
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
  const setVal = (name, value) => emu._emulator_write_mem(e, symbol(name), value);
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
    run(2);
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
  assert.equal(val('wLocation'), 0); // first guest room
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
  const panel = name => rom.subarray(romOffset('DemoText' + name), romOffset('DemoText' + name) + textTiles);
  const panelShows = (name, cursor = null) => {
    const actual = Buffer.from(background().slice(viewTiles));
    const expected = Buffer.from(panel(name));
    if (cursor !== null) {
      const index = (2 + cursor * 2) * 20 + 1;
      assert.notEqual(actual[index], expected[index], 'selection marker is visible');
      actual[index] = expected[index];
    }
    if (val('wState')===2 && !['RoomCommands','ItemAll'].includes(name)) expected.set(threat().row,7*width);
    if (!actual.equals(expected)) console.log({state:val("wState"), menu:val("wMenu"), timer:val("wTimer"), location:val("wLocation"), facing:val("wFacing"), matching: [...symbols.matchAll(/ DemoText(\w+)$/gm)].map(m=>m[1]).find(x=>actual.equals(panel(x)))});
    assert.deepEqual(actual, expected, name);
  };
  const keys = (...sequence) => sequence.forEach(press);
  const roomExit = cell => rom[romOffset('DemoRoomExits')+cell];
  const staminaRow = amount => {
    const start=romOffset('DemoStaminaRows')+amount*11;
    return rom.subarray(start,start+11);
  };
  const staminaShows = (amount,offset=0) =>
    assert.deepEqual(Buffer.from(background().slice(offset,offset+11)),staminaRow(amount));
  const leaveRoom = () => keys('A','up','A'); // wrap to へやを でる
  const go = (directions, location) => {
    for (const direction of directions) {
      if (!val('wStamina')) {
        assert.equal(val('wGhostMode'),0,'only the puzzle regression waits in place');
        run(76);
      }
      if(roomExit(val("wLocation"))!==255) {
        assert.equal(roomExit(val("wLocation")),direction);
        leaveRoom();
        assert.equal(val("wFacing"),direction,"exit faces outward");
        continue;
      }
      const facing = val('wFacing');
      const diff = (direction-facing+4)%4;
      if (diff) press(['','right','down','left'][diff]);
      press('up');
    }
    assert.equal(val('wLocation'),location);
  };
  const face = direction => {
    const diff = (direction-val('wFacing')+4)%4;
    if(diff) press(['','right','down','left'][diff]);
  };
  const inspect = (choice=0) => {
    keys('A','A');
    for (let i=0;i<choice;i++) press('down');
    press('A');
    run(14);
  };
  const neighbors = rom.subarray(romOffset('DemoNeighbors'), romOffset('DemoSightNeighbors'));
  const threat = () => {
    // Independent breadth-first route over door/corridor adjacencies. Record
    // the last approach tile, not the straight-line bearing to the spirit.
    const source=val('wEnemy'), target=val('wLocation');
    const queue=[[source,0]];
    const visited=new Set([source]);
    for (const [cell,distance] of queue) {
      for (const next of neighbors.subarray(cell*4,cell*4+4)) {
        if (next===255 || visited.has(next)) continue;
        if (next===target) {
          const dir=neighbors.subarray(target*4,target*4+4).indexOf(cell);
          assert.notEqual(dir,-1);
          const relative=(dir-val('wFacing')+4)%4;
          const band=distance===0 ? 0 : distance<3 ? 1 : 2;
          const row = roomExit(target)===255 ? band*4+relative : 12+band;
          const start=romOffset('DemoThreatRows')+row*2*width;
          const shown=val('wGhostWarn') ? romOffset('DemoSpottedRow') : start;
          return {band,distance:distance+1,relative,row:rom.subarray(shown,shown+2*width)};
        }
        visited.add(next);
        queue.push([next,distance+1]);
      }
    }
    throw new Error('spirit must be on a reachable tile, not inside the player');
  };
  const threatShows = () => {
    const expected=threat();
    const start=[17,20].includes(val("wMenu")) ? width : viewTiles+7*width;
    const actual=Buffer.from(background().slice(start,start+2*width));
    const row=Buffer.from(expected.row);
    assert.deepEqual(actual, row);
    return expected;
  };
  const compassShows = heading => {
    const start=romOffset('DemoCompass')+heading*4;
    assert.deepEqual(Buffer.from(background().slice(width-3,width)),rom.subarray(start,start+3));
  };
  const route = (...points) => {
    for (const point of points) {
      assert.notEqual(val('wState'),5,'route must remain alive');
      const from=val('wLocation');
      const direction=neighbors.subarray(from*4,from*4+4).indexOf(point);
      assert.notEqual(direction,-1,'fixture must be a contiguous route: '+from+' → '+point);
      go([direction],point);
      if(roomExit(point)!==255) {
        assert.equal(val('wFacing'),roomExit(point)^2,'entering faces away from the doorway');
      }
    }
  };
  const check = (cell, choice=0) => {
    assert.equal(val('wLocation'),cell);
    assert.notEqual(roomExit(cell),255);
    inspect(choice);
  };
  const crystalTiles=rom.subarray(romOffset('DemoCrystalTiles'),romOffset('DemoCrystalTiles')+12);
  const crystalGrid = (mask,dim) => [...Array(4).keys()].map(i =>
    crystalTiles[i+(mask & (1<<i) ? (dim ? 8 : 4) : 0)]);
  const crystalSprites = () => {
    background(); // sample after the VBlank OAM update
    assert.ok(read(0xff40)&2,'the orb sprites are enabled');
    return [...Array(4).keys()].map(i=>{
      const base=0xfe00+4*i;
      assert.equal(read(base)-16,46+(i>>1)*8,'the orb is inside the illustrated area');
      assert.equal(read(base+1)-8,142+(i&1)*8,'the orb is at the right edge');
      assert.equal(read(base+3),0,'the orb draws above the illustration');
      return read(base+2);
    });
  };
  const crystalShows = (mask,dim) => assert.deepEqual(crystalSprites(),crystalGrid(mask,dim));
  const verifyCrystal = () => {
    if (!val('wHasCrystal') || !val('wGhostMode') || val('wPaused') ||
        ![0,2,3].includes(val('wState'))) {
      background();
      assert.equal(read(0xff40)&2,0,'the orb is not shown outside exploration');
      return;
    }
    const xy=romOffset('DemoCrystalXY');
    const h=xy+2*val('wLocation'),g=xy+2*val('wEnemy');
    const x=rom[g]-rom[h], y=rom[g+1]-rom[h+1], facing=val('wFacing');
    const forward=[-y,x,y,-x][facing], right=[x,y,-x,-y][facing];
    const inRange=val('wEnemy')===val('wLocation') || threat().distance<=9;
    const mask=inRange ? [[-1,-1],[1,-1],[-1,1],[1,1]].reduce((bits,[cx,cy],i) =>
      bits | ((!right || cx===Math.sign(right)) && (!forward || cy===-Math.sign(forward)) ? 1<<i : 0),0) : 0;
    const rendered=crystalSprites();
    // The visible orb can be one phase behind WRAM during a double-buffer swap.
    assert.deepEqual(rendered,crystalGrid(mask,rendered.some((tile,i)=>tile===crystalTiles[i+8])));
  };
  const verifyView = () => {
    const viewIndex = () => val('wViewActive')+(read(symbol('wViewActive')+1)<<8);
    const intro = val('wState')===4;
    const room = roomExit(val('wLocation'))!==255;
    const pose=intro ? neighbors.length + (val('wIntroPage')>0 ? 2 : 3) :
                  val('wLocation')*4+(room ? 0 : val('wFacing'));
    // A rapid turn/step can leave one picture in the middle of a VRAM
    // transfer. Bound the wait, then verify the exact pose and art bytes.
    for(let f=0; f<24 && viewIndex()!==pose; f++) run(1);
    const i=viewIndex();
    assert.equal(i,pose,'the latest pose reaches the screen');
    const address=romOffset('DemoView'+i);
    const expected=Buffer.from(rom.subarray(address,address+viewTiles));
    const heading=room ? roomExit(val('wLocation'))^2 : val('wFacing');
    const hud=romOffset('DemoCompass')+heading*4;
    if (!intro) expected.set(rom.subarray(hud,hud+3),width-3);
    if ([0,2,3].includes(val('wState'))) expected.set(staminaRow(val('wStamina')),0);
    assert.deepEqual(Buffer.from(background().slice(0,viewTiles)),expected);
    const slots=rom[romOffset('DemoViewCounts')+i];
    const artBase=(read(0xff40)&16)?0x8000:0x9000;
    for(let n=0;n<slots*16;n++) assert.equal(read(artBase+n),rom[address+viewTiles+n]);
    verifyCrystal();
  };
  assert.equal(val('wHasCrystal'),0);
  panelShows('IntroFall'); verifyView(); shot('intro-empty-room');
  for(const name of ['IntroHost','IntroThreat','IntroReturn','IntroCrystal']) {
    press('A'); run(24); panelShows(name);
    assert.equal(val('wLocation'),0,'dialogue stays in the first guest room');
    assert.equal(val('wFacing'),0,'dialogue keeps the same internal orientation');
    verifyView();
    if (name==='IntroHost') shot('intro-host');
  }
  press('A'); run(24);
  panelShows('Arrival0'); verifyView();
  assert.equal(val('wHasCrystal'),1,'the innkeeper gives the crystal before exploration');
  assert.equal(val('wFacing'),2,'the starting room is also viewed away from its entrance');
  shot('starting-room-south');
  assert.equal(val('wGhostMode'),1,'the live game starts in patrol mode');
  const sight = rom.subarray(romOffset('DemoSightNeighbors'),romOffset('DemoSightNeighbors')+neighbors.length);
  const setupGhost = (hero, enemy, heading, goal=79, timer=220, mode=1) => {
    // Change test state while the game is waiting for VBlank, never
    // halfway through a read/modify/write sequence in UpdateDemo.
    for (let guard=0; read(0xff44)<80 || read(0xff44)>90; guard++) {
      assert.ok(guard<310);
      emu._emulator_run_until_f64(e, emu._emulator_get_ticks_f64(e)+256);
    }
    for (const [name,value] of Object.entries({wLocation:hero, wFacing:0, wEnemy:enemy,
        wGhostMode:mode, wGhostFacing:heading, wGhostGoal:goal, wTimer:timer, wMenu:0,
        wState:mode===1 ? 0 : 2, wGhostRng:113, wDirty:1, wGhostWarn:0, wStamina:10, wStaminaWait:0})) setVal(name,value);
  };

  // Test pulse thresholds on both sides of every route-distance boundary.
  const checkPulse = (enemy,frame,mask,dim,enemyFacing=3,hero=29,distance=null) => {
    setupGhost(hero,enemy,enemyFacing,79,245);
    run(50);
    setVal('wCrystalFrame',frame);
    setVal('wDirty',1);
    run(10);
    assert.equal(val('wState'),0);
    if (distance!==null) assert.equal(threat().distance,distance);
    crystalShows(mask,dim);
  };
  for (const [cell,distance,mask,half] of [
    [28,1,5,32], [26,3,5,32], [25,4,5,64], [33,6,4,64],
    [35,7,4,128], [0,9,4,128],
  ]) {
    checkPulse(cell,half-14,mask,false,0,29,distance);
    checkPulse(cell,half+2,mask,true,0,29,distance);
  }
  // Keep the unlit orb through every pulse phase outside its range.
  for (const frame of [2,34,66,130,194]) {
    checkPulse(1,frame,0,false,0,29,10);
  }
  checkPulse(0,130,4,true,0,29,9); // crossing back into range restores the signal

  for (const [cell,mask] of [[5,3],[43,10],[4,12],[28,5],[3,1],[32,8],[31,4]]) {
    checkPulse(cell,1,mask,false,cell===4 ? 2 : 0);
  }
  checkPulse(5,1,2,false,2,25); // north-east from a nearby corridor tile
  // Without moving either character, turn south: the north-west ghost now
  // lies behind Mio on her right. Repaint and compare in a known phase.
  checkPulse(3,1,1,false,1);
  verifyView(); shot('honkan-north-fusuma');
  shot('crystal-forward-left');
  face(2);
  run(18);
  assert.equal(val('wFacing'),2);
  setVal('wCrystalFrame',0);
  setVal('wDirty',1);
  run(8);
  crystalShows(8,false);

  // A real button press still opens the painted fusuma. Leaving room 05
  // turns the player south and uses the ordinary perspective renderer.
  checkPulse(3,1,1,false,1);
  press('up'); run(24);
  assert.equal(val('wLocation'),5);
  verifyView();
  leaveRoom(); run(24);
  assert.equal(val('wLocation'),29);
  assert.equal(val('wFacing'),2);
  verifyView();

  setupGhost(0,37,2,2,245);
  setVal('wFacing',2);
  run(50);
  setVal('wCrystalFrame',0);
  setVal('wDirty',1);
  run(8);
  crystalShows(12,false); // behind the indoor view, across the fusuma
  run(32);
  crystalShows(12,true); // phase changes without player input
  keys('A','down','down','A'); run(24);
  panelShows('ItemNone'); shot('crystal-and-inventory');

  assert.equal(val('wStamina'),10);
  staminaShows(10);
  setupGhost(30,25,1,79,1);
  run(35);
  assert.equal(val('wGhostWarn'),1);
  assert.equal(val('wEnemy'),25,'discovery replaces an otherwise imminent patrol step with the warning');
  threatShows(); shot('spotted-and-stamina');
  const warningRemaining=val('wTimer');
  assert.ok(warningRemaining>=80 && warningRemaining<=90,'warning window is 120 DMG frames');
  run(warningRemaining-2);
  assert.equal(val('wEnemy'),25,'ghost holds its tile for the warning');
  run(3);
  assert.equal(val('wGhostWarn'),0);
  assert.equal(val('wEnemy'),26);
  assert.ok(val('wTimer')>=22 && val('wTimer')<=24,'pursuit interval is 24 frames');
  run(25);
  assert.equal(val('wEnemy'),27,'pursuit steps are much faster than patrol');

  setupGhost(26,70,0);
  setVal('wGhostMode',0);
  setVal('wStamina',2);
  setVal('wStaminaWait',200);
  run(75); staminaShows(2);
  keys('right','up','up');
  assert.equal(val('wLocation'),28);
  assert.equal(val('wStamina'),0,'each successful movement spends one unit');
  press('up'); run(16);
  assert.equal(val('wLocation'),28,'empty stamina prevents movement');
  staminaShows(0); panelShows('Exhausted'); shot('exhausted');
  press('down');
  assert.equal(val('wFacing'),3,'turning still works at zero');
  assert.equal(val('wStamina'),0);
  keys('A','B');
  assert.ok(val('wStaminaWait')>0);
  const untilRest=val('wStaminaWait');
  run(untilRest+1);
  assert.equal(val('wStamina'),1,'rest restores a unit without requiring any input');
  press('up');
  assert.equal(val('wLocation'),27,'movement resumes after recovery');
  assert.equal(val('wStamina'),0);
  run(75);
  assert.equal(val('wStamina'),1);
  run(36);
  assert.equal(val('wStamina'),2,'continued rest replenishes the gauge gradually');

  setupGhost(76,25,1); run(3);
  assert.equal(val('wGhostMode'),1,'sixth square is out of sight');
  setVal('wLocation',30); run(3);
  assert.equal(val('wGhostMode'),2,'fifth square straight ahead is in sight');
  assert.equal(val('wGhostGoal'),30);
  face(2); press('up');
  assert.equal(val('wLocation'),32);
  assert.equal(val('wGhostMode'),3);
  assert.equal(val('wGhostGoal'),32,'one last update follows the T-junction turn');
  press('up');
  assert.equal(val('wLocation'),34);
  assert.equal(val('wGhostGoal'),32,'later motion outside sight does not update the goal');
  // The ghost walks its actual route to the loss point. Put the hero
  // behind a door so that detection cannot interrupt the search.
  setVal('wLocation',0);
  for (let i=0; i<10 && val('wGhostMode')!==4;i++) { setVal('wTimer',1); run(1); }
  assert.equal(val('wEnemy'),32);
  assert.equal(val('wGhostMode'),4);
  const searchAt = cell => {
    const base=romOffset('DemoSearchLists');
    const ptr=rom.readUInt16LE(base+cell*2);
    const bank=entry('DemoSearchLists')[0];
    const offset=bank*0x4000+ptr-0x4000;
    return [...rom.subarray(offset+1,offset+1+rom[offset])];
  };
  const checks = searchAt(32);
  assert.ok(checks.includes(4) && checks.includes(30), 'visible room and T-junction are checked');
  const visited = [val('wGhostGoal')];
  for(let i=0;i<120 && val('wGhostMode')===4;i++) {
    setVal('wTimer',1); run(1);
    if(val('wGhostMode')===4 && val('wGhostGoal')!==visited.at(-1)) visited.push(val('wGhostGoal'));
  }
  assert.equal(val('wGhostMode'),1,'unsuccessful search returns to patrol');
  assert.deepEqual(visited.sort((a,b)=>a-b),checks,'search visits each candidate once');
  assert.notEqual(val('wGhostGoal'),val('wEnemy'),'patrol picks a new destination');

  setupGhost(0,37,2,2); run(3);
  assert.equal(sight[37*4+2],255);
  assert.equal(val('wGhostMode'),1,'fusuma hides the person in the next square');
  setupGhost(40,29,2,28); run(3);
  assert.equal(val('wGhostMode'),1,'wall blocks sight');
  setupGhost(29,30,1,76); run(3);
  assert.equal(val('wGhostMode'),1,'hero behind the enemy is not detected');
  setupGhost(0,37,3,2,1); run(1);
  assert.equal(val('wEnemy'),2);
  assert.equal(val('wGhostFacing'),1,'a patrol step turns toward movement');
  assert.notEqual(val('wGhostGoal'),2,'patrol retargets on arrival');
  assert.equal(val('wTimer'),78,'patrol has the longer movement interval');

  setupGhost(32,29,1,4,1,4); run(1);
  assert.equal(val('wGhostMode'),4,'search does not use current position through a corner');
  assert.equal(val('wEnemy'),30);
  assert.equal(val('wGhostGoal'),4,'search retains its assigned doorway');
  setVal('wLocation',28); setVal('wGhostFacing',3); run(1);
  assert.equal(val('wGhostMode'),2,'rediscovery interrupts the search');
  assert.equal(val('wGhostGoal'),28);

  const hideInCloset = () => keys('A','down','A','A');

  // Hide through a real pursuit, then choose to leave while a remote
  // search is still active. The old automatic release point must not exit.
  setupGhost(30,26,1); run(4);
  assert.equal(val('wGhostMode'),2);
  face(2); keys('up','up','up');
  assert.equal(val('wLocation'),36);
  assert.equal(val('wGhostGoal'),32);
  face(1); press('up');
  assert.equal(val('wLocation'),19);
  hideInCloset();
  run(145);
  assert.equal(val('wState'),3,'do not emerge automatically during a remote search');
  assert.equal(val('wGhostMode'),4,'the ghost still checks its assigned search locations');
  panelShows('Hidden'); verifyCrystal(); shot('closet-orb');
  press('A'); run(24);
  assert.equal(val('wState'),2);
  panelShows('RecoveredSearching');
  keys('A'); run(24); panelShows('RoomCommands',0);
  keys('up','A'); run(24);
  assert.equal(val('wLocation'),36,'the room exit is usable again');

  // Take cover with the ghost at the doorway, and choose to leave while
  // it is still there. A doorway is dangerous but does not lock the exit.
  setupGhost(0,37,2,0,245,3);
  setVal('wFacing',2);
  run(20);
  hideInCloset();
  run(24);
  assert.equal(val('wState'),3,'being adjacent does not block hiding');
  assert.equal(val('wEnemy'),37);
  panelShows('Hidden'); verifyCrystal();
  press('A'); run(24);
  assert.equal(val('wState'),2,'the doorway ghost does not block leaving the closet');
  assert.equal(val('wEnemy'),37);

  // The ghost can enter the room without seeing or catching the covered
  // player. The crystal warns in all four quadrants at the fastest rate.
  setupGhost(0,35,2,0,160,3);
  setVal('wFacing',2); run(20);
  hideInCloset();
  for(let f=0; f<300 && val('wEnemy')!==0; f++) run(1);
  assert.equal(val('wEnemy'),0);
  run(8);
  assert.equal(val('wState'),3);
  panelShows('Hidden'); verifyCrystal();
  setVal('wCrystalFrame',0); setVal('wDirty',1);
  run(8); crystalShows(15,false);
  run(32); crystalShows(15,true);
  assert.equal(val('wEnemy'),0);
  shot('closet-ghost-inside');
  press('A'); run(24);
  assert.equal(val('wState'),5,'coming out on the same tile applies normal contact');
  panelShows('Caught');

  setupGhost(0,68,1,68,80,4);
  setVal('wFacing',2); setVal('wGhostSearchCount',0); run(20);
  hideInCloset();
  run(300);
  assert.equal(val('wGhostMode'),1,'search finishes while the player remains covered');
  assert.equal(val('wState'),3,'the end of a search never triggers release');
  panelShows('Hidden'); verifyCrystal();
  press('A'); run(24);
  assert.equal(val('wState'),0,'the player decides when to come out during patrol');
  panelShows('Recovered');

  setupGhost(30,29,1,30,1,2); run(24);
  panelShows('Caught');
  setVal('wInventory',2); press('A');
  assert.equal(val('wLocation'),1);
  assert.equal(val('wInventory'),2,'retry preserves quest items');
  assert.equal(val('wHasCrystal'),1,'the crystal is kept on retry');

  // Reset to the starting room and isolate puzzle/room navigation from
  // the randomized patrol; the live ghost was exercised independently above.
  setVal('wLocation',0); setVal('wInventory',0); setVal('wFacing',2);
  setVal('wGhostMode',0); setVal('wDirty',1); run(75); verifyView();
  const roomFacing=val('wFacing'), fixed=background().slice(0,viewTiles);
  keys('up','down','left','right'); run(24);
  assert.equal(val('wLocation'),0);
  assert.equal(val('wFacing'),roomFacing);
  assert.deepEqual(background().slice(0,viewTiles),fixed);
  keys('A','up'); run(24); panelShows('RoomCommands',3);
  shot('room-exit-menu');
  keys('down','down','A','B'); run(24); panelShows('RoomCommands',1);
  keys('B');
  check(0);
  panelShows('RiteMissing');

  setVal('wStamina',0); setVal('wStaminaWait',150); setVal('wDirty',1);
  leaveRoom(); run(24);
  assert.equal(val('wLocation'),0);
  assert.equal(val('wFacing'),2,'a failed exit cannot turn the player around inside the room');
  compassShows(2);
  panelShows('Exhausted');
  setVal('wStamina',10);

  // The fusuma connects the first room to a movement-only corridor.
  route(37);
  const directionCodes=new Set();
  for (let direction=0; direction<4;direction++) {
    face(direction); run(24); verifyView();
    directionCodes.add(background()[width-2]);
    if (direction===0) shot('south-corridor-north');
  }
  assert.equal(directionCodes.size,4,'all four labels are visible and distinct');
  face(0); run(24);
  keys('A','A'); run(24); panelShows('NoTargets');
  keys('B','down','A'); run(24); panelShows('NoTargets');
  keys('B','B');
  route(2,38,39,40,41,77);
  run(24); verifyView(); // the view index must work beyond 255
  go([1],77); run(22); panelShows('NeedCloth');
  route(41,40,39,38,2,37,35);
  face(3); run(24); verifyView(); shot('south-approach-shoji-straight');
  press('up');
  assert.equal(val('wLocation'),35,'the shoji seen from the south remains a solid wall up close');
  route(33,31);
  face(3); run(24); verifyView(); shot('west-shoji-window');
  press('up');
  assert.equal(val('wLocation'),31,'shoji is a fixed window');
  route(25);
  assert.equal(val('wFacing'),0);
  run(24); verifyView(); shot('north-corridor-wooddoor');
  route(3);
  check(3); panelShows('ReadLaundry');
  route(25,31,33,35,37,2,1);
  inspect(); panelShows('Host1');
  route(2,37,35,33,31,25,26,27,28,29,30,32,4);
  run(24);
  verifyView();
  const guestView=background().slice(0,viewTiles);
  keys('right','up','A','A','up'); run(20);
  panelShows('LaundryGuest',2);
  press('A'); run(20); panelShows('GuestLaundry');
  assert.equal(val('wInventory'),0);
  verifyView(); shot('guest-room');
  assert.deepEqual(background().slice(11,viewTiles),guestView.slice(11),'conversation does not turn the room camera');
  assert.equal(val('wState'),0);
  check(4,1); panelShows('WrongCloth'); assert.equal(val('wInventory'),0);
  check(4); panelShows('GotCloth'); assert.equal(val('wInventory'),1);
  route(32,34,36,19);
  route(36,41,77,54,55,20);
  inspect(); panelShows('GuestStaff');
  route(55,54,6); check(6); panelShows('ReadKitchen');
  route(54,52,50,48,42,43,44,9);
  route(44,45,46,47,49,51,53,8);
  check(8,1); panelShows('WrongOil');
  check(8); panelShows('NeedBottle');
  route(53,51,49,47,46,45,44,9); check(9); assert.equal(val('wBottle'),1);
  route(44,45,46,47,49,51,53,8); check(8); assert.equal(val('wInventory'),2);
  route(53,51,49,47,46,45,44,43,42,76,30,29,28,27,26,25,31,33,35,37,2,1);

  route(2,37,35,33,31,25,26,27,28,29,30,76,42,43,44,45,46,47,78,60,11);
  check(11); panelShows('ReadOld');
  route(60,65,67,22);
  route(67,65,60,61,12,62,23);
  inspect(); panelShows('GuestOld');
  route(62,12,61,60,65,67,69,17,71,72,73);
  go([0],73); run(22); panelShows('NeedBolt');
  route(74,75,70,13); check(13); panelShows('BoltOpen');
  route(70,75,74,73,15); check(15); assert.equal(val('wInventory'),3);
  route(73,72,71,14);
  route(71,17,79,59,58,57,56,55,54,77,41,40,39,38,2,37,0);
  run(24); verifyView(); shot('stage3-return');
  check(0);
  assert.equal(val('wState'),6);
  panelShows('Clear');
  shot('clear');
  console.log('DMG ROM: stamina, spotted warning, fast pursuit, patrol, five-tile vision, T-junction loss, search and hiding, capture/retry, and all three stages through the ending passed.');
})().catch(err => { console.error(err); process.exitCode=1; });
