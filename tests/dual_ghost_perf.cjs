// Measure regular ROM frames with one and two independently blinking ghosts.
// No modified boot code: the fixture uses the real game loop and its OAM updates.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const entry=name=>{const m=sym.match(new RegExp('^([0-9a-f]+):([0-9a-f]+) '+name+'$','m'));assert.ok(m,name);return [parseInt(m[1],16),parseInt(m[2],16)]};
const addr=n=>entry(n)[1],off=n=>{const [b,a]=entry(n);return b?b*16384+a-16384:a};
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(rom.length);emu.HEAP8.set(rom,p);
 const e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
 const pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
 const read=a=>emu._emulator_read_mem(e,a),write=(a,v)=>emu._emulator_write_mem(e,a,v);
 const get=n=>read(addr(n)),set=(n,v)=>write(addr(n),v),ticks=()=>emu._emulator_get_ticks_f64(e);
 const step=n=>{const end=ticks()+n;for(let i=0;ticks()<end;i++){assert.ok(i<10000);emu._emulator_run_until_f64(e,end)}};
 const run=n=>step(n*70224);
 const wait=()=>{for(let i=0;get('wLoopPhase')!==0;i++){assert.ok(i<3000);step(128)}};
 const press=k=>{emu['_set_joyp_'+k](e,1);run(2);emu['_set_joyp_'+k](e,0);run(15)};
 run(30);for(let i=0;i<7;i++)press('A');run(90);wait();
 const results=[];
 const local=c=>rom[off('DemoGlobalToLocal')+c];
 for(const count of [1,2]){
  wait();
  const r=3,from=off('MapData'+r),dest=addr('MapOverlay'),len=addr('MapOverlayEnd')-dest;
  for(let k=0;k<len;k++)write(dest+k,rom[from+k]);
  for(let k=0;k<208;k++)write(addr('MapWallKinds')+k,rom[from+len+k]);
  const setup={wLocation:local(72),wFacing:0,wMapRegion:r,wState:0,wPaused:0,wFloorOpen:0,wGhostCount:count,
   wEnemy:local(73),wGhostGoal:local(73),wGhostMode:1,wGhostFacing:1,wGhostWarn:0,wTimer:245,
   wEnemy2:local(231),wGhostGoal2:local(231),wGhostMode2:count===2?1:0,wGhostFacing2:2,wGhostWarn2:0,wTimer2:245,
   wDirty:1,wMenu:0,wHint:0,wRoomSubject:0,wHintBank:0,wClosetOpened:255,wStamina:10,wHasCrystal:1,
   wCrystalFrame:0,wCrystalHalf:0,wCrystalDim:0,wCrystalFrame2:0,wCrystalHalf2:0,wCrystalDim2:0};
  for(const [n,v] of Object.entries(setup))set(n,v);
  write(addr('wHint')+1,0);
  run(60);wait(); // startup and new view have finished
  const work=[],serial=get('wGameTickSerial'),startTime=ticks();
  let backgroundBusy=0;
  for(let k=0;k<120;k++){
    for(let i=0;get('wLoopPhase')===0;i++){assert.ok(i<2000);step(128)}
    const start=ticks();
    wait();
    work.push(ticks()-start);
    if(get('wDrawRow')!==18||get('wRuntimePending')||get('wDirty')) backgroundBusy++;
  }
  assert.equal(get('wState'),0,'fixture remains unseen');
  assert.equal((get('wGameTickSerial')-serial+256)%256,120);
  const elapsed=(ticks()-startTime)/70224;
  const result={count,averageBusyClocks:Math.round(work.reduce((a,b)=>a+b,0)/work.length),maxBusyClocks:Math.max(...work),backgroundBusy,elapsed};
  assert.ok(elapsed<=121,'no dropped world frames during steady blinking');
  assert.equal(backgroundBusy,0,'orb blinking must not rebuild the background');
  if(count===2) assert.ok(result.averageBusyClocks<15000,'dual ghost steady-state CPU budget');
  results.push(result);
  if(count===2){
   // Real directional input during a two-ghost scene. The renderer
   // must complete the first pose; only one additional turn can queue.
   const before=get('wFacing'), serial=get('wGameTickSerial');
   const tap=k=>{emu['_set_joyp_'+k](e,1);run(1);emu['_set_joyp_'+k](e,0);run(1);wait()};
   tap('right');
   assert.equal(get('wFacing'),(before+1)%4);
   tap('right');
   assert.equal(get('wMoveQueued'),1);
   tap('left');tap('right');tap('down');
   assert.equal(get('wFacing'),(before+1)%4,'burst cannot abort current heading');
   assert.equal(get('wMoveQueued'),1,'first queued turn wins');
   run(60);wait();
   assert.equal(get('wFacing'),(before+2)%4);
   assert.equal(get('wMoveQueued'),0);
   assert.equal(get('wRuntimePending'),0);
   assert.equal(get('wViewActive')+(read(addr('wViewActive')+1)<<8),72*4+(before+2)%4,'the second heading reached VRAM');
   assert.equal(get('wState'),0);
   const elapsed=(get('wGameTickSerial')-serial+256)%256;
   console.log('Dual-ghost turn burst: exactly two turns; world ticks',elapsed);
   assert.ok(elapsed>=68 && elapsed<=72,'world keeps ticking during input burst');
  }
 }
 console.log('Stationary dual-ghost display and CPU timing',results);
})().catch(e=>{console.error(e);process.exitCode=1});
