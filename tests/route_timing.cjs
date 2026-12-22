// Real game-loop timing with two cold, opposite long-distance patrol goals,
// including concurrent background drawing. No diagnostic boot code.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const entry=name=>{const m=sym.match(new RegExp('^([0-9a-f]+):([0-9a-f]+) '+name+'$','m'));assert.ok(m,name);return [parseInt(m[1],16),parseInt(m[2],16)]};
const addr=n=>entry(n)[1],off=n=>{const [b,a]=entry(n);return b?b*16384+a-16384:a};
const N=(addr('MapSightNeighbors')-addr('MapNeighbors'))/4;
function oracle(neighbors,a){
 const dist=Array(N).fill(255),first=Array(N).fill(255),q=[a];dist[a]=0;first[a]=a;
 for(let i=0;i<q.length;i++){const u=q[i];for(const v of neighbors[u])if(v!==255&&dist[v]===255){dist[v]=dist[u]+1;first[v]=u===a?v:first[u];q.push(v)}}
 return {dist,first};
}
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
 run(30);for(let i=0;i<6;i++)press('A');run(90);wait();
 const results=[];
 for(const r of [3,4]){
  const from=off('MapData'+r),dest=addr('MapOverlay'),len=addr('MapOverlayEnd')-dest;
  for(let k=0;k<len;k++)write(dest+k,rom[from+k]);
  for(let k=0;k<208;k++)write(addr('MapWallKinds')+k,rom[from+len+k]);
  const graph=Array.from({length:N},(_,i)=>Array.from(rom.subarray(from+4*i,from+4*i+4)));
  const cells=Array.from({length:N},(_,i)=>i).filter(i=>graph[i].some(n=>n!==255));
  const pairs=[];
  for(const a of cells){const {dist,first}=oracle(graph,a);for(const b of cells)if(dist[b]&&dist[b]!==255)pairs.push({a,b,dist:dist[b],next:first[b]})}
  pairs.sort((a,b)=>b.dist-a.dist);
  const p1=pairs[0],p2=pairs.find(p=>p.a!==p1.a&&p.b!==p1.b);
  const rooms=from+addr('MapRoomExits')-dest;
  const hero=cells.find(c=>rom[rooms+c]!==255&&![p1.a,p1.next,p2.a,p2.next].includes(c));
  assert.ok(hero!==undefined);
  const setup={wLocation:hero,wFacing:(rom[rooms+hero]+2)%4,wMapRegion:r,wState:0,wPaused:0,wFloorOpen:0,wGhostCount:2,
   wEnemy:p1.a,wGhostGoal:p1.b,wGhostMode:1,wGhostFacing:0,wGhostWarn:0,wTimer:24,
   wEnemy2:p2.a,wGhostGoal2:p2.b,wGhostMode2:1,wGhostFacing2:0,wGhostWarn2:0,wTimer2:24,
   wRouteRegion0:255,wRouteRegion1:255,wRouteReplace:0,wDirty:1,wMenu:0,wHint:0,wRoomSubject:0,wHintBank:0,wClosetOpened:255,wStamina:10};
  for(const [n,v] of Object.entries(setup))set(n,v);
  write(addr('wHint')+1,0);
  const start=ticks(),serial=get('wGameTickSerial');
  let elapsed=0,gameTicks=0;
  while(gameTicks<24){
    run(1);wait();elapsed=(ticks()-start)/70224;gameTicks=(get('wGameTickSerial')-serial+256)%256;
    assert.ok(elapsed<26,'game loop missed frames during path preparation');
    if(gameTicks<24){assert.equal(get('wEnemy'),p1.a);assert.equal(get('wEnemy2'),p2.a)}
  }
  assert.equal(get('wState'),0,'no false sighting through room boundary');
  assert.equal(get('wEnemy'),p1.next,'first ghost takes exact next step on 24th tick');
  assert.equal(get('wEnemy2'),p2.next,'second ghost takes exact next step on 24th tick');
  assert.ok(Math.abs(elapsed-gameTicks)<=1.05,'no extra missing game ticks');
  results.push({region:r,distances:[p1.dist,p2.dist],elapsed,gameTicks});
 }
 console.log('Real game dual-ghost route preparation and frame timing',results);
})().catch(e=>{console.error(e);process.exitCode=1});
