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
assert.ok(rom.length<=524288);
assert.equal(rom[0x143], 0); // DMG-only flag
assert.equal(rom[0x147], 0x1b); // MBC5 + RAM + battery (no rumble)
assert.equal(rom.length,32768<<rom[0x148]); // power-of-two ROM capacity
assert.equal(rom[0x149], 0x02); // 8 KiB SRAM
let checksum = 0;
for (let i = 0x134; i <= 0x14c; ++i) checksum = (checksum - rom[i] - 1) & 0xff;
assert.equal(rom[0x14d], checksum);
const player = fs.readFileSync(path.join(vendor, 'binjgb-simple.js'), 'utf8');
assert.match(player, /ROM_FILENAME = '\.\/rom\/yomotsu-yadori\.gb'/);
assert.doesNotMatch(player, /pocket.?sweeper/i);
const webDir = path.join(root,'build/web');
const html = fs.readFileSync(path.join(webDir,'index.html'),'utf8');
assert.doesNotMatch(html,/heartbeat(?:-samples|-check)?\.js|capture-sample\.js|hub-bgm\.wav/);
assert.doesNotMatch(player,/GameHeartbeat|stepHeartbeat|_emulator_write_mem|decodeAudioData|createGain/);
for (const asset of ['hub-bgm.wav','heartbeat.js','heartbeat-samples.js','capture-sample.js','heartbeat-check.html','heartbeat-check.js','heartbeat-heavy.js']) {
  assert.equal(fs.existsSync(path.join(webDir,asset)),false,'no replacement asset in published Web build: '+asset);
}
assert.equal((player.match(/createBufferSource\(/g)||[]).length,1,'one PCM output path from emulator');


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
  const pressRaw = key => {
    // Ordinary scripted actions wait for a readable inspection;
    // the explicit rapid-press regression below uses raw joypad edges.
    for(let n=0;['A','B'].includes(key) && [0,2].includes(val('wState')) &&
         !val('wMenu') && (val('wHint')||read(symbol('wHint')+1)) && val('wHintWait') &&
         !val('wFloorOpen') && !val('wPaused');n++){
      assert.ok(n<120,'inspection acknowledgment becomes available');run(1);
    }
    const set = emu['_set_joyp_' + key];
    set(e, 1);
    run(2);
    set(e, 0);
    run(8);
    // Ordinary route steps wait until their one queued direction is accepted;
    // the rapid-input regression below uses raw joypad edges.
    if(val('wMoveQueued')) {
      for(let n=0;val('wMoveQueued');n++){
        assert.ok(n<120,'queued movement is accepted');run(1);
      }
      for(let n=0;val('wLoopPhase')!==0;n++){
        assert.ok(n<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256);
      }
    }
  };
  // Route helpers explicitly acknowledge any outstanding result before
  // moving. Raw presses remain available to verify modal input itself.
  const press = key => {
    if(['right','left','up','down'].includes(key) && [0,2].includes(val('wState')) &&
       !val('wMenu') && !val('wFloorOpen') && !val('wPaused')) {
      for(let n=0;val('wHint') || read(symbol('wHint')+1);n++) {
        assert.ok(n<4,'acknowledge result before moving');
        pressRaw('B');
        if(val('wMenu')) pressRaw('B');
      }
    }
    pressRaw(key);
  };
  run(12);
  assert.equal(read(0xff40) & 0x80, 0x80);
  assert.equal(read(0xff47), 0xe4);
  emu._emulator_write_mem(e,symbol("wState"),6); // isolate raw input from title actions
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
  assert.equal(val('wState'), 7); // title
  assert.equal(val('wLocation'), 80); // first guest room in the hub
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
  const decoder=require('./text_codes.cjs')(rom,romOffset);
  const runtimeReference=fs.readFileSync(path.join(root,'obj/runtime-reference.bin'));
  assert.equal(runtimeReference.length,rom.readUInt16LE(romOffset('DemoGlobalCellCount'))*4*160*16);
  const panel=decoder.panel;
  const panelShows = (name, cursor = null) => {
    const actual = Buffer.from(background().slice(viewTiles));
    const expected = Buffer.from(panel(name));
    if(val('wPopupFlag')) for(let n=0;n<expected.length;n++)if(expected[n]<10)expected[n]+=val('wPopupOutside');
    if (cursor !== null) {
      const index = (2 + cursor * 2) * 20 + 1;
      assert.notEqual(actual[index], expected[index], 'selection marker is visible');
      actual[index] = expected[index];
    }
    if (!actual.equals(expected)) console.log({state:val("wState"), menu:val("wMenu"), timer:val("wTimer"), location:val("wLocation"), facing:val("wFacing"), matching: [...symbols.matchAll(/ DemoText(\w+)$/gm)].map(m=>m[1]).find(x=>{try{return actual.equals(panel(x))}catch{return false}})});
    assert.deepEqual(actual, expected, name);
  };
  const keys = (...sequence) => sequence.forEach(press);
  const mapByte = (name,offset) => read(symbol(name)+offset);
  const mapWord = (name,offset) => mapByte(name,offset) | (mapByte(name,offset+1)<<8);
  const roomExit = cell => mapByte('MapRoomExits',cell);
  const closetFacing = cell => mapByte('MapClosetFacing',cell);
  const hiddenView = cell => mapWord('MapHiddenViews',cell*2);
  const globalId = cell => mapWord('MapGlobalId',cell*2);
  const localId = cell => rom[romOffset('DemoGlobalToLocal')+cell];
  const mapRegion = cell => rom[romOffset('DemoGlobalRegions')+cell];
  const globalCount=rom.readUInt16LE(romOffset('DemoGlobalCellCount'));
  const roomCount=rom[romOffset('DemoRoomCount')];
  const activeNeighbors = () => Uint8Array.from({length:symbol('MapSightNeighbors')-symbol('MapNeighbors')},(_,i)=>mapByte('MapNeighbors',i));
  const loadMapFixture = (region,enemyGlobal=null) => {
    const base=romOffset('MapData'+region), dst=symbol('MapOverlay');
    const n=symbol('MapOverlayEnd')-dst;
    for(let i=0;i<n;i++) emu._emulator_write_mem(e,dst+i,rom[base+i]);
    for(let i=0;i<208;i++) emu._emulator_write_mem(e,symbol('MapWallKinds')+i,rom[base+n+i]);
    setVal('wMapRegion',region);
    if(enemyGlobal!==null && mapRegion(enemyGlobal)!==region) {
      // The old boundary-distance checks intentionally inject a ghost
      // on another region's coordinate plane. Keep this synthetic
      // position out of the active map's sight graph.
      const id=localId(enemyGlobal),xy=romOffset('DemoGlobalXY')+enemyGlobal*2;
      for(let k=0;k<2;k++) emu._emulator_write_mem(e,symbol('MapCrystalXY')+id*2+k,rom[xy+k]);
      for(let k=0;k<4;k++) emu._emulator_write_mem(e,symbol('MapSightNeighbors')+id*4+k,255);
    }
  };
  const staminaRow = amount => {
    const start=romOffset('DemoStaminaRows')+amount*11;
    return rom.subarray(start,start+11);
  };
  const staminaShows = (amount,offset=0) =>
    assert.deepEqual(Buffer.from(background().slice(offset,offset+11)),staminaRow(amount));
  const leaveRoom = () => { face(roomExit(val('wLocation'))); press('up'); };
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
  const menuRooms=[], uniqueRoomMenus=new Set();
  for(let region=0;region<5;region++){
    const base=romOffset('MapData'+region);
    const exits=base+symbol('MapRoomExits')-symbol('MapOverlay');
    const menus=base+symbol('MapLocationTargets')-symbol('MapOverlay');
    const patrol=base+symbol('MapPatrolCount')-symbol('MapOverlay');
    const patrolRooms=Array.from(rom.subarray(patrol+1,patrol+1+rom[patrol]));
    const expectedRooms=[];
    for(let cell=0;cell<symbol('MapClosetFacing')-symbol('MapRoomExits');cell++) if(rom[exits+cell]!==255) {
      menuRooms.push([region,cell]);
      uniqueRoomMenus.add(rom[menus+cell]);
      expectedRooms.push(cell);
      const record=romOffset('ExtraMenuDefinitions')+(rom[menus+cell]-37)*16;
      const closets=base+symbol('MapClosetFacing')-symbol('MapOverlay');
      if(rom[closets+cell]!==255) assert.equal(rom.readUInt16LE(record+3),symbol('HideInCloset'),'every closet is the first target');
      assert.equal(rom[record+2],4,'four targets for room '+region+':'+cell);
      assert.ok([0,1,2,3].every(slot=>rom.readUInt16LE(record+3+2*slot)!==0));
    }
    assert.deepEqual(patrolRooms,expectedRooms,'patrol candidates are precisely the rooms in region '+region);
  }
  assert.equal(menuRooms.length,roomCount);
  assert.equal(roomCount,97);
  assert.equal(uniqueRoomMenus.size,78,'identical room commands share records');
  const routeDistance = () => {
    // Independent shortest path over door/corridor adjacencies.
    const source=val('wEnemy'), target=val('wLocation');
    const queue=[[source,0]];
    const visited=new Set([source]);
    for (const [cell,distance] of queue) {
      if (cell===target) return distance;
      for (const next of activeNeighbors().subarray(cell*4,cell*4+4)) {
        if (next===255 || visited.has(next)) continue;
        visited.add(next);
        queue.push([next,distance+1]);
      }
    }
    return Infinity; // different maps have no shared pursuit route
  };
  const spottedRow=rom.subarray(romOffset('DemoSpottedNotice'),romOffset('DemoSpottedNoticeEnd'));
  const spottedActive=()=>val('wState')===2 && (val('wGhostWarn') || (val('wGhostCount')===2 && val('wGhostWarn2')));
  const spottedX=width-3-spottedRow.length;
  const spottedY=()=>val('wNoiseNotice') ? 6 : 7;
  const spottedNoticeShows=shown=>{
    for(let f=0;f<48;f++){
      const actual=Buffer.from(background().slice(spottedY()*width+spottedX,spottedY()*width+spottedX+spottedRow.length));
      if(actual.equals(spottedRow)===shown)return;
      run(1);
    }
    assert.equal(Buffer.from(background().slice(spottedY()*width+spottedX,spottedY()*width+spottedX+spottedRow.length)).equals(spottedRow),shown,'warning is right-aligned in the illustration');
  };
  const noticeRow=rom.subarray(romOffset('DemoNoiseNotice'),romOffset('DemoNoiseNoticeEnd'));
  const noiseNoticeShows = shown => {
    for(let f=0;f<48;f++){
      const actual=Buffer.from(background().slice(7*width,7*width+noticeRow.length));
      if(actual.equals(noticeRow)===shown)return;
      run(1);
    }
    assert.equal(Buffer.from(background().slice(7*width,7*width+noticeRow.length)).equals(noticeRow),shown,'hearing notice reaches or leaves the display');
  };
  const compassShows = heading => {
    const start=romOffset('DemoCompass')+((heading+[0,2,3,1,0][val('wMapRegion')])%4)*4;
    const expected=rom.subarray(start,start+3);
    let actual=Buffer.from(background().slice(width-3,width));
    // A dirty HUD can be committed on the following VBlank when the
    // previous image has just finished. Verify after at most one frame.
    if(!actual.equals(expected)&&val('wDirty')){
      run(1);
      actual=Buffer.from(background().slice(width-3,width));
    }
    assert.deepEqual(actual,expected);
  };
  const route = (...points) => {
    for (const point of points) {
      assert.notEqual(val('wState'),5,'route must remain alive');
      const from=val('wLocation');
      const direction=activeNeighbors().subarray(from*4,from*4+4).indexOf(point);
      assert.notEqual(direction,-1,'fixture must be a contiguous route: '+from+' → '+point);
      go([direction],point);
      if(roomExit(point)!==255) {
        assert.equal(val('wFacing'),roomExit(point)^2,'entering faces away from the doorway');
      }
    }
  };
  // Resolve the enlarged hub's paths from the native ROM adjacency data,
  // then take every step using ordinary Game Boy inputs.
  const hubRoute = global => {
    assert.equal(val('wMapRegion'),0);
    const target=localId(global),start=val('wLocation');
    const queue=[[start,[]]],seen=new Set([start]), links=activeNeighbors();
    for (const [at,path] of queue) {
      if(at===target){route(...path);return;}
      for(const next of links.subarray(at*4,at*4+4))if(next!==255&&!seen.has(next)){
        seen.add(next);queue.push([next,[...path,next]]);
      }
    }
    assert.fail('No hub route to '+global);
  };
  const check = (cell, choice=0) => {
    assert.equal(val('wLocation'),cell);
    assert.notEqual(roomExit(cell),255);
    inspect(choice);
    // A detailed photo plus its close-up may still be streaming tiles.
    for (let n=0;;n++) {
      // The optimized loop can be sampled just after BuildImage clears
      // wDirty but before it sets wDrawRow to zero. Read a completed tick.
      for(let j=0;val('wLoopPhase')!==0;j++){assert.ok(j<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+128);}
      if(!val('wDirty') && val('wDrawRow')===viewRows+textRows && !val('wRuntimePending')) break;
      assert.ok(n<120,'inspection composition reaches the screen');
      run(1);
    }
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
    const xy=symbol('MapCrystalXY');
    const h=xy+2*val('wLocation');
    const sq=cell=>Math.pow(read(xy+2*cell)-read(h),2)+Math.pow(read(xy+2*cell+1)-read(h+1),2);
    const maskFor=enemy=>{
      const g=xy+2*enemy, x=read(g)-read(h), y=read(g+1)-read(h+1);
      const facing=val('wFacing');
      const forward=[-y,x,y,-x][facing], right=[x,y,-x,-y][facing];
      return sq(enemy)<100 ? [[-1,-1],[1,-1],[-1,1],[1,1]].reduce((bits,[cx,cy],i) =>
        bits | ((!right || cx===Math.sign(right)) && (!forward || cy===-Math.sign(forward)) ? 1<<i : 0),0) : 0;
    };
    const mask1=maskFor(val('wEnemy'));
    const mask2=val('wGhostCount')===2 && val('wGhostMode2') ? maskFor(val('wEnemy2')) : 0;
    const rendered=crystalSprites();
    const all=mask1|mask2;
    // Either individual phase can lag its WRAM value during the OAM swap.
    assert.ok([0,mask1,mask2,all].some(bright=>rendered.every((tile,i)=>
      tile===crystalTiles[i+((bright>>i)&1 ? 4 : (all>>i)&1 ? 8 : 0)])),
      'orb shows both bearings with OR-composited bright phases');
  };
  const verifyView = () => {
    const viewIndex = () => val('wViewActive')+(read(symbol('wViewActive')+1)<<8);
    const intro = val('wState')===4;
    const caught = val('wState')===5;
    const room = roomExit(val('wLocation'))!==255;
    const hidden = val('wState')===3;
    const targets = mapWord('MapRoomSubjectViews',2*val('wLocation'));
    const hint = val('wHint') || read(symbol('wHint')+1);
    const apparatusMenu = val('wMenu') === 37 + uniqueRoomMenus.size + 2 + val('wPuzzleMenuId');
    const diaryMenu = val('wMenu') === 37 + uniqueRoomMenus.size + 1;
    let subject=targets && val('wRoomSubject') && ((hint && !val('wMenu')) || apparatusMenu || diaryMenu) && !val('wPaused')
      ? rom.readUInt16LE(targets+(val('wRoomSubject')-1)*2) : 0;
    if(subject && val('wMapRegion')===4 && val('wLocation')===98 && val('wRoomSubject')===1 && (read(symbol('wPuzzleBits')+1)&4)) subject=rom.readUInt16LE(romOffset('DemoRitePlacedView'));
    // Opening conversation uses the existing host target portrait,
    // and wake uses the same room pose shown during exploration.
    if(intro && val('wIntroPage')>0){
      const hostTargets=mapWord('MapRoomSubjectViews',2*localId(81));
      subject=rom.readUInt16LE(hostTargets);
    }
    const pose=caught ? globalCount*4+4 :
                  hidden ? hiddenView(val('wLocation')) :
                  subject || globalId(val('wLocation'))*4+val('wFacing');
    // A rapid turn/step can leave one picture in the middle of a VRAM
    // transfer. Bound the wait, then verify the exact pose and art bytes.
    for(let f=0; f<120 && viewIndex()!==pose; f++) run(1);
    const i=viewIndex();
    assert.equal(i,pose,'the latest pose reaches the screen');
    const popup=!!subject && subject>globalCount*4+4;
    const base=popup?globalId(val('wLocation'))*4+val('wFacing'):i;
    if(base<globalCount*4){
      assert.equal(val('wRuntimeError'),0,'runtime components all resolve');
      const screen=Buffer.from(background().slice(0,viewTiles));
      const artBase=(read(0xff40)&16)?0x8000:0x9000;
      const indexOffset=popup?val('wPopupOutside'):0;
      const readTile=t=>Buffer.from(Array.from({length:16},(_,n)=>read((t<128?artBase+t*16:0x8800+(t-128)*16)+n)));
      const decodePopup=()=>{
        let p=romOffset('DemoView'+subject)+160,result=[];
        while(rom[p]){
          const code=rom[p++];
          if(code===127){const bank=rom[p++], at=rom[p++]|(rom[p++]<<8);const pos=bank*16384+at-16384;result.push(...rom.subarray(pos,pos+16));}
          else if(code<127){for(let j=0;j<code;j++)result.push(rom[p++]);}
          else{const dist=rom[p++];for(let j=0;j<(code&127)+3;j++)result.push(result.at(-dist));}
        }
        return Buffer.from(result);
      };
      const popupArt=popup?decodePopup():null;
      const popupMap=popup?rom.subarray(romOffset('DemoView'+subject),romOffset('DemoView'+subject)+160):null;
      const common=romOffset('DemoCommon');
      for(let n=0;n<160;n++){
        const x=n%20,y=Math.floor(n/20);
        if(y===0&&(x<11||x>=17))continue; // live HUD
        if(y===7&&x<noticeRow.length&&val('wNoiseNotice')) { assert.equal(screen[n],noticeRow[x]); continue; }
        if(spottedActive()&&y===spottedY()&&x>=spottedX&&x<spottedX+spottedRow.length) { assert.equal(screen[n],spottedRow[x-spottedX]); continue; }
        let expected;
        if(popup&&x>=6&&x<14&&y>=1&&y<7){
          const t=popupMap[n];expected=t<128?popupArt.subarray(t*16,t*16+16):rom.subarray(common+(t-128)*16,common+(t-128)*16+16);
        }else{
          expected=runtimeReference.subarray((base*160+n)*16,(base*160+n+1)*16);
        }
        assert.deepEqual(readTile(screen[n]),expected,'runtime scene '+base+', tile '+n);
      }
      verifyCrystal();
      return;
    }
    const address=romOffset('DemoView'+base);
    const expected=Buffer.from(rom.subarray(address,address+viewTiles));
    let offset=0;
    if(popup){
      offset=rom[romOffset('DemoViewOutsideCounts')+base];
      assert.equal(val('wPopupOutside'),offset);
      const overlay=romOffset('DemoView'+subject);
      for(let y=1;y<7;y++)for(let x=6;x<14;x++){
        const pos=y*width+x,t=rom[overlay+pos];
        expected[pos]=t<128?t+offset:t;
      }
    }
    const heading=val('wFacing');
    const hud=romOffset('DemoCompass')+((heading+[0,2,3,1,0][val('wMapRegion')])%4)*4;
    if (!intro && !caught) expected.set(rom.subarray(hud,hud+3),width-3);
    if ([0,2,3].includes(val('wState'))) {
      // Stamina can regenerate while the already-selected view's HUD
      // is still being refreshed. Wait for that exact HUD to catch up.
      for(let f=0; f<24 && !Buffer.from(background().slice(0,11)).equals(staminaRow(val('wStamina'))); f++) run(1);
      expected.set(staminaRow(val('wStamina')),0);
      if(val('wNoiseNotice'))expected.set(noticeRow,7*width);
      if(spottedActive())expected.set(spottedRow,spottedY()*width+spottedX);
    }
    assert.deepEqual(Buffer.from(background().slice(0,viewTiles)),expected);
    const artBase=(read(0xff40)&16)?0x8000:0x9000;
    const decodeArt=view=>{
      const expectedArt=[];
      for(let p=romOffset('DemoView'+view)+viewTiles;rom[p];) {
        const code=rom[p++];
        if(code===127) {
          const bank=rom[p++], at=rom[p++]|(rom[p++]<<8);
          const start=bank*0x4000+at-0x4000;
          assert.ok(bank>0 && at>=0x4000 && at+16<=0x8000);
          for(let j=0;j<16;j++) expectedArt.push(rom[start+j]);
        } else if(code<127) {for(let j=0;j<code;j++)expectedArt.push(rom[p++]);}
        else {
          const distance=rom[p++];
          assert.ok(distance>0 && distance<=expectedArt.length);
          for(let j=0;j<(code&127)+3;j++)expectedArt.push(expectedArt.at(-distance));
        }
      }
      assert.equal(expectedArt.length,rom[romOffset('DemoViewCounts')+view]*16);
      return expectedArt;
    };
    const expectedArt=popup?[...decodeArt(base).slice(0,offset*16),...decodeArt(subject)]:decodeArt(i);
    for(let n=0;n<expectedArt.length;n++)assert.equal(read(artBase+n),expectedArt[n]);
    verifyCrystal();
  };
  assert.equal(val('wHasCrystal'),0);
  panelShows('Title',0); shot('title');
  keys('down','A'); run(24); panelShows('TitleNoSave',1);
  keys('up','A'); run(24);
  panelShows('IntroWake'); verifyView(); shot('intro-empty-room');
  for(const key of ['up','down','left','right']) {pressRaw(key);run(24);panelShows('IntroWake');assert.equal(val('wIntroPage'),0);}
  for(const name of ['IntroHost','IntroThreat','IntroReturn','IntroCrystal','IntroMap']) {
    press('B'); run(24); panelShows(name);
    assert.equal(val('wLocation'),80,'dialogue stays in the hub guest room');
    assert.equal(val('wFacing'),(roomExit(80)+2)%4,'dialogue uses the exploration orientation');
    verifyView();
    if (name==='IntroHost') shot('intro-host');
  }
  press('A'); run(24);
  panelShows('Arrival80'); verifyView();
  assert.equal(val('wHasCrystal'),1,'the innkeeper gives the crystal before exploration');
  assert.equal(val('wFacing'),2,'the starting room is also viewed away from its entrance');
  shot('starting-room-south');
  for (let turn=0; turn<4; turn++) {
    press('right'); run(24); verifyView();
    shot('starting-room-heading-'+val('wFacing'));
  }
  assert.equal(val('wFacing'),2);
  assert.equal(val('wGhostMode'),0,'the hub starts safe');
  inspect(0); run(24); panelShows('Diary',1); verifyView();
  assert.equal(val('wRoomSubject'),1,'desk art remains visible while choosing whether to record');
  assert.equal(val('wPopupFlag'),1,'the diary choices overlay the desk inspection picture');
  shot('diary-desk-choices');
  press('A'); run(24); panelShows('DiarySaved');
  for (const [target,text] of [[1,'Screen'],[3,'Scroll']]) {
    check(80,target); panelShows(text); verifyView();
    const active=read(symbol('wViewActive'))+(read(symbol('wViewActive')+1)<<8);
    assert.notEqual(active,80*4+val('wFacing'),'the fixture inspection gets its own view');
  }
  press('right'); run(24); verifyView();
  press('left'); run(24); verifyView();

  const sight = rom.subarray(romOffset('DemoSightNeighbors'),romOffset('DemoSightNeighbors')+neighbors.length);
  const setupGhost = (hero, enemy, heading, goal=79, timer=220, mode=1) => {
    // Change test state while the game is waiting for VBlank, never
    // halfway through a read/modify/write sequence in UpdateDemo.
    for (let guard=0; val('wLoopPhase')!==0; guard++) {
      assert.ok(guard<1000);
      emu._emulator_run_until_f64(e, emu._emulator_get_ticks_f64(e)+256);
    }
    loadMapFixture(mapRegion(hero),enemy);
    hero=localId(hero); enemy=localId(enemy); goal=localId(goal);
    for (const [name,value] of Object.entries({wLocation:hero, wFacing:0, wEnemy:enemy,
        wGhostCount:1,wGhostMode2:0,wGhostWarn2:0,wGhostMode:mode, wGhostFacing:heading, wGhostGoal:goal, wTimer:timer, wMenu:0,
        wState:mode===1 ? 0 : 2, wRoomSubject:0, wHint:0, wHintWait:0, wGhostRng:113, wDirty:1, wGhostWarn:0, wNoiseNotice:0, wCreakReady:0, wStamina:10, wStaminaWait:0})) setVal(name,value);
    emu._emulator_write_mem(e,symbol('wHint')+1,0);
  };

  const waitCaughtReady = () => {
    for(let n=0;val('wCaughtWait') || val('wDrawRow')!==viewRows+textRows || val('wDirty');n++){
      assert.ok(n<260,'capture prompt becomes ready'); run(1);
    }
    assert.equal(val('wState'),5);
  };

  // SELECT opens a floor map without moving the player. The cursor
  // moves independently while pursuit timers continue to run.
  const checkFloor = (region,expectedPlace,move='right') => {
    const location=val('wLocation'), facing=val('wFacing'), timer=val('wTimer');
    const stamina=val('wStamina');
    press('select'); run(36);
    assert.equal(val('wFloorOpen'),1);
    assert.equal(val('wFloorX'),val('wFloorPlayerX'));
    assert.equal(val('wFloorY'),val('wFloorPlayerY'));
    assert.ok(!region || val('wTimer')<timer,'map keeps the ghost timer running');
    assert.ok(!region || val('wStamina')>stamina,'map keeps stamina recovery running');
    const cursorTimer=val('wTimer');
    const tiles=Buffer.from(background());
    const title=romOffset('FloorTitle'+region);
    const label=romOffset('FloorName'+val('wFloorName'));
    assert.equal(label,romOffset(expectedPlace),'cursor starts on the expected room label');
    const roomDigits=[...tiles.subarray(width*17,width*18)].filter(t=>t<10);
    assert.ok(roomDigits.length,'a guest room label contains an Arabic number');
    for (const digit of roomDigits) {
      const artAddr=(read(0xff40)&16 ? 0x8000 : 0x9000)+digit*16;
      assert.notEqual(read(artAddr),0,'visible numeral uses a loaded map glyph');
    }
    for (const r of [0,1]) {
      assert.deepEqual(tiles.subarray(r*width,r*width+18),
                       decoder.readRow(title,false).row.subarray(r*width,r*width+18));
    }
    const northMark=[[0x22,0x32,0x2a,0x26,0x22,0,0x08,0x08],
                     [0x18,0x28,0x28,0x48,0x7f,0x08,0x08,0x08]];
    for (const [r,bitmap] of northMark.entries()) {
      const northTile=tiles[r*width+18];
      const northAddr=(read(0xff40)&16) ? 0x8000+northTile*16
          : 0x9000+((northTile<<24)>>24)*16;
      for (const [y,row] of bitmap.entries()) {
        assert.equal(read(northAddr+y*2),row,'the map shows an N over the four-shaped north mark');
        assert.equal(read(northAddr+y*2+1),row);
      }
    }
    assert.deepEqual(tiles.subarray(width*16,width*18),decoder.readRow(label,false).row);
    // The map captions have no dialogue-frame fragments at the edges.
    const mapBlank=tiles[width*2];
    for (const row of [0,1,16,17]) {
      assert.equal(tiles[row*width],mapBlank,'blank left caption margin');
      assert.equal(tiles[row*width+width-1],mapBlank,'blank right caption margin');
    }
    const x=val('wFloorX');
    press(move); run(18);
    assert.notEqual(val('wFloorX'),x);
    assert.equal(val('wLocation'),location,'cursor is not player movement');
    assert.equal(val('wFacing'),facing);
    assert.ok(!region || val('wTimer')<cursorTimer,'cursor input does not stop the timer');
    const movedLabel=romOffset('FloorName'+val('wFloorName'));
    assert.notEqual(movedLabel,label);
    assert.deepEqual(Buffer.from(background().slice(width*16,width*18)),
                     decoder.readRow(movedLabel,false).row);
    const cursorX=val('wFloorLeft')+(val('wFloorX')-val('wFloorScrollX'))*8+4;
    const cursorY=val('wFloorTop')+(val('wFloorY')-val('wFloorScrollY'))*8+12;
    for (const [i,dx,dy,flip] of [[0,0,0,0],[1,9,0,0x20],[2,0,9,0x40],[3,9,9,0x60]]) {
      assert.equal(read(0xfe00+44+4*i),cursorY+dy);
      assert.equal(read(0xfe00+45+4*i),cursorX+dx);
      assert.equal(read(0xfe00+47+4*i),flip);
    }
    shot('floor-map-'+region);
    press(region ? 'select' : 'B'); run(36);
    assert.equal(val('wFloorOpen'),0);
    assert.equal(read(0xfe00+44),0,'no map cursor remains after closing');
    verifyView();
  };
  checkFloor(0,'FloorTestHubStart');
  setupGhost(0,37,2,2,245);
  setVal('wStamina',8);
  setVal('wStaminaWait',5);
  checkFloor(1,'FloorTestFirstGuest');

  // The same numbered guest room must display the same label regardless
  // of wing. These are the actual map screens, not just source strings.
  let sharedGuestFive;
  for (const hero of [102,159,14]) {
    setupGhost(hero,hero,2,hero,245);
    setVal('wGhostCount',0); setVal('wGhostMode',0);
    press('select'); run(36);
    assert.equal(val('wFloorOpen'),1);
    const label=Buffer.from(background().slice(width*16,width*18));
    if(!sharedGuestFive) sharedGuestFive=label;
    else assert.deepEqual(label,sharedGuestFive,'guest room 5 has one name in every wing');
    if(hero===14) shot('floor-map-old-guest-five');
    press('B'); run(36);
    assert.equal(val('wFloorOpen'),0);
  }

  // On open, place the player at the center where possible and pin
  // the window to the map edges otherwise. The cursor starts there too.
  for (const hero of [80, 4,116,3, 319,176,8, 282,236,11, 321,294,317]) {
    setupGhost(hero,hero,2,hero,245);
    setVal('wGhostCount',0); setVal('wGhostMode',0);
    press('select'); run(36);
    assert.equal(val('wFloorOpen'),1);
    for (const [axis,dimension,shown,origin,oamBias,oamOffset] of [
        ['X','Width',19,'Left',8,1],
        ['Y','Height',13,'Top',16,0]]) {
      const coordinate=val('wFloorPlayer'+axis);
      const maxScroll=Math.max(0,val('wFloor'+dimension)-shown);
      const start=Math.max(0,Math.min(coordinate-Math.floor(shown/2),maxScroll));
      assert.equal(val('wFloor'+axis),coordinate,'cursor starts at the player');
      assert.equal(val('wFloorScroll'+axis),start,`initial map scroll ${hero}/${axis}`);
      assert.equal(read(symbol('wFloorOAM')+oamOffset),val('wFloor'+origin)+(coordinate-start)*8+oamBias,
                   'player arrow is drawn on the correct cell');
    }
    press('B'); run(36);
    assert.equal(val('wFloorOpen'),0);
  }

  // Sweep both the tall guest map and the wide kitchen map. A single
  // press pans one whole background cell at the edge, never the player.
  for (const [hero,enemy,goal,axis,minus,plus,shown] of [
      [0,37,2,'Y','up','down',13], [6,10,10,'X','left','right',19]]) {
    setupGhost(hero,enemy,2,goal,245);
    setVal('wGhostCount',0); setVal('wGhostMode',0);
    const location=val('wLocation');
    press('select'); run(36);
    const max=val('wFloor'+(axis==='Y'?'Height':'Width'))-1;
    assert.ok(max>=shown);
    const cursorStart=val('wFloor'+axis);
    for (let n=0;n<cursorStart;n++) press(minus);
    run(36);
    assert.equal(val('wFloorScroll'+axis),0);
    const startView=val('wViewActive');
    for (let n=0;n<max;n++) {
      press(plus);
      assert.equal(val('wFloor'+axis),n+1);
    }
    run(48);
    assert.equal(val('wFloorScroll'+axis),max-shown+1);
    assert.notEqual(val('wViewActive'),startView,'scroll loads a different viewport');
    assert.equal(val('wLocation'),location);
    shot('floor-pan-'+axis);
    press('B'); run(36);
    assert.equal(val('wFloorOpen'),0);
  }

  // Successful steps select the cue for the traversed boundary, from
  // either side of a room, without affecting the ghost-noise mechanic.
  const movementCue=(from,heading,to,name,region=mapRegion(to))=>{
    setupGhost(from,from,0,from,245);
    setVal('wGhostCount',0); setVal('wGhostMode',0);
    setVal('wFacing',heading);
    if(name==='WoodSliderSound') setVal('wClosetOpened',1);
    // This fixture swaps map RAM directly; give the actual game loop a
    // VBlank to apply the region's BGM and finish the previous upload.
    run(45);
    if(mapRegion(from)===0) assert.equal(val('wHubNative'),1,'hub music active before traversal');
    // The synthetic fixture may replace the previous pose mid-upload.
    // Wait for the real move to be accepted, then examine its exact cue.
    emu._set_joyp_up(e,1);
    for(let i=0;i<120&&!val('wMoveSoundFrames');i++) run(1);
    assert.equal(val('wLocation'),localId(to));
    assert.equal(val('wMapRegion'),region);
    const next=val('wMoveSoundNext')+(read(symbol('wMoveSoundNext')+1)<<8);
    const cue=symbol(name);
    assert.ok(next===cue+3 || next===cue+6,name+' triggered');
    assert.ok(val('wMoveSoundFrames')>0);
    assert.ok(read(0xff26)&8,'CH4 is producing the movement cue');
    assert.ok((read(0xff21)>>4)>=5,'movement effects use the louder envelope');
    assert.equal(val('wActionNoise'),0);
    if(region===0) assert.equal(val('wHubNative'),1,'BGM continues during a movement cue');
    emu._set_joyp_up(e,0); run(16);
    assert.equal(val('wMoveSoundFrames'),0);
    assert.equal(read(0xff21),0,'movement cue silences CH4 when it ends');
  };
  movementCue(83,0,333,'FootstepSound');
  movementCue(80,0,337,'FusumaSound');
  movementCue(337,2,80,'FusumaSound');
  movementCue(338,2,81,'WoodDoorSound');
  movementCue(152,2,162,'WoodSliderSound');
  movementCue(82,0,318,'WoodDoorSound');
  setVal('wClosetOpened',0);
  for (const [from,heading,key,stamina] of [
      [82,0,'right',10], [84,1,'up',10], [80,0,'up',0], [152,2,'up',10]]) {
    setupGhost(from,from,0,from,245);
    setVal('wGhostCount',0); setVal('wGhostMode',0);
    setVal('wFacing',heading);
    run(45); // finish fixture redraw before testing a blocked movement
    setVal('wStamina',stamina);
    setVal('wStaminaWait',20); setVal('wReturned',0);
    press(key);
    assert.equal(val('wLocation'),localId(from));
    assert.equal(val('wMoveSoundFrames'),0,'turns and blocked steps are silent');
    assert.equal(read(0xff21),0);
  }

  // A ghost can reach and capture the stationary player while the map
  // is open; only the map input is modal, not the world simulation.
  setupGhost(1,2,1,1,64,3);
  press('select'); run(36);
  assert.equal(val('wFloorOpen'),1);
  assert.equal(val('wState'),2);
  run(65);
  assert.equal(val('wEnemy'),1,'the ghost moves while the map is open');
  assert.equal(val('wState'),5,'capture still occurs while viewing the map');
  assert.equal(val('wFloorOpen'),0,'capture dismisses the map');
  assert.equal(val('wFloorRendering'),0,'the map overlay is no longer rendering');
  waitCaughtReady(); press('A'); run(36); // Dismiss the capture screen and stop its sound.

  // Confirm, then mash before the response has actually reached the
  // screen. Edges during the render and visible grace must be lost.
  const mashInspection = () => {
    const boundary=()=>{
      for(let n=0;val('wLoopPhase')!==0;n++){
        assert.ok(n<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256);
      }
    };
    boundary();
    emu._set_joyp_A(e,1); run(1); boundary();
    assert.equal(val('wMenu'),0);
    assert.ok(val('wHintWait')>0);
    emu._set_joyp_A(e,0); run(1); boundary();
    for (let i=0;i<4;i++) {
      const key=i%2?'B':'A';
      emu['_set_joyp_'+key](e,1); run(1); boundary();
      assert.equal(val('wMenu'),0,'early A/B cannot dismiss inspection');
      emu['_set_joyp_'+key](e,0); run(1); boundary();
    }
    emu._set_joyp_A(e,1); run(1); boundary();
    assert.equal(val('wMenu'),0);
    for(let n=0; val('wHintWait'); n++) {
      assert.ok(n<120,'inspection eventually becomes readable'); run(1); boundary();
      assert.equal(val('wMenu'),0,'holding A during the grace does not dismiss the response');
    }
    run(2);
    emu._set_joyp_A(e,0); run(1); boundary();
  };

  // Button-driven room noise: LFSR seed 2 gives a hearing roll of 1;
  // seed 113 gives a miss. The warning leaves time to react even nearby.
  setupGhost(1,2,1,41,245);
  setVal('wGhostRng',2);
  keys('A','A','down','up');
  assert.equal(val('wGhostRng'),2,'opening and moving through menus is quiet');
  keys('B','B');
  assert.equal(val('wGhostMode'),1,'cancelling is quiet');
  press('right');
  assert.equal(val('wGhostRng'),2,'turning is quiet');
  keys('A','A');
  emu._set_joyp_A(e,1);
  run(2);
  assert.equal(val('wMoveSoundFrames')|val('wMoveSoundPending'),0,'inspecting does not trigger the noise channel');
    if (read(0xff26)&8) assert.ok(val('wHeartSoundFrames')>0,'only the distance-controlled heartbeat may sound');
  emu._set_joyp_A(e,0);
  run(22);
  assert.equal(val('wGhostMode'),3,'heard from the doorstep: last-known room pursuit');
  assert.equal(val('wGhostGoal'),1);
  assert.equal(val('wGhostWarn'),1);
  assert.equal(val('wEnemy'),2);
  assert.ok(val('wNoiseNotice')>0); noiseNoticeShows(true); spottedNoticeShows(true);
  const noiseWarning=val('wTimer');
  run(noiseWarning-1);
  assert.equal(val('wEnemy'),2,'hearing does not cause instant capture');
  run(2);
  assert.equal(val('wEnemy'),1);
  assert.equal(val('wState'),5,'an unhidden player is caught after the warning');

  setupGhost(1,37,3,41,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostWarn'),1,'a diagonal ghost within two tiles warns');
  setupGhost(1,38,1,41,245);
  inspect(0);
  assert.equal(val('wGhostWarn'),0,'a missed roll does not cause a warning');
  assert.equal(val('wGhostGoal'),41,'a missed roll preserves the patrol route');
  assert.equal(val('wNoiseNotice'),0); noiseNoticeShows(false);

  // The new threshold is exactly 24 of the 255 nonzero LFSR states.
  setupGhost(1,41,1,40,245);
  setVal('wGhostRng',48); // next roll = 24, highest successful roll
  inspect(0);
  assert.equal(val('wGhostRng'),24);
  assert.equal(val('wGhostMode'),5,'roll 24 attracts the patrol');
  assert.ok(val('wNoiseNotice')>0); noiseNoticeShows(true);
  setupGhost(1,41,1,40,245);
  setVal('wGhostRng',50); // next roll = 25, first unsuccessful roll
  inspect(0);
  assert.equal(val('wGhostRng'),25);
  assert.equal(val('wGhostMode'),1,'roll 25 preserves the patrol');
  assert.equal(val('wGhostGoal'),40);
  assert.equal(val('wNoiseNotice'),0); noiseNoticeShows(false);

  setupGhost(1,41,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),5,'a heard action within five straight-line tiles attracts the patrol');
  assert.equal(val('wGhostGoal'),1,'distant hearing targets the sound source inside the room');
  assert.ok(val('wNoiseNotice')>0); noiseNoticeShows(true);
  assert.equal(val('wGhostWarn'),0);
  assert.equal(val('wState'),0);
  for (const expected of [40,39,38,2]) {
    run(val('wTimer'));
    assert.equal(val('wEnemy'),expected);
    assert.equal(val('wGhostGoal'),1,'the source remains the destination, including at the doorway');
  }
  assert.equal(val('wGhostMode'),5,'the ghost does not stop to listen at the entrance');
  assert.equal(val('wNoiseNotice'),0); noiseNoticeShows(false);
  run(val('wTimer')-1);
  assert.equal(val('wEnemy'),2);
  run(2);
  assert.equal(val('wEnemy'),1,'the ghost enters the noisy room');
  assert.equal(val('wState'),5,'remaining unhidden in the noisy room leads to capture');

  // A distant noise also reaches a room with a closet. Taking cover
  // does not change the original sound source, but prevents capture.
  setupGhost(0,41,1,40,245);
  setVal('wGhostRng',2);
  inspect(1);
  assert.equal(val('wGhostMode'),5);
  assert.equal(val('wGhostGoal'),0);
  keys('A','A','A');
  assert.equal(val('wState'),3,'player hides using the real closet command');
  for(let n=0;val('wEnemy')!==0;n++){
    assert.ok(n<10,'ghost reaches the original source');
    run(val('wTimer'));
    assert.equal(val('wGhostGoal'),0);
  }
  assert.equal(val('wGhostMode'),6,'the ghost listens at the sound source');
  assert.equal(val('wState'),3,'the ghost cannot catch a hidden player');
  run(val('wTimer')-1);
  assert.equal(val('wEnemy'),0);
  run(2);
  assert.equal(val('wGhostMode'),1,'normal patrol resumes');
  assert.notEqual(val('wGhostGoal'),0,'the next patrol excludes its current room');

  // A later movement does not move the sound source. A ghost that
  // cannot see the player continues toward the recorded room.
  setupGhost(1,121,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostGoal'),1);
  face(roomExit(1));press('up');
  assert.equal(val('wLocation'),2,'player leaves the noisy room');
  assert.equal(val('wGhostMode'),5,'the distant ghost still investigates');
  assert.equal(val('wGhostGoal'),1,'investigation does not follow the moving player');

  // A wall can make the shortest walking route longer than the sound radius.
  setupGhost(1,104,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),3,'two straight-line tiles through a wall reveals the room');
  assert.equal(val('wGhostGoal'),1);
  setupGhost(1,36,0,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),5,'six walking tiles but sqrt(20) straight-line tiles attracts');
  assert.equal(val('wGhostGoal'),1);
  setupGhost(1,26,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),5,'exactly five straight-line tiles attracts even across the courtyard');
  assert.equal(val('wGhostGoal'),1);
  setupGhost(1,25,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),5,'sqrt(26) tiles is inside the shared heartbeat and hearing radius');
  assert.equal(val('wGhostGoal'),1);
  setupGhost(1,121,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),5,'exactly six straight-line tiles attracts');
  assert.equal(val('wGhostGoal'),1);
  setupGhost(1,120,1,40,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wGhostMode'),1,'sqrt(37) tiles exceeds both radii');
  assert.equal(val('wNoiseNotice'),0); noiseNoticeShows(false);
  assert.equal(val('wGhostGoal'),40);
  // A normal object inspection in an active wing remains readable
  // despite crystal redraws. The patrol timer continues through the lock.
  setupGhost(1,41,1,40,245);
  keys('A','A'); run(24);
  const inspectTimer=val('wTimer');
  mashInspection(); panelShows('ReadRoom'); verifyView();
  assert.ok(val('wTimer')<inspectTimer,'inspection protection does not pause the patrol');
  press('A'); run(24); panelShows('RoomCommands',0);

  setupGhost(0,37,0,41,245);
  setVal('wGhostRng',2);
  inspect(0);
  assert.equal(val('wState'),3,'the player is actually hidden');
  assert.equal(val('wGhostRng'),2,'entering the closet is quiet');

  // Check real OAM across the current map's longest unobstructed corridor.
  const spiritOam = () => Buffer.from(Array.from({length:24},(_,i)=>read(0xfe10+i)));
  const checkSpirit = (hero,enemy,facing,depth,ghostFacing=facing) => {
    setupGhost(hero,enemy,ghostFacing,79,245);
    const spritePose=depth ? 1+(depth-1)*4+((ghostFacing-facing+4)%4) : 0;
    setVal('wFacing',facing);
    run(28);
    const pose=hero*4+facing,view=()=>val('wViewActive')+(read(symbol('wViewActive')+1)<<8);
    for(let f=0;f<120&&(view()!==pose||val('wSpiritActive')!==spritePose);f++)run(1);
    assert.equal(view(),pose,'runtime corridor reaches the requested pose');
    assert.equal(val('wSpiritActive'),spritePose,'rendered ghost is at expected depth and relative facing');
    background(); // OAM is readable in VBlank; mode 2/3 reads return $ff
    const a = romOffset('DemoSpiritSprites')+spritePose*24;
    const oam = spiritOam();
    assert.deepEqual(oam,rom.subarray(a,a+24),'projection reaches the real sprite table');
    if (!depth) return 0;
    assert.ok(read(0xff40)&2,'the ghost also enables sprites when the orb is off');
    const ys=[];
    for(let i=0;i<24;i+=4) {
      const y=oam[i]-16;
      if(y<0) continue;
      const tile=oam[i+2];
      for(let row=0;row<8;row++) {
        const addr=0x8000+tile*16+row*2;
        if(read(addr)|read(addr+1)) ys.push(y+row);
      }
    }
    assert.ok(ys.length>0 && ys.every(y=>y>=0&&y<64),'the ghost stays in the 3D picture');
    return Math.max(...ys)-Math.min(...ys)+1;
  };
  const spiritHeights=[26,27,28,29].map((enemy,i)=>{
    const height = checkSpirit(25,enemy,1,i+1);
    shot('ghost-depth-'+(i+1));
    return height;
  });
  assert.ok(spiritHeights.every((height,i)=>!i||height<spiritHeights[i-1]),
            'each step farther visibly shrinks the sprite');
  // The longest corridor has twelve unobstructed cells, but spirits
  // disappear after the same fourth-cell distance as the far-door switch.
  const longRay=[184,181,178,175,171,167,165,59,53,51,49,47];
  for (let i=0;i<4;i++){
    const poses=[];
    for(let heading=0;heading<4;heading++){
      checkSpirit(198,longRay[i],0,i+1,heading);
      poses.push(spiritOam().toString('hex'));
      shot('ghost-distance-'+(i+1)+'-heading-'+heading);
    }
    assert.equal(new Set(poses).size,4,'all four facing poses differ at distance '+(i+1));
  }
  for(const i of [4,5,11])checkSpirit(198,longRay[i],0,0);
  checkSpirit(2,1,2,0);    // door physically connects the cells but blocks line of sight
  checkSpirit(2,26,0,0);   // aligned at a distance but separated by a wall
  checkSpirit(25,26,0,0);  // turning away clears the last OAM pose

  // Stress the capture swap with a live six-entry ghost and a frame
  // where the last three background rows coincide with four art tiles.
  checkSpirit(25,26,1,1);
  // The sprite sample above occurs in VBlank, potentially before or
  // after UpdateDemo. Inject contact at the world-loop boundary instead.
  for(let n=0;val('wLoopPhase')!==0;n++){assert.ok(n<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+128);}
  const contactSerial=val('wGameTickSerial');
  setVal('wEnemy',25);
  for(let n=0;val('wGameTickSerial')===contactSerial||val('wLoopPhase')!==0;n++){
    assert.ok(n<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+128);
  }
  assert.equal(val('wState'),5,'contact entered the capture screen on the next game tick');
  assert.equal(read(0xff26)&0x0b,0x0b,'native capture starts both detuned notes and the impact, not heartbeat');
  assert.equal(read(0xff1c)&0x60,0,'heartbeat is muted on capture');
  for (let f=0; f<18 && val('wSpiritDepth')!==0; f++) run(1);
  assert.equal(val('wSpiritDepth'),0,'capture wants the old sprite removed');
  for (let g=0; read(0xff44)<80 || read(0xff44)>90; g++) {
    assert.ok(g<310);
    emu._emulator_run_until_f64(e, emu._emulator_get_ticks_f64(e)+256);
  }
  setVal('wDrawRow',15);
  setVal('wUploadLeft',4);
  run(1);
  assert.equal(val('wDrawRow'),19,'row copies leave the swap for a fresh VBlank');
  assert.equal(val('wSpiritActive'),1,'no OAM commit on the final upload frame');
  run(3);
  assert.equal(val('wSpiritActive'),0);
  background();
  assert.deepEqual(spiritOam(),Buffer.alloc(24),'all ghost sprites are actually cleared before the capture screen is committed');
  waitCaughtReady();
  press('A'); run(30);
  assert.equal(val('wLocation'),80,'capture restores the diary in the first guest room');
  assert.equal(read(0xff26)&8,0,'capture impact stops on retry');
  assert.equal(val('wHubNative'),1,'the two pulse channels now play the hub BGM');
  panelShows('Arrival80');
  background();
  assert.deepEqual(spiritOam(),Buffer.alloc(24),'retry leaves no stale ghost for the next crystal-ball view');

  // The preceding OAM stress test deliberately changes upload counters.
  // Exercise the new lockout again from an ordinary, unmodified capture.
  setupGhost(25,26,1,25,245,1);
  run(30); verifyView();
  setVal('wEnemy',25); run(1);
  assert.equal(val('wState'),5);
  // Once the close-up is visible, confirm the first message has no
  // retry text and that mashing any button cannot skip or pause it.
  verifyView(); panelShows('CaughtWait'); run(1); shot('caught-wait');
  const waitStart=val('wCaughtWait');
  assert.ok(waitStart>=70 && waitStart<=90,'full hold starts at the image swap');
  for (const key of ['A','A','start','select','up','down','left','right','B']) {
    const set = emu['_set_joyp_' + key];
    set(e,1); run(2); set(e,0); run(2);
  }
  assert.equal(val('wState'),5); assert.equal(val('wPaused'),0); assert.equal(val('wFloorOpen'),0);
  assert.ok(val('wCaughtWait')>0); panelShows('CaughtWait');
  // Hold A across the moment the prompt is shown. It must not retry
  // until released and pressed again, even after the image is ready.
  emu._set_joyp_A(e,1);
  waitCaughtReady(); panelShows('Caught'); run(1); shot('caught-ready');
  run(12); assert.equal(val('wState'),5,'held A cannot dismiss ready capture');
  emu._set_joyp_A(e,0); run(2);
  press('A'); run(30);
  assert.equal(val('wState'),0);
  assert.equal(val('wLocation'),80);

  const setPulse = (frames=0) => {
    setVal('wCrystalFrame',frames);
    setVal('wCrystalDim',0);
    setVal('wDirty',1);
  };
  const checkPulse = (enemy,frame,mask,dim,enemyFacing=3,hero=29) => {
    setupGhost(hero,enemy,enemyFacing,79,245);
    run(50);
    setPulse(frame);
    run(10);
    // The timer IRQ can coincide with the safe VBlank upload window.
    // Check the completed OAM swap, not a previous image still streaming.
    for(let n=0;val('wDirty') || val('wDrawRow')!==viewRows+textRows;n++){
      assert.ok(n<4,'orb refresh finishes within four extra frames');
      run(1);
    }
    assert.equal(val('wState'),0);
    assert.equal(!!val('wCrystalDim'),dim,'orb phase remains independent of PCM interrupts');
    crystalShows(mask,dim);
  };
  const halfCycles=[16,24,34,54,64,76,90,108,128];
  // The last wing does not span ten tiles; inject synthetic long-range
  // placements on the coordinate plane to exercise the outer bands.
  for (const [index,[hero,enemy]] of [
    [29,32],[29,34],[29,36],[29,3],[29,2],[29,0],[30,0],[29,49],[29,21],
  ].entries()) {
    setupGhost(hero,enemy,0,79,245);
    run(24);
    verifyView();
    const xy=romOffset('DemoGlobalXY');
    const h=xy+2*hero, g=xy+2*enemy;
    assert.equal(Math.floor(Math.hypot(rom[g]-rom[h],rom[g+1]-rom[h+1])),index+1);
    assert.equal(val('wCrystalHalf'),halfCycles[index],'one distinct speed for each one-tile band');
    if(index===0) assert.ok(routeDistance()>=2,'diagonal must not count as two walking steps');
    setPulse(halfCycles[index]-8);
    run(4);
    assert.equal(val('wCrystalDim'),0,'still bright before the boundary');
    verifyCrystal();
    run(7);
    assert.equal(val('wCrystalDim'),1,'dark after the boundary');
    verifyCrystal();
  }
  setupGhost(29,60,0,79,245); // exact ten-tile boundary
  run(24);
  verifyView();
  assert.equal(val('wCrystalHalf'),0);
  crystalShows(0,false);
  run(135);
  crystalShows(0,false);

  // At this boundary, sample a complete world tick, not a wall-clock
  // frame that can end between VBlank and CrystalTick during rendering.
  const oneWorldTick = () => {
    const serial=val('wGameTickSerial'),start=emu._emulator_get_ticks_f64(e);
    for(let guard=0;val('wGameTickSerial')===serial||val('wLoopPhase')!==0;guard++){
      assert.ok(guard<800,'one world tick completes within the frame budget');
      emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+128);
    }
    assert.equal((val('wGameTickSerial')-serial+256)%256,1);
    assert.ok(emu._emulator_get_ticks_f64(e)-start<1.4*70224,'visual update does not stall world time');
  };

  // 6^2 exactly is in range, but sqrt(37) is not. Both are still in
  // the sixth crystal speed band. Crossing the audio boundary does not
  // restart the crystal phase, and it interrupts a playing native beat.
  setupGhost(32,18,0,79,245); // squared distance 37
  run(24);
  assert.equal(val('wCrystalHalf'),76);
  assert.equal(val('wHeartbeatFrame'),0,'just over six tiles is silent');
  setupGhost(29,45,0,79,245); // squared distance 36
  setPulse(18);
  oneWorldTick();
  assert.equal(val('wCrystalFrame'),19,'entering sound range leaves orb phase intact');
  assert.equal(val('wHeartbeatFrame'),1,'exactly six tiles starts the first beat immediately');
  assert.ok(read(0xff26)&8,'exactly six tiles triggers native noise heartbeat');
  setupGhost(29,46,0,79,245); // exactly seven tiles, still sensed by the orb
  oneWorldTick();
  assert.equal(val('wCrystalHalf'),90);
  assert.equal(val('wHeartbeatFrame'),0);
  assert.equal(val('wHeartSoundFrames'),0);
  run(12);
  assert.equal(read(0xff26)&8,0,'no delayed second beat outside six tiles');

  // The actual original footstep byte sequence is now the first
  // heartbeat; the second has identical timing and a softer envelope.
  const cueBytes = name => [...rom.subarray(romOffset(name),romOffset(name)+7)];
  assert.deepEqual(cueBytes('OriginalFootstepSound'),[2,0x54,0xa1,4,0x65,0x61,0]);
  assert.deepEqual(cueBytes('SecondHeartSound'),[2,0x54,0x81,4,0x65,0x51,0]);
  assert.deepEqual(cueBytes('FootstepSound'),[2,0x34,0x61,2,0x44,0x31,0]);
  const audioChannels = () => read(0xff26)&12;
  const routingOther = () => assert.equal(read(0xff25)&0xbb,0xbb,'CH1/2/4 routing is preserved');
  const quiet = () => {
    assert.equal(val('wHeartSoundFrames'),0,'heartbeat ends between strikes');
    assert.equal(audioChannels(),0,'noise is silent between strikes');
    assert.equal(read(0xff1a)&0x80,0,'old wave channel is disabled');
    assert.equal(read(0xff07)&4,0,'no PCM timer remains active');
    routingOther();
  };
  for (const [enemy,half] of [[32,28],[2,64],[45,76]]) {
    setupGhost(29,enemy,0,79,245);
    run(24);
    assert.equal(val('wCrystalHalf'),enemy===32 ? 16 : half,'visual and heartbeat tempos are decoupled up close');
    setVal('wHeartbeatFrame',half);
    run(1);
    assert.equal(audioChannels(),8,'first strike uses original footfall');
    assert.equal(read(0xff22),0x54);
    assert.equal(read(0xff21),0xa1);
    assert.equal(read(0xff24)&7,7,'master volume unchanged');
    routingOther();
    run(2);
    assert.equal(read(0xff22),0x65);
    assert.equal(read(0xff21),0x61);
    assert.equal(audioChannels(),8);
    routingOther();
    run(6);
    quiet();
    run(2);
    assert.equal(audioChannels(),8,'second beat starts at the same rhythm');
    assert.equal(read(0xff22),0x54);
    assert.equal(read(0xff21),0x81);
    routingOther();
    run(7);
    quiet();
    run(half-18);
    quiet();
    run(1);
    assert.equal(audioChannels(),8,'next beat follows the same distance band interval');
    setVal('wEnemy',60);
    run(1);
    quiet();
    run(12);
    quiet();
  }
  setupGhost(29,32,0,79,245); run(24);
  setVal('wHeartbeatFrame',28); run(1); assert.equal(audioChannels(),8);
  press('start');
  assert.equal(audioChannels(),0,'pause mutes the heartbeat');
  run(36);
  assert.equal(audioChannels(),0,'no heartbeat while paused');
  press('start');
  assert.equal(val('wPaused'),0);

  // CH4 is shared: a real fusuma cue is queued during the heartbeat.
  // It starts in the gap, both strikes keep their timing, and the door
  // finishes after the second strike instead of cutting the heartbeat.
  setupGhost(29,3,0,79,245);
  run(24);
  for(let n=0;val('wDrawRow')!==18||val('wRuntimePending')||val('wMoveDelay');n++){
    assert.ok(n<120,'view ready for immediate cue');run(1);
  }
  setVal('wHeartbeatFrame',0);
  emu._set_joyp_up(e,1);
  for(let n=0;val('wLocation')!==localId(160);n++){
    assert.ok(n<6,'movement begins promptly with heartbeat enabled');
    run(1);
  }
  assert.equal(val('wHeartSoundFrames')>0,true,'heartbeat owns CH4');
  assert.equal(val('wMoveSoundPending'),1,'door cue waits for heartbeat');
  emu._set_joyp_up(e,0);
  for(let n=0;!val('wMoveSoundFrames');n++){
    assert.ok(n<7,'door cue resumes within the first gap');
    run(1);
  }
  assert.equal(read(0xff22),0x43,'real fusuma cue starts');
  routingOther();
  run(32);
  assert.equal(val('wMoveSoundFrames'),0,'queued door cue finishes');
  assert.equal(val('wMoveSoundPending'),0);
  routingOther();

  // Browser playback must not enable any host audio replacement.
  assert.equal(val('wHeartHostEnabled'),0);
  assert.equal(val('wCaughtHostEnabled'),0);
  assert.equal(val('wHubHost'),0);

  for (const [cell,mask] of [[160,3],[76,10],[163,12],[28,5],[3,1],[32,8],[31,4]]) {
    checkPulse(cell,1,mask,false,cell===163 ? 2 : 0);
  }
  checkPulse(160,1,2,false,2,25); // north-east from a nearby corridor tile
  // Without moving either character, turn south: the north-west ghost now
  // lies behind Mio on her right. Repaint and compare in a known phase.
  checkPulse(3,1,1,false,1);
  verifyView(); shot('honkan-north-fusuma');
  shot('crystal-forward-left');
  face(2);
  run(18);
  assert.equal(val('wFacing'),2);
  setPulse();
  run(8);
  crystalShows(8,false);

  // A real button press still opens the unified fusuma. Leaving room 05
  // turns the player south and uses the ordinary perspective renderer.
  checkPulse(3,1,1,false,1);
  press('up'); run(24);
  assert.equal(val('wLocation'),localId(160));
  verifyView();
  leaveRoom(); run(24);
  assert.equal(val('wLocation'),29);
  assert.equal(val('wFacing'),2);
  verifyView();

  setupGhost(0,37,2,2,245);
  setVal('wFacing',2);
  run(50);
  setPulse();
  run(14);
  crystalShows(12,false); // behind the indoor view, across the fusuma
  run(14);
  crystalShows(12,true); // phase changes without player input
  const staminaBeforeTurn=val('wStamina');
  press('left'); run(24); verifyView();
  setPulse(); run(10);
  assert.equal(val('wLocation'),0,'turning in a room does not move the player');
  assert.equal(val('wStamina'),staminaBeforeTurn,'turning in a room costs no stamina');
  compassShows(1);
  crystalShows(5,false);
  press('up');
  assert.equal(val('wLocation'),0,'up does not leave a room while facing a wall');
  press('down'); run(16);
  compassShows(3);
  verifyCrystal();
  keys('A','down','A'); run(24);
  assert.equal(val('wToolCount'),2,'both passive tools are initially available');
  assert.equal(val('wToolList'),21);
  assert.equal(read(symbol('wToolList')+1),22);
  shot('crystal-and-inventory');
  press('A'); run(24); panelShows('GuideCrystal');
  assert.equal(val('wUseTool'),0,'crystal shows its description without selecting a target');
  assert.equal(val('wMenu'),0);
  assert.equal(val('wRoomSubject'),0,'no unrelated room object is displayed');
  assert.equal(val('wHasCrystal'),1,'reading its description does not consume it');
  const guideFacing=val('wFacing');
  pressRaw('left');run(24);panelShows('GuideCrystal');
  assert.equal(val('wFacing'),guideFacing);
  press('B');press('B'); // acknowledge before the next encounter

  assert.equal(val('wStamina'),10);
  staminaShows(10);
  setupGhost(30,25,1,79,1);
  setVal('wShowArrival',1);
  run(35);
  assert.equal(val('wGhostWarn'),1);
  assert.equal(val('wEnemy'),25,'discovery replaces an otherwise imminent patrol step with the warning');
  panelShows('Arrival30'); spottedNoticeShows(true); shot('spotted-and-stamina');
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
  assert.equal(val('wState'),2);
  panelShows('Arrival30');
  spottedNoticeShows(false);

  // A burst of directional edges cannot discard an in-flight 3D view.
  // Two forward inputs are executed (one current, one retained); later
  // edges, including a conflicting turn, are not accumulated.
  setupGhost(26,70,0);
  setVal('wGhostMode',0);
  setVal('wFacing',1);
  run(45);
  const rawPress = key => {
    emu['_set_joyp_'+key](e,1);run(1);
    emu['_set_joyp_'+key](e,0);run(1);
  };
  rawPress('up');
  assert.equal(val('wLocation'),27);
  assert.equal(val('wStamina'),9);
  rawPress('up');
  assert.equal(val('wMoveQueued'),4);
  rawPress('left');rawPress('up');rawPress('right');
  assert.equal(val('wLocation'),27,'no translation before first pose is drawn');
  assert.equal(val('wFacing'),1);
  assert.equal(val('wMoveQueued'),4,'only the first pending edge is retained');
  run(65);
  assert.equal(val('wLocation'),28);
  assert.equal(val('wFacing'),1);
  assert.equal(val('wStamina'),8,'two accepted translations, no phantom movement');
  assert.equal(val('wMoveQueued'),0);
  assert.equal(val('wRuntimePending'),0);
  verifyView();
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
  pressRaw('B');
  assert.equal(val('wMenu'),0,'B closes the exhaustion warning without opening commands');
  assert.equal(read(symbol('wHint'))|read(symbol('wHint')+1),0);
  press('down');
  assert.equal(val('wFacing'),3,'turning still works at zero');
  assert.equal(val('wStamina'),0);
  // The message was acknowledged by B before turning.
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

  // An exhausted transfer between wings uses the same warning. A also
  // dismisses it, and a later fresh A edge still opens the commands.
  setupGhost(82,82,0,82,245);
  setVal('wGhostCount',0);setVal('wGhostMode',0);
  run(45);
  setVal('wStamina',0);setVal('wStaminaWait',255);
  press('up');run(25);
  assert.equal(val('wMapRegion'),0);
  assert.equal(val('wLocation'),localId(82));
  panelShows('Exhausted');
  for(const dir of ['right','left','up','down']){
    pressRaw(dir);
    assert.equal(val('wFacing'),0);
    assert.equal(val('wLocation'),localId(82));
    assert.equal(val('wMenu'),0);
  }
  panelShows('Exhausted');
  pressRaw('A');run(20);
  assert.equal(val('wMenu'),0,'A closes the exhaustion warning without opening commands');
  assert.equal(read(symbol('wHint'))|read(symbol('wHint')+1),0);
  panelShows('Arrival82');
  pressRaw('A');run(20);
  assert.notEqual(val('wMenu'),0,'a separate A press still opens commands');
  pressRaw('B');run(20);
  assert.equal(val('wMenu'),0);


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
    const base=romOffset('DemoSearchLists1');
    const ptr=rom.readUInt16LE(base+cell*2);
    const bank=entry('DemoSearchLists1')[0];
    const offset=bank*0x4000+ptr-0x4000;
    return [...rom.subarray(offset+1,offset+1+rom[offset])];
  };
  const checks = searchAt(32);
  assert.ok(checks.includes(localId(163)) && checks.includes(30), 'visible room and T-junction are checked');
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

  setupGhost(32,29,1,163,1,4);
  // Synthetic relocation must discard the prior player traversal cue;
  // a longer creak may still be paused behind the heartbeat.
  setVal('wMoveSoundPending',0); setVal('wMoveSoundFrames',0);
  run(1);
  assert.equal(val('wGhostMode'),4,'search does not use current position through a corner');
  assert.equal(val('wEnemy'),30);
  assert.equal(val('wMoveSoundFrames'),0,'a moving ghost no longer plays movement footsteps');
  assert.equal(val('wMoveSoundPending'),0);
  assert.equal(val('wGhostGoal'),localId(163),'search retains its assigned doorway');
  setVal('wLocation',28); setVal('wGhostFacing',3); run(1);
  assert.equal(val('wGhostMode'),2,'rediscovery interrupts the search');
  assert.equal(val('wGhostGoal'),28);

  const hideInCloset = () => keys('A','A','A');

  // Hide through a real pursuit, then choose to leave while a remote
  // search is still active. The old automatic release point must not exit.
  setupGhost(30,26,1); run(4);
  assert.equal(val('wGhostMode'),2);
  face(2); keys('up','up','up');
  assert.equal(val('wLocation'),36);
  assert.equal(val('wGhostGoal'),32);
  face(1); press('up');
  assert.equal(val('wLocation'),19);
  assert.equal(roomExit(19),3,'room opens west');
  assert.equal(closetFacing(19),3,'its east-wall closet looks west toward the door');
  face(1); run(40); shot('closet-wood-front');
  hideInCloset();
  assert.equal(val('wFacing'),3,'the hero turns to look outward from the closet');
  run(24); // allow the new hidden scene and compass to finish drawing
  compassShows(3);
  run(121);
  assert.equal(val('wState'),3,'do not emerge automatically during a remote search');
  assert.equal(val('wGhostMode'),4,'the ghost still checks its assigned search locations');
  // The longer, screen-paced escape changes the phase of the search.
  // Sample the orb only when the newest ghost bearing is committed.
  for(let n=0;val('wDirty')||val('wDrawRow')!==18||val('wCrystalOAMDirty')||val('wCrystalPulseDirty');n++){
    assert.ok(n<120,'hidden HUD settles');run(1);
  }
  panelShows('Hidden'); verifyCrystal(); shot('closet-orb');
  // Keep the remote search active but give the scripted exit a safe
  // window: screen-paced movement can take longer than the old input.
  setVal('wTimer',120);
  press('A'); run(24);
  assert.equal(val('wState'),2);
  assert.equal(val('wMenu'),0);
  assert.equal(val('wHint')|read(symbol('wHint')+1),0,'leaving during a search requires no acknowledgment');
  panelShows('Arrival'+globalId(val('wLocation')));
  assert.equal(val('wFacing'),3,'emerging faces the doorway, away from the closet');
  compassShows(3);
  keys('A'); run(24); panelShows('RoomCommands',0);
  press('B'); leaveRoom(); run(24);
  assert.equal(val('wLocation'),36,'the room exit is usable again');

  // Take cover with the ghost at the doorway, and choose to leave while
  // it is still there. A doorway is dangerous but does not lock the exit.
  setupGhost(0,37,2,0,245,3);
  setVal('wFacing',2);
  run(20);
  const checkBrightOrb = mask => {
    setPulse();
    run(14); crystalShows(mask,false);
  };
  checkBrightOrb(12); // the doorway ghost is behind the room view
  press('left'); run(20);
  const headingBeforeHide=val('wFacing');
  assert.notEqual(headingBeforeHide,roomExit(0)^2);
  hideInCloset();
  run(24);
  assert.equal(val('wState'),3,'being adjacent does not block hiding');
  assert.equal(val('wEnemy'),37);
  panelShows('Hidden'); verifyCrystal();
  checkBrightOrb(3); // in the closet, the same ghost is in front
  keys('left','right','down');
  compassShows(closetFacing(0));
  assert.equal(val('wFacing'),closetFacing(0),'turn input is ignored while hidden');
  press('A'); run(24);
  assert.equal(val('wState'),2,'the doorway ghost does not block leaving the closet');
  assert.equal(val('wEnemy'),37);
  assert.equal(val('wFacing'),closetFacing(0),'emerging faces away from the closet');
  verifyCrystal();

  // Check a west-opening room: the west-side ghost moves from left
  // on the north-facing view to straight ahead while hiding.
  setupGhost(19,36,1,19,235,3);
  face(0); run(24);
  checkBrightOrb(5);
  hideInCloset(); run(24);
  assert.equal(val('wState'),3);
  checkBrightOrb(3); compassShows(3); shot('closet-side-orb');
  press('A'); run(24);
  checkBrightOrb(3); compassShows(3);
  assert.equal(val('wFacing'),3);

  // The ghost can enter the room without seeing or catching the covered
  // player. The crystal warns in all four quadrants at the fastest rate.
  setupGhost(0,35,2,0,160,3);
  setVal('wFacing',2); run(20);
  hideInCloset(); run(24);
  const currentView = () => val('wViewActive') + (read(symbol('wViewActive')+1)<<8);
  const framePixels = () => Buffer.from(emu.HEAPU8.subarray(
    emu._get_frame_buffer_ptr(e), emu._get_frame_buffer_ptr(e)+160*144*4));
  assert.equal(currentView(),hiddenView(0),'no figure through the slit while the ghost is in the hall');
  const emptyCloset = framePixels();
  shot('closet-slit-empty');
  for(let f=0; f<300 && val('wEnemy')!==0; f++) run(1);
  assert.equal(val('wEnemy'),0);
  run(8);
  // The ghost arrival can coincide with an in-flight slit-frame swap.
  // Assert the actual occupied view and its orb, not a stale back buffer.
  for(let n=0;currentView()!==hiddenView(0)+1;n++){
    assert.ok(n<80,'occupied slit view reaches display');run(1);
  }
  assert.equal(val('wState'),3);
  panelShows('Hidden'); verifyCrystal();
  setPulse();
  run(14); crystalShows(15,false);
  run(14); crystalShows(15,true);
  assert.equal(val('wEnemy'),0);
  assert.equal(currentView(),hiddenView(0)+1,'the occupied slit view is selected');
  const occupiedCloset = framePixels();
  let slitChanges = 0;
  for (let y=0; y<64; y++) for (let x=0; x<140; x++) {
    const i=(y*160+x)*4;
    if (emptyCloset.readUInt32LE(i)===occupiedCloset.readUInt32LE(i)) continue;
    assert.ok(x>=70 && x<90 && y>=6 && y<60,'the doors fully occlude the ghost');
    slitChanges++;
  }
  assert.ok(slitChanges>60,'the ghost is visible in the rendered slit, not just in WRAM');
  shot('closet-ghost-inside');

  setVal('wGhostMode',1); setVal('wGhostGoal',37); setVal('wTimer',1);
  run(24);
  assert.equal(val('wEnemy'),37,'the ghost has stepped out again');
  assert.equal(val('wState'),3,'leaving the room does not eject the player from hiding');
  assert.equal(currentView(),hiddenView(0),'the slit becomes empty after the ghost leaves');
  setVal('wGhostGoal',0); setVal('wTimer',1);
  run(24);
  assert.equal(val('wEnemy'),0);
  assert.equal(currentView(),hiddenView(0)+1,'a patrol entering later also appears');
  press('A'); run(24);
  assert.equal(val('wState'),5,'coming out on the same tile applies normal contact');
  verifyView(); panelShows('CaughtWait'); verifyCrystal(); shot('caught-closet-closeup');

  setupGhost(0,68,1,68,80,4);
  setVal('wFacing',2); setVal('wGhostSearchCount',0); run(20);
  hideInCloset();
  run(300);
  assert.equal(val('wGhostMode'),1,'search finishes while the player remains covered');
  assert.equal(val('wState'),3,'the end of a search never triggers release');
  panelShows('Hidden'); verifyCrystal();
  press('A'); run(24);
  assert.equal(val('wState'),0,'the player decides when to come out during patrol');
  assert.equal(val('wMenu'),0);
  assert.equal(val('wHint')|read(symbol('wHint')+1),0,'leaving during patrol requires no acknowledgment');
  panelShows('Arrival'+globalId(val('wLocation')));
  const exitTarget=mapByte('MapNeighbors',4*val('wLocation')+val('wFacing'));
  pressRaw('up');run(24);
  assert.equal(val('wLocation'),exitTarget,'can move immediately after emerging');

  // The crystal shows BOTH directions; overlapping signals are an OR
  // of the two independent brightness phases, not nearest-only priority.
  setupGhost(72,73,1,73,245);
  for(const [name,value] of Object.entries({wGhostCount:2,wEnemy2:localId(231),wGhostMode2:1,wGhostFacing2:2,wGhostGoal2:localId(231),wTimer2:245,wGhostRng2:73,wFacing:0}))setVal(name,value);
  run(24);
  assert.equal(val('wCrystalHalf'),16);
  assert.equal(val('wCrystalHalf2'),54);
  assert.equal(val('wCrystalNearest'),1);
  const dualPhase=(dim1,dim2,frame1=0,frame2=0)=>{
    setVal('wCrystalDim',dim1);setVal('wCrystalDim2',dim2);
    setVal('wCrystalFrame',frame1);setVal('wCrystalFrame2',frame2);
    setVal('wDirty',1);
    run(10);
    for(let n=0;val('wDirty')||val('wDrawRow')!==viewRows+textRows;n++){
      assert.ok(n<4,'dual crystal OAM refresh finishes');run(1);
    }
  };
  const dualShows=(all,bright)=>assert.deepEqual(crystalSprites(),[...Array(4).keys()].map(i=>
    crystalTiles[i+((bright>>i)&1 ? 4 : (all>>i)&1 ? 8 : 0)]));
  dualPhase(1,0);dualShows(10,8); // farther lit, nearer dim: overlap lit
  dualPhase(0,1);dualShows(10,10); // nearer lit, farther dim
  dualPhase(1,1);dualShows(10,0); // both dim
  dualPhase(0,0);dualShows(10,10); // both lit
  // Different rates continue switching independently: advance near alone.
  dualPhase(0,0,8,0);
  assert.equal(val('wCrystalDim'),1);
  assert.equal(val('wCrystalDim2'),0);
  dualShows(10,8);
  // Separate bearing and near/far ranges: the second direction is shown
  // even when its distance exceeds the heartbeat range.
  setVal('wEnemy2',localId(61)); setVal('wGhostFacing2',0);run(10);
  dualPhase(0,0);dualShows(11,11); // NW and E
  setVal('wEnemy2',localId(241));setVal('wGhostFacing2',2);run(10);
  assert.ok(val('wCrystalHalf2')>76);
  assert.equal(val('wCrystalNearest'),1);
  setVal('wHeartbeatFrame',28);run(1);
  assert.equal(val('wHeartbeatFrame'),1,'two enemies still use the nearest heartbeat interval');

  // A second ghost can detect the hero, signal danger, and pursue with
  // its own timer while the first ghost remains in patrol.
  setupGhost(72,16,0,75,220);
  for(const [name,value] of Object.entries({wGhostCount:2,wEnemy2:75,wGhostMode2:1,wGhostFacing2:3,wGhostGoal2:70,wTimer2:220,wGhostRng2:73,wFacing:1})) setVal(name,value);
  run(24);
  for(let guard=0;val('wRuntimePending')||val('wSpiritDepth')!==11;guard++){
    assert.ok(guard<60,'projected ghost view becomes visible');run(1);
  }
  for(let guard=0;val('wLoopPhase');guard++){
    assert.ok(guard<3000,'game tick finishes');
    emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+128);
  }
  assert.equal(val('wGhostMode'),1);
  assert.equal(val('wGhostMode2'),2);
  assert.equal(val('wGhostWarn2'),1);
  assert.equal(val('wState'),2);
  spottedNoticeShows(true);
  assert.equal(val('wEnemy2'),75,'the second sighting has its own reaction grace');
  assert.equal(val('wSpiritDepth'),11,'visible second ghost uses its own front-facing pose at distance 3');
  assert.equal(val('wCrystalHalf2'),34,'independent second ghost period');
  assert.ok(val('wHeartbeatFrame')>0,'second ghost triggers heartbeat');
  setVal('wTimer2',1); run(2);
  for(let guard=0;val('wLoopPhase');guard++){
    assert.ok(guard<3000);
    emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+128);
  }
  assert.equal(val('wEnemy2'),74,'the second pursuer advances after grace');
  // Exercise the second ghost with independent state, approach and capture.
  setupGhost(14,16,0,75,220);
  for(const [name,value] of Object.entries({wGhostCount:2,wEnemy2:14,wGhostMode2:1,wGhostFacing2:0,wGhostGoal2:75,wTimer2:220,wGhostRng2:73})) setVal(name,value);
  setVal('wState',3); run(24);
  assert.equal(val('wState'),3,'closet protects against second ghost');
  assert.equal(val('wCrystalHalf2'),16,'same-room secondary ghost lights every direction');
  assert.equal(val('wEnemy'),16,'primary record remains unchanged');
  assert.equal(val('wEnemy2'),14,'secondary record remains independent');
  const occupied=hiddenView(14)+1;
  assert.equal(val('wViewActive')+(read(symbol('wViewActive')+1)<<8),occupied,'secondary ghost visible through closet gap');
  press('A'); run(24); assert.equal(val('wState'),5,'emerging with second ghost present causes capture');
  waitCaughtReady(); press('A'); run(24); assert.equal(val('wGhostCount'),0,'retry removes both ghosts');
  setupGhost(30,29,1,30,1,2); run(24);
  verifyView(); panelShows('CaughtWait'); verifyCrystal(); shot('caught-corridor-closeup');
  setVal('wReturned',1); setVal('wInventory',3); waitCaughtReady(); press('A');
  assert.equal(val('wLocation'),80);
  assert.equal(val('wInventory'),0,'retry restores the inventory from the diary');
  assert.equal(val('wReturned'),0,'post-save chapter returns are also undone');
  assert.equal(val('wGhostMode'),0);
  assert.equal(val('wHasCrystal'),1,'the crystal is kept on retry');

  // Independently exercise the whole hub route using real input and
  // interaction menus. Suppress random patrol only after testing each transfer.
  setVal('wReturned',0); setVal('wInventory',0);
  setVal('wMechanisms',0); setVal('wBolt',0); setVal('wBottle',0);
  setVal('wPuzzleBits',0); emu._emulator_write_mem(e,symbol('wPuzzleBits')+1,0);
  hubRoute(81); run(35); panelShows('Arrival81'); verifyView();
  assert.equal(val('wRoomSubject'),0,'the host is not drawn on arrival');
  shot('hub-host-before-inspection');
  keys('A','A'); run(24); panelShows('Inspect81',0); verifyView();
  assert.equal(val('wRoomSubject'),0,'selecting the inspect command does not reveal the host');
  mashInspection(); panelShows('Host1'); verifyView();
  assert.equal(val('wRoomSubject'),1,'selecting the person shows their portrait with the response');
  press('B'); run(24); panelShows('RoomCommands',0);
  press('B'); run(24);
  press('A'); press('A'); press('A'); run(24); panelShows('Host1'); verifyView();
  shot('hub-host');
  const oldView=val('wViewActive')+(read(symbol('wViewActive')+1)<<8);
  const headingBeforeDialogue=val('wFacing');
  for(const key of ['up','down','left','right']) {
    pressRaw(key); run(24); panelShows('Host1'); verifyView();
    assert.equal(val('wFacing'),headingBeforeDialogue,'dialogue blocks direction changes');
    assert.equal(val('wLocation'),81,'dialogue blocks movement');
    assert.equal(val('wRoomSubject'),1,'dialogue keeps the portrait');
    assert.equal(val('wMoveQueued'),0,'direction is not buffered');
  }
  press('B');run(24);panelShows('RoomCommands',0);
  press('B');
  press('right'); run(24); verifyView();
  assert.equal(val('wRoomSubject'),0,'acknowledging the response permits turning');
  assert.notEqual(val('wViewActive')+(read(symbol('wViewActive')+1)<<8),oldView);
  assert.equal(val('wLocation'),81,'turning remains an indoor action');
  face(roomExit(81)); run(24); verifyView(); shot('hub-host-facing-door');
  for (let turn=0; turn<4; turn++) {
    press('right'); run(24); verifyView();
    assert.equal(val('wRoomSubject'),0,'turning does not show the innkeeper');
  }
  assert.equal(val('wFacing'),roomExit(81));
  // A shelf inspection first describes finding the map, then advances
  // to the four directions without re-opening the command menu.
  const inspectHubMap = () => { keys('A','A','down','down','A'); run(24); panelShows('HubMapFound'); verifyView(); };
  inspectHubMap();
  for(const key of ['up','down','left','right']) {
    pressRaw(key);run(24);panelShows('HubMapFound');
    assert.equal(val('wRoomSubject'),3,'direction does not skip the first map page');
  }
  assert.equal(val('wRoomSubject'),3);
  assert.equal(val('wMenu'),0);
  press('B'); run(24); panelShows('HubMap'); verifyView();
  assert.equal(val('wRoomSubject'),3,'the map stays visible on the second page');
  assert.equal(val('wMenu'),0);
  press('right'); run(24);
  inspectHubMap();
  pressRaw('left'); run(24);panelShows('HubMapFound');
  press('A'); run(24); panelShows('HubMap');
  assert.equal(val('wMenu'),0);
  const through = (facing,dest,mode=0) => {
    if (!val('wStamina')) run(76);
    face(facing); press('up'); run(25);
    assert.equal(val('wLocation'),dest);
    // Spawn facing is seeded by the divider; the final wing may spot the
    // player immediately. Either active state is valid at an unsafe gate.
    if (mode===1) {
      assert.ok([1,2].includes(val('wGhostMode')),'the destination starts its own ghost');
      assert.equal(val('wGhostCount'),1,'every exploration wing starts exactly one ghost');
      assert.equal(val('wGhostMode2'),0);
    }
    else { assert.equal(val('wGhostMode'),mode); assert.equal(val('wGhostCount'),0); }
    verifyView();
  };
  const walk = to => {
    const start=val('wLocation'), seen=new Set([start]), queue=[[start,[]]];
    for (const [cell,path] of queue) {
      if (cell===to) { route(...path); return; }
      for (const next of activeNeighbors().subarray(cell*4,cell*4+4)) {
        if (next===255 || seen.has(next)) continue;
        seen.add(next); queue.push([next,[...path,next]]);
      }
    }
    assert.fail('no walkable route to '+to);
  };
  const choose = (cell,target,id,sequence) => {
    for (const [j,choice] of sequence.entries()) {
      check(cell,target);
      panelShows('PuzzleChoices'+id,[0,3,5,6,9,12,13,14,15,16,17,18,19].includes(id)?1:0);
      verifyView();
      for(let i=0;i<choice;i++) press('down');
      press('A'); run(24);
      panelShows(j===sequence.length-1?'PuzzleSolved'+id:'NextPuzzle');
      assert.equal(val('wRoomSubject'),target+1,'response reveals the chosen object, not the choice index');
    }
  };
  const openTools = () => { keys('A','down','A'); run(24); };
  const checkToolPanel = (items, index=0) => {
    const expected=Buffer.from(panel('ItemSelect'));
    for(const [line,tool] of items.slice(index & ~3,(index & ~3)+4).entries()){
      expected.set(decoder.tool(tool),width*(line*2+1));
    }
    if(items.length>(index&~3)+4)expected[199]=panel('Caught')[199];
    const marker=width*(2+(index&3)*2)+1;
    let actual,marked;
    for(let f=0;f<120;f++){
      actual=Buffer.from(background().slice(viewTiles));
      marked=actual[marker]!==expected[marker];
      actual[marker]=expected[marker];
      if(marked&&actual.equals(expected))break;
      run(1);
    }
    assert.ok(marked,'the selected tool is marked');
    assert.deepEqual(actual,expected,'only available tool labels appear');
  };
  const use = (cell, tool, target, { back = false } = {}) => {
    assert.equal(val('wLocation'),cell);
    assert.equal(val('wMenu'),0);
    openTools();
    const items=Array.from({length:val('wToolCount')},
      (_,i)=>emu._emulator_read_mem(e,symbol('wToolList')+i));
    checkToolPanel(items,0); // first page: continuation marker only when more than four tools
    const index=items.indexOf(tool);
    assert.ok(index>=0,`tool ${tool} missing from ${items}`);
    for(let i=0;i<index;i++) press('down');
    run(24); checkToolPanel(items,index);
    if(back) {
      press('A'); run(24); panelShows(cell===4 && !(read(symbol('wPuzzleBits')+2)&4) ? 'MatchShelfCovered' : 'Inspect'+cell,0);
      const seed = val('wGhostRng');
      press('B'); run(24);
      assert.equal(val('wGhostRng'),seed,'backing out does not roll for sound');
      assert.equal(val('wCursor'),index,'cancel restores the selected tool');
      assert.equal(val('wUseTool'),0);
    }
    press('A'); run(24);
    panelShows(cell===4 && !(read(symbol('wPuzzleBits')+2)&4) ? 'MatchShelfCovered' : 'Inspect'+cell,0);
    assert.equal(val('wUseTool'),tool);
    for(let i=0;i<target;i++) press('down');
    emu._set_joyp_A(e,1);
    run(2);
    assert.equal(val('wMoveSoundFrames')|val('wMoveSoundPending'),0,'using a tool does not trigger the noise channel');
    if (read(0xff26)&8) assert.ok(val('wHeartSoundFrames')>0,'only the distance-controlled heartbeat may sound');
    emu._set_joyp_A(e,0);
    run(8);
    run(24);
    assert.equal(val('wUseTool'),0);
  };
  // All wrong pairings are silent. Only the ghost's behavior changes
  // on a hearing roll; the key is never consumed.
  setVal('wMechanisms',1);
  for(const [tool,caption] of [[21,'GuideCrystal'],[22,'GuideMap']]){
    setupGhost(4,153,0,41,245);
    setVal('wGhostRng',2);
    openTools();
    const items=Array.from({length:val('wToolCount')},(_,i)=>read(symbol('wToolList')+i));
    assert.ok(items.includes(21)&&items.includes(22),'both guides remain in the inventory');
    const idx=items.indexOf(tool);
    for(let i=0;i<idx;i++)press('down');
    run(24);checkToolPanel(items,idx);
    // The result is shown immediately; no target menu or noise roll.
    press('A');run(24);panelShows(caption);verifyView();
    assert.equal(val('wUseTool'),0);
    assert.equal(val('wMenu'),0);
    assert.equal(val('wRoomSubject'),0);
    assert.equal(val('wGhostMode'),1);
    assert.equal(val('wHasCrystal'),1);
    assert.equal(val('wMechanisms'),1);
    assert.equal(val('wInventory'),0);
    assert.equal(val('wGhostRng'),2,'reading a guide does not roll for hearing');
    assert.equal(val('wNoiseNotice'),0);noiseNoticeShows(false);
    if(tool===22){
      // The actual guide must render all six letters at the same 7x7 size,
      // not merely use the expected text IDs (which could hide narrow glyphs).
      const tiles = background();
      for (const [i, letter] of [...'SELECT'].entries()) {
        const tile = tiles[(viewRows+4)*width+1+i];
        assert.ok(tile>=128, letter+' uses shared font VRAM');
        const addr=0x8800+(tile-128)*16;
        const rows=Array.from({length:8},(_,row)=>{
          const low=read(addr+row*2),high=read(addr+row*2+1);
          assert.equal(low,high,letter+' is drawn in the font foreground colour');
          return low;
        });
        assert.equal(rows.reduce((a,b)=>a|b,0),0xfe,letter+' spans seven pixels');
        assert.ok(rows[0]&&rows[6]&&!rows[7],letter+' is seven pixels tall');
      }
      shot('map-guide-font');
      press('select');run(36);assert.equal(val('wFloorOpen'),1,'SELECT opens the map after reading the guide');
      press('B');run(36);assert.equal(val('wFloorOpen'),0);
    }
    press('B');run(24);panelShows('RoomCommands',0);
    press('B');run(24);
  }
  // Actual wrong tool/target pairings retain their existing noise risk.
  for (const [enemy,seed,result,mode] of [
    [153,113,128,1], [153,64,32,1], [153,2,1,3], [155,2,1,5],
  ]) {
    setupGhost(4,enemy,0,41,245);
    setVal('wGhostRng',seed);
    use(4,4,1,{back:seed===113});
    assert.equal(val('wGhostRng'),result,'one roll per failed pairing');
    assert.equal(val('wGhostMode'),mode);
    assert.equal(val('wMechanisms'),1,'a wrong combination keeps the key');
    assert.equal(val('wInventory'),0,'a wrong combination never grants the match');
    if (mode===3) assert.equal(val('wGhostWarn'),1,'nearby hearing warns on wrong use too');
    if (mode===5) {
      assert.equal(val('wGhostGoal'),localId(4),'wrong use targets the room where the sound was made');
      assert.equal(val('wGhostWarn'),0);
    }
  }
  setupGhost(4,153,0,41,245);
  emu._emulator_write_mem(e,symbol('wPuzzleBits')+2,6);
  setVal('wGhostRng',2);
  use(4,4,3);
  assert.equal(val('wGhostMode'),3,'compatible use can reveal the room as well');
  assert.equal(val('wMechanisms')&17,16,'the key is spent and the box is open');
  assert.equal(val('wInventory'),0,'the match is taken on a separate inspection');
  // Opening either heavy-shelf warning and choosing "do nothing"
  // cannot trigger even a guaranteed hearing roll or commit a push.
  for(const [before,id] of [[0,17],[2,18]]) {
    setupGhost(4,153,0,41,245);
    emu._emulator_write_mem(e,symbol('wPuzzleBits')+2,before);
    setVal('wGhostRng',2);
    setVal('wPuzzleId',9); setVal('wPuzzleStep',2);
    check(4,0);
    assert.equal(val('wGhostRng'),2,'reading an action warning does not roll hearing');
    assert.equal(val('wGhostMode'),1);
    panelShows('PuzzleChoices'+id,1);
    press('down'); run(24);
    panelShows('PuzzleChoices'+id,2);
    const priorMenu=val('wMenu');
    press('A'); run(24);
    assert.notEqual(val('wMenu'),priorMenu,'do nothing returns to target selection');
    assert.equal(val('wRoomSubject'),0);
    assert.equal(val('wGhostRng'),2);
    assert.equal(val('wGhostMode'),1);
    assert.equal(val('wNoiseNotice'),0);
    assert.equal(read(symbol('wPuzzleBits')+2)&6,before);
    assert.equal(val('wPuzzleId'),9,'preview/cancel preserves an earlier apparatus sequence');
    assert.equal(val('wPuzzleStep'),2);
  }
  setVal('wPuzzleId',0); setVal('wPuzzleStep',0);
  for (const [enemy,mode] of [[153,3],[155,5]]) {
    setupGhost(4,enemy,0,41,245);
    emu._emulator_write_mem(e,symbol('wPuzzleBits')+2,0);
    setVal('wGhostRng',64);
    check(4,0);
    assert.equal(val('wGhostMode'),1,'reading the warning does not shove the shelf');
    press('A'); run(6);
    assert.equal(val('wGhostMode'),mode,'confirmed loud push is heard despite a missed ordinary roll');
    assert.equal(val('wGhostGoal'),localId(4),'loud push targets the sound source');
    assert.ok(val('wNoiseNotice')>0); noiseNoticeShows(true);
    assert.equal(read(symbol('wPuzzleBits')+2)&6,2);
    assert.equal(val('wMoveSoundFrames')|val('wMoveSoundPending'),0,'physical puzzle noise is simulated, not an audible static effect');
    if (read(0xff26)&8) assert.ok(val('wHeartSoundFrames')>0,'only the distance-controlled heartbeat may sound');
    if(mode===5) {
      // The previous push's two-second notice is still active as the
      // player opens the second push's warning. It must not look like
      // reading the warning made a new noise.
      assert.ok(val('wNoiseNotice')>0,'first push still has a notice');
      const goal=val('wGhostGoal'), seed=val('wGhostRng');
      check(4,0);
      assert.equal(val('wPuzzleMenuId'),18);
      panelShows('PuzzleChoices18',1);
      assert.equal(val('wNoiseNotice'),0,'old notice is dismissed when opening the next choice');
      noiseNoticeShows(false);
      assert.equal(val('wGhostRng'),seed,'the next choice does not roll hearing');
      assert.equal(val('wGhostGoal'),goal,'dismissing notice does not cancel the ghost investigation');
      assert.equal(read(symbol('wPuzzleBits')+2)&6,2,'reading the warning does not move the shelf again');
      keys('down','A');
      assert.equal(val('wNoiseNotice'),0,'choosing do nothing remains quiet');
      assert.equal(read(symbol('wPuzzleBits')+2)&6,2);
    }

  }
  // The Old Wing really has two independent ghosts. Even with a
  // successful hearing RNG seed for each, previewing and cancelling a
  // loud action must not alert either one.
  const oldBits=val('wPuzzleBits'), oldMechanisms=val('wMechanisms');
  setupGhost(13,70,0,70,245);
  for(const [name,value] of Object.entries({wGhostCount:2,wGhostRng:2,wEnemy2:localId(64),wGhostMode2:1,wGhostFacing2:0,wGhostGoal2:localId(64),wTimer2:245,wGhostRng2:2,wMechanisms:64,wPuzzleBits:oldBits&~32}))setVal(name,value);
  inspect(0);
  for(let n=0;val('wDrawRow')!==viewRows+textRows || val('wDirty');n++){assert.ok(n<100,'old wing preview reaches the screen');run(1);}
  assert.equal(val('wPuzzleMenuId'),5);
  assert.deepEqual([val('wGhostRng'),val('wGhostRng2')],[2,2]);
  assert.deepEqual([val('wGhostMode'),val('wGhostMode2')],[1,1]);
  assert.equal(val('wNoiseNotice'),0);
  keys('down','A');
  assert.equal(val('wNoiseNotice'),0);
  assert.deepEqual([val('wGhostRng'),val('wGhostRng2')],[2,2]);
  press('A');run(24);
  assert.equal(val('wPuzzleMenuId'),5);
  press('A');run(6);
  assert.deepEqual([val('wGhostMode'),val('wGhostMode2')],[3,5],'executed loud action alerts both ghosts');
  assert.deepEqual([val('wGhostGoal'),val('wGhostGoal2')],[localId(13),localId(13)],'both hearing ghosts target the same sound source');
  assert.ok(val('wNoiseNotice')>0);
  setVal('wPuzzleBits',oldBits);setVal('wMechanisms',oldMechanisms);
  // Kitchen: the stuck bottle cupboard, rinsing the bottle, and
  // loosening the oil spout cap now all make guaranteed physical noise.
  // A nearby patrolling ghost hears the execution, never the warning.
  const savedPuzzleBytes=Array.from({length:3},(_,i)=>read(symbol('wPuzzleBits')+i));
  const savedBottle=val('wBottle'),savedUnlock=val('wExchangeUnlocked');
  setVal('wExchangeUnlocked',savedUnlock|4); // prerequisite for the cupboard noise fixture
  for(const [cell,enemy,id,byte,mask] of [[9,200,19,2,8],[10,58,13,1,32],[8,215,3,0,8]]) {
    setupGhost(cell,enemy,0,enemy,245);
    emu._emulator_write_mem(e,symbol('wPuzzleBits')+byte,read(symbol('wPuzzleBits')+byte)&~mask);
    setVal('wBottle',cell===10?1:0);
    setVal('wGhostRng',64); // ordinary hearing would miss
    if(cell===10) use(10,5,2); else check(cell,0);
    assert.equal(val('wPuzzleMenuId'),id);
    assert.equal(val('wGhostRng'),64,'opening the kitchen warning is silent');
    assert.equal(val('wGhostMode'),1);
    press('A'); run(6);
    assert.equal(val('wGhostMode'),3,'nearby ghost reliably hears the kitchen action');
    assert.ok(val('wNoiseNotice')>0);
    assert.equal(read(symbol('wPuzzleBits')+byte)&mask,mask);
    assert.equal(val('wMoveSoundFrames')|val('wMoveSoundPending'),0,'simulated physical noise adds no static sound effect');
  }
  savedPuzzleBytes.forEach((value,i)=>emu._emulator_write_mem(e,symbol('wPuzzleBits')+i,value));
  setVal('wBottle',savedBottle);setVal('wExchangeUnlocked',savedUnlock);
  setupGhost(81,32,0,41,245);
  setVal('wGhostMode',0); setVal('wGhostCount',0);
  setVal('wInventory',0);
  setVal('wMechanisms',0);
  run(24);

  const safe = () => { setVal('wGhostCount',0); setVal('wGhostMode2',0); setVal('wGhostMode',0); setVal('wDirty',1); run(24); };
  // New hub rooms teach the rules before any unsafe wing unlocks.
  hubRoute(102); check(102,1); panelShows('GuestHubHide'); verifyView();
  check(102,2); panelShows('HubStaminaClue');
  check(102,3); panelShows('HubCrystalClue');
  check(102,0); assert.equal(val('wState'),3); assert.equal(val('wGhostMode'),0);
  press('A'); run(24); assert.equal(val('wState'),0);
  assert.equal(val('wHint')|read(symbol('wHint')+1),0);
  assert.equal(val('wMenu'),0);
  panelShows('Arrival102');
  hubRoute(103); check(103,1); panelShows('GuestHubNoise'); verifyView();
  check(103,2); panelShows('HubNoiseClue');
  check(103,3); panelShows('HubWarningClue');
  assert.equal(val('wInventory'),0); assert.equal(val('wReturned'),0);
  assert.equal(val('wGhostMode'),0,'both guest rooms belong to safe hub');
  hubRoute(84); through(1,84); panelShows('GateLocked');
  pressRaw('A');run(24);assert.equal(val('wMenu'),0);assert.equal(val('wHint')|read(symbol('wHint')+1),0);
  hubRoute(85); through(3,85); panelShows('OilGateLocked');
  pressRaw('B');run(24);assert.equal(val('wMenu'),0);assert.equal(val('wHint')|read(symbol('wHint')+1),0);
  hubRoute(86); through(2,86); panelShows('FinalLocked');
  pressRaw('A');run(24);assert.equal(val('wMenu'),0);assert.equal(val('wHint')|read(symbol('wHint')+1),0);
  hubRoute(82); through(0,localId(318),1); shot('chapter-one-entry');
  assert.equal(val('wMapRegion'),1);
  assert.equal(val('wFacing'),2); // world north, local south
  compassShows(2);
  // The expanded mandatory progression (including the new trade locks)
  // is exercised using actual movement and buttons in exchanges.cjs.
  // Nearby pursuit and searching keep the ordinary location caption;
  // the crystal still updates without a proximity or bearing caption.
  emu._emulator_write_mem(e,symbol('wHint'),0);
  emu._emulator_write_mem(e,symbol('wHint')+1,0);
  for (const [enemy,mode] of [[29,2],[32,4]]) {
    setupGhost(30,enemy,1,30,150,mode);
    setVal('wShowArrival',1);
    run(28);
    assert.equal(routeDistance(),1);
    assert.equal(val('wState'),2);
    panelShows('Arrival30'); verifyCrystal();
  }
  // Exercise the real retargeting state machine in every exploration
  // map. Force the first RNG draw to each room in turn; unlocked rooms
  // are accepted, the current room and locked refuges are rejected.
  for(let region=1;region<=4;region++){
    const rooms=menuRooms.filter(([r])=>r===region).map(([,cell])=>cell);
    const locked=[rom[romOffset('DemoRefugeCells')+region-1],rom[romOffset('DemoRefugeCells')+region+3]];
    assert.ok(locked.every(cell=>rooms.includes(cell)));
    const current=rooms.find(cell=>!locked.includes(cell));
    loadMapFixture(region);
    const hero=globalId(current);
    setupGhost(hero,hero,0,hero,1);
    setVal('wState',3);
    for(const open of [0,255]){
      setVal('wClosetOpened',open);
      for(let i=0;i<rooms.length;i++){
        setVal('wGhostGoal',current);
        setVal('wTimer',1);
        setVal('wGhostRng',i ? 2*i : 113);
        oneWorldTick();
        const goal=val('wGhostGoal');
        assert.equal(val('wGhostMode'),1);
        assert.equal(val('wEnemy'),current);
        assert.ok(rooms.includes(goal) && goal!==current,'new destination must be a different room');
        if(!open) assert.ok(!locked.includes(goal),'locked refuge never becomes the goal');
        if(rooms[i]!==current && (open || !locked.includes(rooms[i]))) assert.equal(goal,rooms[i]);
      }
    }
  }
  setVal('wClosetOpened',0);
  // The old PCM data and interrupt are no longer linked into the ROM.
  assert.doesNotMatch(symbols,/\b(?:HeartbeatFirstSamplesROM|HeartbeatSecondSamplesROM|HeartbeatControlInterrupt)\b/);
  assert.equal(read(0xff1a)&0x80,0,'unused wave channel remains disabled');

  console.log('DMG ROM: double heartbeat, nine straight-line crystal pulse bands, stamina, spotted warning, fast pursuit, patrol, five-tile vision, T-junction loss, search and hiding, capture/retry, hub entry restrictions, room menus and both ghosts passed; the ritual route without exchanges runs in exchanges.cjs.');
})().catch(err => { console.error(err); process.exitCode=1; });
