// Independent emulator verification of every map pose against the host's
// ray projection reference (the reference is not part of the ROM).
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const ref=fs.readFileSync(path.join(root,'obj/runtime-reference.bin'));
const entry=name=>{const m=sym.match(new RegExp('^([0-9a-f]+):([0-9a-f]+) '+name+'$','m'));assert.ok(m,name);return [parseInt(m[1],16),parseInt(m[2],16)]};
const addr=name=>entry(name)[1];
const off=name=>{const [b,a]=entry(name);return b?b*16384+a-16384:a};
const local=c=>rom[off('DemoGlobalToLocal')+c],region=c=>rom[off('DemoGlobalRegions')+c];
const count=rom.readUInt16LE(off('DemoGlobalCellCount'));
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(rom.length);emu.HEAP8.set(rom,p);
 const e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
 const pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
 const read=a=>emu._emulator_read_mem(e,a);
 const set=(n,v)=>emu._emulator_write_mem(e,addr(n),v);
 const get=n=>read(addr(n));
 const word=n=>get(n)+(read(addr(n)+1)<<8);
 const ticks=()=>emu._emulator_get_ticks_f64(e);
 const step=n=>{const end=ticks()+n;for(let i=0;ticks()<end;i++){assert.ok(i<10000);emu._emulator_run_until_f64(e,end)}};
 const run=n=>step(n*70224);
 const wait=()=>{for(let i=0;get('wLoopPhase')!==0;i++){assert.ok(i<2000);step(128)}};
 const press=k=>{emu['_set_joyp_'+k](e,1);run(2);emu['_set_joyp_'+k](e,0);run(15)};
 run(30);for(let i=0;i<6;i++)press('A');run(90);
 let last=-1,frames=[],gaps=[],maxPrivate=0;
 const stride=process.env.STRIDE?Number(process.env.STRIDE):1;
 const cells=[...new Set([...Array.from({length:Math.ceil(count/stride)},(_,i)=>i*stride),...(process.env.EXTRA_CELLS||"").split(",").filter(Boolean).map(Number)])].sort((a,b)=>a-b);
 for(const c of cells){
  for(let d=0;d<4;d++){
   wait();
   if(region(c)!==last){
    last=region(c);
    const from=off('MapData'+last),dest=addr('MapOverlay'),len=addr('MapOverlayEnd')-dest;
    for(let k=0;k<len;k++)emu._emulator_write_mem(e,dest+k,rom[from+k]);
    for(let k=0;k<208;k++)emu._emulator_write_mem(e,addr('MapWallKinds')+k,rom[from+len+k]);
   }
   for(const [n,v] of Object.entries({wLocation:local(c),wFacing:d,wMapRegion:last,wState:0,wFloorOpen:0,wPaused:0,wGhostCount:0,wGhostMode:0,wGhostMode2:0,wGhostWarn:0,wGhostWarn2:0,wMenu:0,wHint:0,wRoomSubject:0,wHintBank:0,wDirty:1,wStamina:10}))set(n,v);
   emu._emulator_write_mem(e,addr('wHint')+1,0);
   const target=c*4+d,start=ticks(),game=get('wGameTickSerial');
   for(let i=0;word('wViewActive')!==target||get('wDrawRow')!==18||get('wRuntimePending');i++){
    assert.ok(i<100,'render timeout '+target+' error '+get('wRuntimeError'));
    run(1);
    if(process.env.TRACE_TARGET===String(target)) console.log('trace',i+1,(ticks()-start)/70224,(get('wGameTickSerial')-game+256)%256,get('wLoopPhase'),read(0xff44),get('wRuntimePending'),get('wRuntimeGroup'),get('wDecodedTiles'),get('wUploadedTiles'),get('wDrawRow'));
   }
   const elapsed=(ticks()-start)/70224, gameTicks=(get('wGameTickSerial')-game+256)%256;
   if(Math.abs(elapsed-gameTicks)>1.05)console.log('time gap',target,elapsed,gameTicks);
   frames.push(elapsed);gaps.push(Math.abs(elapsed-gameTicks));maxPrivate=Math.max(maxPrivate,get('wRuntimeCount'));
   assert.equal(get('wRuntimeError'),0,'projection lookup or tile slot limit');
   if(process.env.VERIFY_VRAM){
    for(let guard=0;read(0xff44)<148||read(0xff44)>151;guard++){
     assert.ok(guard<310,'LCD reaches readable VBlank');
     step(256);
    }
    const map=(read(0xff40)&8)?0x9c00:0x9800, art=(read(0xff40)&16)?0x8000:0x9000;
    for(let t=0;t<160;t++){
     const x=t%20,y=Math.floor(t/20);
     if(y===0&&(x<11||x>=17))continue; // HUD
     const id=read(map+y*32+x);
     const address=id<128?art+id*16:0x8800+(id-128)*16;
     const data=Buffer.from(Array.from({length:16},(_,i)=>read(address+i)));
     assert.deepEqual(data,ref.subarray((target*160+t)*16,(target*160+t+1)*16),`VRAM pose ${target} tile ${t}`);
    }
   }
   for(let t=0;t<160;t++){
    const id=read(addr('wRuntimeMap')+t);
    const data=id>=128?rom.subarray(off('DemoCommon')+(id-128)*16,off('DemoCommon')+(id-127)*16):
          Buffer.from(Array.from({length:16},(_,i)=>read(addr('wDecodedArt')+id*16+i)));
    assert.deepEqual(data,ref.subarray((target*160+t)*16,(target*160+t+1)*16),`pose ${target} tile ${t}`);
   }
  }
  if(c%32===0)console.log('verified through cell',c);
 }
 console.log('verified poses',frames.length,'avg frames',frames.reduce((a,b)=>a+b,0)/frames.length,'max',Math.max(...frames),'max missing ticks',Math.max(...gaps),'private tiles max',maxPrivate);
})().catch(e=>{console.error(e);process.exitCode=1});
