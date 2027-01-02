// Native ROM regression: real directional input triggers only the entered
// creaky tile. Fixture data sets the ghost at known straight-line distances.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const entry=n=>{const m=sym.match(new RegExp('^([0-9a-f]+):([0-9a-f]+) '+n+'$','m'));assert.ok(m,n);return [parseInt(m[1],16),parseInt(m[2],16)]};
const addr=n=>entry(n)[1],off=n=>{const [b,a]=entry(n);return b?b*16384+a-16384:a};
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(rom.length);emu.HEAPU8.set(rom,p);
 const e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
 const pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
 const read=a=>emu._emulator_read_mem(e,a),write=(a,v)=>emu._emulator_write_mem(e,a,v);
 const get=n=>read(addr(n)),set=(n,v)=>write(addr(n),v),ticks=()=>emu._emulator_get_ticks_f64(e);
 const step=n=>{const end=ticks()+n;for(let i=0;ticks()<end;i++){assert.ok(i<10000);emu._emulator_run_until_f64(e,end)}};
 const run=n=>step(n*70224);
 const wait=()=>{for(let i=0;get('wLoopPhase')!==0;i++){assert.ok(i<3000);step(128)}};
 const press=k=>{emu['_set_joyp_'+k](e,1);run(2);emu['_set_joyp_'+k](e,0);run(18);for(let i=0;get('wMoveQueued');i++){assert.ok(i<120);run(1)}wait()};
 run(30);for(let i=0;i<7;i++)press('A');run(60);wait();
 const N=(addr('MapSightNeighbors')-addr('MapNeighbors'))/4;
 const local=c=>rom[off('DemoGlobalToLocal')+c];
 const results=[];
 const expected=[[],[],[],[64,225,236,241,265,274],[90,96,285,288,302,305]];
 for(let r=0;r<5;r++){
  const base=off('MapData'+r),dst=addr('MapOverlay'),len=addr('MapOverlayEnd')-dst;
  const field=(name,i)=>rom[base+addr(name)-dst+i];
  const nb=c=>Array.from({length:4},(_,d)=>field('MapNeighbors',4*c+d));
  const sound=c=>field('MapRoomDoorSound',c);
  const xy=c=>[field('MapCrystalXY',c*2),field('MapCrystalXY',c*2+1)];
  const distance=(a,b)=>{const [x,y]=xy(a),[u,v]=xy(b);return (x-u)**2+(y-v)**2};
  const cells=Array.from({length:N},(_,i)=>i).filter(i=>nb(i).some(n=>n!==255));
  const traps=cells.filter(c=>sound(c)===5);
  assert.deepEqual(traps,expected[r].map(local).sort((a,b)=>a-b),'only planned floor tiles are marked');
  if(!r)continue;
  for(let k=0;k<len;k++)write(dst+k,rom[base+k]);
  for(let k=0;k<208;k++)write(addr('MapWallKinds')+k,rom[base+len+k]);
  for(const trap of traps){
   const [exit,from]=nb(trap).entries().find(([,n])=>n!==255&&sound(n)===0);
   const heading=exit^2;
   for(const [label,min,max,mode] of [['near',1,4,3],['heard',5,36,5],['far',37,99999,1]]){
    const targets=cells.filter(c=>c!==from&&c!==trap&&distance(c,trap)>=min&&distance(c,trap)<=max);
    targets.sort((a,b)=>label==='far'?distance(a,trap)-distance(b,trap):distance(b,trap)-distance(a,trap));
    const ghost=targets[0];
    assert.notEqual(ghost,undefined,label+' test target');
    const [gx,gy]=xy(ghost);
    // Facing away from both the source and destination makes this an
    // independent hearing test rather than a visual detection.
    const facing=[0,1,2,3].find(d=>[from,trap].every(c=>{
     const [x,y]=xy(c);
     return !(d===0&&x===gx&&y<gy || d===1&&y===gy&&x>gx ||
              d===2&&x===gx&&y>gy || d===3&&y===gy&&x<gx);
    }));
    assert.notEqual(facing,undefined);
    wait();
    const setup={wLocation:from,wFacing:heading,wMapRegion:r,wState:0,wPaused:0,wFloorOpen:0,wGhostCount:1,
     wEnemy:ghost,wGhostGoal:ghost,wGhostMode:1,wGhostFacing:facing,wGhostWarn:0,wTimer:245,wGhostRng:1,
     wGhostMode2:0,wGhostWarn2:0,wActionNoise:0,wNoiseNotice:0,wCreakReady:0,wMoveSoundFrames:0,wMoveSoundPending:0,
     wHeartSoundFrames:0,wMoveDelay:0,wMoveQueued:0,wDirty:1,wMenu:0,wHint:0,wRoomSubject:0,
     wHintWait:0,wHintBank:0,wClosetOpened:255,wStamina:10,wStaminaWait:0};
    const prepare=()=>{
     wait();for(const [n,v] of Object.entries(setup))set(n,v);
     write(addr('wHint')+1,0);
     run(55);wait();
     assert.equal(get('wGhostMode'),1,'ghost does not see hero before entry');
     assert.equal(get('wRuntimeAxis'),5,'only the directly ahead trap uses the special floor material');
    };
    const inspect=()=>{
     press('A');press('A');run(35);wait();
     assert.equal(get('wMenu'),0,'inspect directly describes the board');
     assert.equal(get('wCreakReady'),1,'inspection prepares one step');
     assert.equal(get('wHint')+(read(addr('wHint')+1)<<8),addr('DemoTextCreakFloor'));
     assert.equal(get('wNoiseNotice'),0,'quiet examination does not make a noise');
    };
    prepare();
    emu._set_joyp_up(e,1);
    for(let i=0;get('wLocation')!==trap;i++){assert.ok(i<120,'real movement reaches the creaky cell');run(1)}
    emu._set_joyp_up(e,0);wait();
    assert.ok(get('wNoiseNotice')>100,'every creak is announced');
    assert.equal(get('wGhostMode'),mode,label+' distance changes only hearing response');
    assert.equal(get('wGhostGoal'),label==='far'?ghost:trap);
    if(label==='near'){
     assert.equal(get('wGhostWarn'),1);
     // The result requires A/B; direction presses cannot dismiss it
     // or consume the prepared safe step.
     for(const acknowledge of ['A','B']){
      prepare();
      inspect();
      for(const direction of ['up','down','left','right']){
       press(direction);
       assert.equal(get('wLocation'),from);
       assert.equal(get('wFacing'),heading);
       assert.equal(get('wCreakReady'),1);
       assert.equal(get('wHint')+(read(addr('wHint')+1)<<8),addr('DemoTextCreakFloor'));
       assert.equal(get('wMoveQueued'),0);
      }
      {
       press(acknowledge);
       assert.equal(get('wCreakReady'),1,'acknowledging the inspection preserves the safe step');
       assert.equal(get('wMenu'),0,'acknowledgment does not open commands');
       assert.equal(get('wHint')+(read(addr('wHint')+1)<<8),0,'floor message closes');
      }
      const beforeSound=read(addr('wMoveSoundNext'))+(read(addr('wMoveSoundNext')+1)<<8);
      press('up');assert.equal(get('wLocation'),trap);
      assert.equal(get('wNoiseNotice'),0,'the next inspected step is quiet even within two cells');
      assert.equal(get('wGhostMode'),1,'inspection and careful crossing do not alert the ghost');
      assert.equal(get('wCreakReady'),0,'safe crossing is consumed');
      assert.equal(read(addr('wMoveSoundNext'))+(read(addr('wMoveSoundNext')+1)<<8),beforeSound,'careful walking starts no movement sound');
      assert.equal(get('wMoveSoundPending'),0);
     }
     // A separate command following acknowledgment still cancels it.
     prepare();inspect();press('B');press('A');
     assert.notEqual(get('wMenu'),0,'new command can be opened after acknowledging');
     assert.equal(get('wCreakReady'),0,'new command cancels safe preparation');
    }
    if(label==='far'){
     const next=read(addr('wMoveSoundNext'))+(read(addr('wMoveSoundNext')+1)<<8);
     assert.ok(next>=addr('CreakFloorSound')+3&&next<=addr('CreakFloorSound')+12,'floor-specific native noise cue starts');
     assert.ok(read(0xff26)&8,'CH4 sounds');
     // Wait out the notice and then leave the trap normally.
     set('wGhostMode',0);set('wGhostCount',0);run(125);wait();
     assert.equal(get('wNoiseNotice'),0);
     press('down');assert.equal(get('wNoiseNotice'),0,'turning on a trap does not trigger it');
     press('up');assert.equal(get('wLocation'),from);assert.equal(get('wNoiseNotice'),0,'ordinary departure does not creak');
     run(35);press('down');run(35);assert.equal(get('wRuntimeAxis'),5);
     inspect();press('B');
     press('down');run(35);
     assert.equal(get('wCreakReady'),0,'turning away cancels preparation');
     const reverse=nb(from)[heading^2];
     assert.equal(get('wRuntimeAxis')===5,reverse!==255&&sound(reverse)===5,
                  'other positions have their regular floor unless directly ahead');
     press('down');run(35);
     inspect();
     press('select');run(35);
     assert.equal(get('wCreakReady'),0,'opening the floor map cancels preparation');
     press('B');run(35); // close map
     press('B');run(35); // acknowledge inspection
     if(get('wMenu'))press('B');
     press('up');assert.equal(get('wLocation'),trap);
     assert.ok(get('wNoiseNotice')>0,'a later approach without fresh inspection creaks again');
    }
    results.push({region:r,cell:trap,label,distanceSquared:distance(ghost,trap)});
   }
  }
 }
 console.log('All 12 loose boards: close/far hearing, visible next-cell seam, one-step quiet inspection, cancellation, native SFX and no repeated trigger verified',results.length);
 assert.ok(results.some(x=>x.label==='near'&&x.distanceSquared===4),'exactly two cells detected');
 assert.ok(results.some(x=>x.label==='heard'&&x.distanceSquared===36),'exactly six cells heard');
 assert.ok(results.some(x=>x.label==='far'&&x.distanceSquared===37),'just outside the radius is silent to the ghost');
})().catch(e=>{console.error(e);process.exitCode=1});
