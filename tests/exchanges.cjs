const assert = require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const addr=name=>parseInt(sym.match(new RegExp('^[0-9a-f]+:([0-9a-f]+) '+name+'$','m'))[1],16);
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(rom.length); emu.HEAP8.set(rom,p);
 const e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
 assert.ok(e);const pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
 const run=n=>{const end=emu._emulator_get_ticks_f64(e)+n*70224;for(let i=0;emu._emulator_get_ticks_f64(e)<end;i++){assert.ok(i<n*5+30);emu._emulator_run_until_f64(e,end)}};
 const get=(name,offset=0)=>emu._emulator_read_mem(e,addr(name)+offset);
 const set=(name,v,offset=0)=>emu._emulator_write_mem(e,addr(name)+offset,v);
 const press=key=>{emu['_set_joyp_'+key](e,1);run(2);emu['_set_joyp_'+key](e,0);run(12)};
 const seq=(...s)=>s.forEach(press);
 run(20);
 for(let i=0;i<5;i++)press('A');
 assert.equal(get('wState'),0);
 const noGhosts=()=>{set('wGhostCount',0);set('wGhostMode',0);set('wGhostMode2',0)};
 const face=direction=>{const d=(direction-get('wFacing')+4)%4;if(d)press(['','right','down','left'][d]);assert.equal(get('wFacing'),direction)};
 const neighbors=cell=>Array.from({length:4},(_,d)=>get('MapNeighbors',cell*4+d));
 const advance=direction=>{if(!get('wStamina')){run(80);assert.ok(get('wStamina')>0)};face(direction);press('up');};
 const place=cell=>{
  const from=get('wLocation');
  if(from===cell)return;
  const visited=new Set([from]),queue=[[from,[]]];
  for(const [at,steps] of queue){
   if(at===cell){for(const [d,next] of steps){advance(d);assert.equal(get('wLocation'),next,'walkable route');}return;}
   for(const [d,n] of neighbors(at).entries()) if(n!==255&&!visited.has(n)){visited.add(n);queue.push([n,[...steps,[d,n]]])}
  }
  assert.fail('no real path '+get('wMapRegion')+':'+from+' -> '+cell);
 };
 const enter=(region,gate,direction,required)=>{
  assert.equal(get('wMapRegion'),0);assert.equal(get('wReturned'),required);assert.equal(get('wInventory'),required);
  place(gate);advance(direction);run(30);
  assert.equal(get('wMapRegion'),region);
  assert.equal(get('wGhostCount'),region>=3?2:1);
  noGhosts();
 };
 const returnHub=(exit,direction,required)=>{
  place(exit);advance(direction);run(30);
  assert.equal(get('wMapRegion'),0);assert.equal(get('wReturned'),required);assert.equal(get('wInventory'),required);assert.equal(get('wGhostCount'),0);
 };
 const retry=()=>{set('wState',5);press('A');run(30);assert.equal(get('wMapRegion'),0)};
 const inspect=(cell,target)=>{place(cell);assert.equal(get('wMenu'),0);seq('A','A');for(let i=0;i<target;i++)press('down');press('A');run(20)};
 const option=i=>{for(let j=0;j<i;j++)press('down');press('A');run(20)};
 const puzzle=(c,t,...options)=>options.forEach(i=>{inspect(c,t);option(i)});
 const use=(cell,tool,target)=>{place(cell);assert.equal(get('wMenu'),0);seq('A','down','A');const list=Array.from({length:get('wToolCount')},(_,i)=>get('wToolList',i)); const index=list.indexOf(tool);assert.notEqual(index,-1,'missing tool '+tool+' '+list);for(let i=0;i<index;i++)press('down');press('A');for(let i=0;i<target;i++)press('down');press('A');run(20)};
 const held=i=>(get('wExchangeHeld',i>>3)>>(i&7))&1;
 const done=i=>(get('wExchangeDone',i>>3)>>(i&7))&1;
 const trade=(i,c)=>{assert.equal(held(i),1);inspect(c,0);use(c,11+i,2);assert.equal(held(i),1,'wrong target preserves amenity');use(c,11+i,0);assert.equal(held(i),0);assert.equal(done(i),1);inspect(c,0)};
 const verifyClosets=process.argv.includes('--closets');
 const checkCloset=(i,cell,source,sourceTarget,gate,direction,required)=>{
  if(!verifyClosets)return;
  const mask=1<<i;
  assert.equal(get('wClosetOpened')&mask,0);
  inspect(cell,3);assert.equal(get('wState'),0,'locked closet is not a refuge');
  inspect(source,sourceTarget);assert.equal(get('wClosetKeys')&mask,mask);
  // A normal closet is always usable, but using the key on it is wrong.
  use(source,17+i,0);assert.equal(get('wClosetKeys')&mask,mask,'wrong closet keeps key');
  inspect(source,0);assert.equal(get('wState'),3,'ordinary closet still works');press('A');run(20);
  assert.equal(get('wState'),0);
  retry();enter(i+1,gate,direction,required);
  assert.equal(get('wClosetKeys')&mask,mask,'unspent key survives retry');
  use(cell,17+i,0);assert.equal(get('wClosetKeys')&mask,mask,'wrong furniture keeps key');
  use(cell,17+i,3);assert.equal(get('wState'),0,'unlock is not automatic hiding');
  assert.equal(get('wClosetKeys')&mask,0);assert.equal(get('wClosetOpened')&mask,mask);
  inspect(cell,3);assert.equal(get('wState'),3,'unlocked closet is usable');press('A');run(20);
  retry();enter(i+1,gate,direction,required);
  assert.equal(get('wClosetOpened')&mask,mask,'unlocked closet survives retry');
  inspect(source,sourceTarget);assert.equal(get('wClosetKeys')&mask,0,'spent key cannot be found again');
  inspect(cell,3);assert.equal(get('wState'),3,'closet remains usable after retry');press('A');run(20);
 };
 enter(1,82,0,0);
 checkCloset(0,4,50,1,82,0,0);
 inspect(48,1);use(79,11,0);assert.equal(held(0),1,'ordinary guest does not accept exchange');trade(0,47);
 retry();enter(1,82,0,0);assert.equal(done(0),1);inspect(48,1);assert.equal(held(0),0);
 use(1,15,1);puzzle(1,1,0);puzzle(1,1,1);
 use(5,9,0);puzzle(5,0,0,2,1);inspect(5,0);use(4,4,0);assert.equal(get('wInventory'),1);
 retry();enter(1,82,0,0);inspect(4,0);assert.equal(get('wInventory'),1,'unreturned match is recoverable');
 returnHub(38,2,1);place(85);advance(3);run(20);assert.equal(get('wMapRegion'),0);enter(2,84,1,1);
 checkCloset(1,8,32,1,84,1,1);
 inspect(9,0);use(10,5,2);inspect(10,3);trade(1,77);
 puzzle(8,0,2);use(8,7,0);puzzle(8,0,1);inspect(8,0);use(8,5,0);assert.equal(get('wInventory'),3);
 retry();assert.equal(get('wBottle'),1,'empty reusable bottle survives loss of unreturned oil');enter(2,84,1,1);use(8,5,0);assert.equal(get('wInventory'),3,'unreturned oil is recoverable');
 returnHub(54,3,3);enter(3,85,3,3);
 checkCloset(2,13,35,1,85,3,3);
 inspect(24,1);puzzle(13,0,0,1);use(13,8,0);inspect(13,0);trade(2,84);
 puzzle(14,0,1);inspect(14,0);
 use(15,10,2);puzzle(15,0,2);use(15,6,0);assert.equal(get('wInventory'),7);
 retry();enter(3,85,3,3);inspect(15,0);assert.equal(get('wInventory'),7,'unreturned lantern is recoverable');
 returnHub(17,3,7);enter(4,86,0,7);
 checkCloset(3,99,31,2,86,0,7);
 inspect(27,1);trade(3,26);use(99,16,0);puzzle(99,0,1);
 puzzle(100,0,1);puzzle(97,2,1,0,1);inspect(97,0);
 assert.equal(get('wMechanisms')&8,8);
 for(let i=0;i<4;i++)assert.equal(done(i),1);
 use(98,3,0);option(3);use(98,2,0);option(1);use(98,1,0);assert.equal(get('wState'),6);
 assert.equal(get('wClosetOpened'),verifyClosets?15:0,'all optional, not required for ending');
 assert.equal(get('wClosetKeys'),0);
 if(verifyClosets)console.log('4 optional closets tested: locked, wrong use, retry, opened, can hide after retry');
 console.log('4 guest exchanges, no wrong-target consumption, retry-safe progression, full physical tool chain with real map movement and ritual verified');
})().catch(e=>{console.error(e);process.exitCode=1});
