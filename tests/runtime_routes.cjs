// Exercise the actual assembled PathStep/SquaredEnemyDistance routines on every
// valid source/target pair. Diagnostic copy replaces only Main's boot code;
// production ROM is unchanged. Independent oracles cover BFS and squared Euclidean distance.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const entry=name=>{const m=sym.match(new RegExp('^([0-9a-f]+):([0-9a-f]+) '+name+'$','m'));assert.ok(m,name);return [parseInt(m[1],16),parseInt(m[2],16)]};
const addr=n=>entry(n)[1],off=n=>{const [b,a]=entry(n);return b?b*16384+a-16384:a};
const bytes=(...a)=>a.flat();
const abs=(op,n)=>[op,n&255,n>>8];
// Use dedicated scratch bytes from the end of the route queue page. This
// harness is isolated, so the real game never reads or writes these addresses.
const mailbox=0xdde0,from=mailbox+1,to=mailbox+2,result=mailbox+3;
const boot=addr('Main'),code=[];
const emit=(...a)=>code.push(...bytes(...a));
emit(0xf3,0x31,0xff,0xdf,0xaf,0xe0,0x40); // DI, SP, LCD off
emit(0x3e,0xff,abs(0xea,addr('wRouteRegion0')),abs(0xea,addr('wRouteRegion1')));
emit(0xaf,abs(0xea,addr('wRouteReplace')),abs(0xea,mailbox));
const loop=boot+code.length;
emit(abs(0xfa,mailbox),0xb7,0x28,0); const waitJump=code.length-1;
emit(0xfe,0x03,0x28,0); const doneJump=code.length-1;
emit(0x57,abs(0xfa,to),0x47,abs(0xfa,from),0x4f,0x7a,0xfe,0x02,0x28,0);
const noiseJump=code.length-1;
emit(0x79,abs(0xcd,addr('PathStep')),0x18,0);const afterJump=code.length-1;
const noise=boot+code.length;
emit(0x78,abs(0xea,addr('wLocation')),0x79,abs(0xcd,addr('SquaredEnemyDistance')));
const after=boot+code.length;
emit(abs(0xea,result),0x3e,0x03,abs(0xea,mailbox),abs(0xc3,loop));
for(const [i,t] of [[waitJump,loop],[doneJump,loop],[noiseJump,noise],[afterJump,after]])code[i]=(t-(boot+i+1))&255;
const diagnostic=Buffer.from(rom);Buffer.from(code).copy(diagnostic,boot);
function oracle(neighbors,start){
 const dist=new Array(104).fill(255),first=new Array(104).fill(255),q=[start];dist[start]=0;first[start]=start;
 for(let i=0;i<q.length;i++){
  const n=q[i];
  for(const v of neighbors[n])if(v!==255&&dist[v]===255){
   dist[v]=dist[n]+1;first[v]=n===start?v:first[n];q.push(v);
  }
 }
 return {dist,first};
}
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(diagnostic.length);emu.HEAP8.set(diagnostic,p);
 const e=emu._emulator_new_simple(p,diagnostic.length,48000,4096,2);
 const read=a=>emu._emulator_read_mem(e,a),write=(a,v)=>emu._emulator_write_mem(e,a,v);
 const ticks=()=>emu._emulator_get_ticks_f64(e);
 const step=n=>{const end=ticks()+n;for(let i=0;ticks()<end;i++){assert.ok(i<10000);emu._emulator_run_until_f64(e,end)}};
 const run=(a,b,mode)=>{
  write(from,a);write(to,b);write(mailbox,mode);
  const t=ticks();for(let i=0;read(mailbox)!==3;i++){assert.ok(i<500,'route timeout');step(256)}
  return [read(result),ticks()-t];
 };
 step(300000);
 assert.equal(read(mailbox),0,'diagnostic initialized');
 let pairs=0,noise=0,worst=0,worstCase=null,noiseWorst=0,hotWorst=0;
 const timing=[];
 for(let r=0;r<5;r++){
  const src=off('MapData'+r),dest=addr('MapOverlay'),len=addr('MapOverlayEnd')-dest;
  for(let i=0;i<len;i++)write(dest+i,rom[src+i]);
  write(addr('wMapRegion'),r);write(addr('wRouteRegion0'),255);write(addr('wRouteRegion1'),255);
  const neighbors=Array.from({length:104},(_,i)=>Array.from(rom.subarray(src+4*i,src+4*i+4)));
  const cells=Array.from({length:104},(_,i)=>i).filter(i=>neighbors[i].some(n=>n!==255));
  const expected=new Map(cells.map(c=>[c,oracle(neighbors,c)]));
  let regionWorst=0;
  for(const goal of cells){
   const ordered=[...cells].sort((a,b)=>expected.get(b).dist[goal]-expected.get(a).dist[goal]);
   // Farthest origin is cold: includes all possible shortest paths from goal.
   for(let i=0;i<ordered.length;i++){
    const a=ordered[i];const [actual,cycles]=run(a,goal,1);pairs++;
    assert.equal(actual,expected.get(a).first[goal],`region ${r}: ${a}->${goal}`);
    if(i===0){regionWorst=Math.max(regionWorst,cycles);if(cycles>worst){worst=cycles;worstCase=[r,a,goal]}}
    else hotWorst=Math.max(hotWorst,cycles);
   }
  }
  // Check the exact squared distance shared by orb, heartbeat and hearing
  // for every pair, independent of access through corridors and doors.
  const xy=addr('MapCrystalXY')-dest+src;
  for(const a of cells)for(const b of cells){
   const [actual,cycles]=run(a,b,2);noise++;
   const dx=rom[xy+2*a]-rom[xy+2*b],dy=rom[xy+2*a+1]-rom[xy+2*b+1];
   const d=Math.min(dx*dx,100)+Math.min(dy*dy,100);
   assert.equal(actual,d,`squared distance region ${r}: ${a}->${b}`);
   noiseWorst=Math.max(noiseWorst,cycles);
  }
  timing.push([r,regionWorst]);console.log('route region',r,'cells',cells.length,'max cold cycles',regionWorst);
 }
 console.log({pairs,noise,worst,worstCase,noiseWorst,hotWorst,timing});
})().catch(e=>{console.error(e);process.exitCode=1});
