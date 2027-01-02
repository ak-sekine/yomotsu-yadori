const assert = require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const entry=name=>{const m=sym.match(new RegExp('^([0-9a-f]+):([0-9a-f]+) '+name+'$','m'));return [parseInt(m[1],16),parseInt(m[2],16)]};
const addr=name=>entry(name)[1];
const romOffset=name=>{const [bank,a]=entry(name);return bank?bank*0x4000+a-0x4000:a};
const decoder=require('./text_codes.cjs')(rom,romOffset);
const localId=cell=>rom[romOffset('DemoGlobalToLocal')+cell];
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(rom.length); emu.HEAP8.set(rom,p);
 const e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
 assert.ok(e);const pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
 const run=n=>{const end=emu._emulator_get_ticks_f64(e)+n*70224;for(let i=0;emu._emulator_get_ticks_f64(e)<end;i++){assert.ok(i<n*5+30);emu._emulator_run_until_f64(e,end)}};
 const get=(name,offset=0)=>emu._emulator_read_mem(e,addr(name)+offset);
 const set=(name,v,offset=0)=>emu._emulator_write_mem(e,addr(name)+offset,v);
 const pressRaw=key=>{for(let n=0;['A','B'].includes(key) && [0,2].includes(get('wState')) && !get('wMenu') && (get('wHint')||get('wHint',1)) && get('wHintWait') && !get('wFloorOpen') && !get('wPaused');n++){assert.ok(n<120,'inspection acknowledgment becomes available');run(1)}emu['_set_joyp_'+key](e,1);run(2);emu['_set_joyp_'+key](e,0);run(12);if(get('wMoveQueued')){for(let n=0;get('wMoveQueued');n++){assert.ok(n<120,'queued movement is accepted');run(1)}for(let n=0;get('wLoopPhase')!==0;n++){assert.ok(n<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256)}}};
 const press=key=>{
  if(['right','left','up','down'].includes(key) && [0,2].includes(get('wState')) && !get('wMenu') && !get('wFloorOpen') && !get('wPaused')){
   for(let i=0;get('wHint')||get('wHint',1);i++){
    assert.ok(i<4,'acknowledge result before moving');pressRaw('B');if(get('wMenu'))pressRaw('B');
   }
  }
  pressRaw(key);
 };
 const seq=(...s)=>s.forEach(press);
 run(20);
 for(let i=0;i<7;i++)press('A');
 assert.equal(get('wState'),0);
 // This deterministic route deliberately disables the pursuing ghosts.
 // A region entry can already have switched to chase before the fixture
 // disables them, so normalize the test state at a visible-frame boundary.
 const noGhosts=()=>{
  const read=a=>emu._emulator_read_mem(e,a);
  for(let guard=0;get('wLoopPhase')!==0;guard++){
   assert.ok(guard<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256);
  }
  set('wGhostCount',0);set('wGhostMode',0);set('wGhostMode2',0);
  set('wGhostWarn',0);set('wGhostWarn2',0);set('wState',0);set('wDirty',1);
 };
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
  assert.equal(get('wLocation'),localId(317+region),'enter at the outer edge of that stage');
  assert.equal((get('wFacing')+[0,2,3,1,0][region])%4,direction,'world heading is continuous entering the wing');
  assert.equal(get('wGhostCount'),1);
  // Check the real patrol before disabling it for the puzzle route.
  if(region===4){
   assert.equal(get('wEnemy'),localId(293),'ghost begins in the deep farewell corridor');
   for(let n=0;get('wDirty')||get('wRuntimePending')||get('wDrawRow')!==18;n++){
    assert.ok(n<80,'entry view finishes rendering');run(1);
   }
   assert.equal(get('wState'),0,'no immediate pursuit');
   assert.equal(get('wGhostMode'),1,'initial ghost is patrolling');
   assert.equal(get('wGhostWarn'),0,'no immediate discovery');
   assert.equal(get('wSpiritActive'),0,'ghost is not visible at the entry');
  }
  noGhosts();
 };
 const returnHub=(exit,direction,required)=>{
  place(exit);const heading=(direction+[0,2,3,1,0][get('wMapRegion')])%4;advance(direction);run(30);assert.equal(get('wFacing'),heading,'world heading is continuous returning to the hub');
  assert.equal(get('wMapRegion'),0);assert.equal(get('wReturned'),required);assert.equal(get('wInventory'),required);assert.equal(get('wGhostCount'),0);
  assert.equal(get('wHint')|get('wHint',1),0,'return to hub never requires message acknowledgment');
  assert.equal(get('wMenu'),0);
  const arrived=get('MapGlobalId',2*get('wLocation'))|(get('MapGlobalId',2*get('wLocation')+1)<<8);
  assertPanel('Arrival'+arrived);
 };
 const retry=()=>{set('wState',5);set('wCaughtWait',90);set('wDirty',1);for(let n=0;get('wCaughtWait')||get('wDrawRow')!==18||get('wDirty');n++){assert.ok(n<260);run(1)}press('A');run(30);assert.equal(get('wMapRegion'),0)};
 const inspect=(cell,target)=>{place(cell);assert.equal(get('wMenu'),0);seq('A','A');for(let i=0;i<target;i++)press('down');press('A');run(20)};
 const option=i=>{for(let j=0;j<i;j++)press('down');press('A');run(20)};
 // Cancel each distinct reachable puzzle at least once with real A/B
 // inputs, then reopen the same target and complete the original route.
 const testedCancels=new Set();
 const cancelChoice=(id)=>({2:3,3:1,5:1,7:1,8:2,9:2,13:1,14:1,15:1,16:1,17:1,18:1,19:1})[id];
 const cancelIfFirst=()=>{
  const id=get('wPuzzleMenuId');
  if(testedCancels.has(id))return;
  const cancel=cancelChoice(id);
  assert.notEqual(cancel,undefined,'reachable puzzle has an explicit do-nothing option');
  const snapshot=()=>[get('wPuzzleBits'),get('wPuzzleBits',1),get('wPuzzleBits',2),
    get('wPuzzleId'),get('wPuzzleStep'),get('wMechanisms'),get('wInventory'),get('wSupplies')];
  const before=snapshot(), menu=get('wMenu'), target=get('wPuzzleTarget'), tool=get('wPuzzleTool');
  option(cancel);
  assert.notEqual(get('wMenu'),menu,'cancel returns to targets');
  assert.equal(get('wCursor'),target);
  assert.equal(get('wUseTool'),tool,'selected tool is restored after cancellation');
  assert.deepEqual(snapshot(),before,'cancel preserves progress and inventory');
  press('A');run(20);
  if(id===2){assert.equal(get('wMenu'),0);press('A');run(20);}
  assert.equal(get('wMenu'),menu,'same action can be tried again');
  assert.equal(get('wPuzzleMenuId'),id);
  testedCancels.add(id);
 };
 const puzzle=(c,t,...options)=>options.forEach((i,j)=>{
  if(c===5&&t===0){
   // Inspecting the exposed box must first show a non-selectable
   // description and preserve the sequence progress, then open the
   // four-way menu using either ordinary message-advance button.
   const before=[get('wPuzzleBits'),get('wPuzzleStep')];
   lorePanel(c,t,'KeyBoxKnobs',true);
   assert.equal(get('wMenu'),0,'key box first displays the explanation');
   assert.equal(get('wRoomSubject'),1,'key box image remains visible');
   assert.equal(get('wActionNoise'),0);
   assert.deepEqual([get('wPuzzleBits'),get('wPuzzleStep')],before);
   press(j%2?'B':'A');run(20);
   assert.equal(get('wPuzzleMenuId'),2);
   assert.notEqual(get('wMenu'),0,'acknowledgment opens knob choices');
   assert.equal(get('wCursor'),0);
   assert.equal(get('wActionNoise'),0);
   assert.deepEqual([get('wPuzzleBits'),get('wPuzzleStep')],before);
  }else inspect(c,t);
  cancelIfFirst();option(i);
 });
 const use=(cell,tool,target,beforeConfirm=()=>{})=>{place(cell);assert.equal(get('wMenu'),0);seq('A','down','A');const list=Array.from({length:get('wToolCount')},(_,i)=>get('wToolList',i)); const index=list.indexOf(tool);assert.notEqual(index,-1,'missing tool '+tool+' '+list);for(let i=0;i<index;i++)press('down');press('A');for(let i=0;i<target;i++)press('down');beforeConfirm();press('A');run(20)};
 const held=i=>(get('wExchangeHeld',i>>3)>>(i&7))&1;
 const done=i=>(get('wExchangeDone',i>>3)>>(i&7))&1;
 const trade=(i,c)=>{
  const guestSlot=i===3?1:0; // room 1 now has a closet before the guest
  assert.equal(held(i),1);inspect(c,guestSlot);assertPanel('ExchangeAsk'+i);
  use(c,11+i,2);assert.equal(held(i),1,'wrong target preserves amenity');
  use(c,11+i,guestSlot);assert.equal(held(i),0);assert.equal(done(i),1);
  assertPanel('ExchangeThanks'+i);
  inspect(c,guestSlot);assertPanel('ExchangeDone'+i);
 };
 const verifyClosets=process.argv.includes('--closets');
 const assertPanel=(name,cursor=null)=>{
  const read=a=>emu._emulator_read_mem(e,a);
  for(let guard=0;read(0xff44)<148||read(0xff44)>151;guard++){
   assert.ok(guard<310,'LCD reaches mid-VBlank');
   emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256);
  }
  const map=(read(0xff40)&8)?0x9c00:0x9800;
  const actual=Buffer.from(Array.from({length:200},(_,i)=>read(map+(8+Math.floor(i/20))*32+i%20)));
  const expect=decoder.panel(name);if(get('wPopupFlag'))for(let n=0;n<expect.length;n++)if(expect[n]<10)expect[n]+=get('wPopupOutside');
  if(cursor!==null){
   const n=(2+cursor*2)*20+1;
   assert.notEqual(actual[n],expect[n],'selection marker is visible');
   actual[n]=expect[n];
  }
  assert.deepEqual(actual,expect,name+' displayed after the actual action');
 };
 const lorePanel=(global,target,name,includeOptional=false)=>{
  if(verifyClosets&&!includeOptional)return;
  const inventory=get('wInventory'),returned=get('wReturned'),exchange=get('wExchangeDone');
  inspect(localId(global),target);assertPanel(name);
  assert.deepEqual([get('wInventory'),get('wReturned'),get('wExchangeDone')],[inventory,returned,exchange],'lore is informational only');
 };
 for(const [target,name] of [[1,'Screen'],[2,'Cup'],[3,'Scroll']])lorePanel(80,target,name);
 lorePanel(81,1,'Desk');lorePanel(81,3,'HubCloset');
 // Walk to every newly added room through the hub's actual corridors.
 // Their ordinary furniture is informational only; no unlocks or pickups.
 if(!verifyClosets){
  for(const room of [354,355,356,357,358,359,360,361,362,363]){
   const notes={354:'HubHeartClue',355:'HubSightClue',356:'HubPatrolClue',357:'HubMapTimeClue',358:'HubCreakClue',360:'HubDiaryClue',362:'HubEscapeClue'};
   lorePanel(room,0,notes[room]||([359,361].includes(room)?'Shelf':'Desk'));
   assert.equal(get('wGhostCount'),0);
   assert.equal(get('wMapRegion'),0);
  }
 }


 // Compare the actual displayed, front-facing door panel for every
 // keyed refuge. The corridor background may differ, but the central
 // panel and its keyhole must be identical to Guest Room 1.
 let referenceLockedPanel;
 const checkLockedDoorArt=(room,door,facing)=>{
  place(door);face(facing);
  const global=get('MapGlobalId',door*2)+(get('MapGlobalId',door*2+1)<<8);
  const expected=global*4+facing;
  for(let n=0;get('wViewActive')+(get('wViewActive',1)<<8)!==expected || get('wDirty') || get('wRuntimePending');n++){
   assert.ok(n<120,'locked door pose finishes rendering');run(1);
  }
  run(2);
  assert.equal(get('MapRoomDoorSound',room),4,'keyed room uses the locking slider');
  const ptr=emu._get_frame_buffer_ptr(e);
  const frame=Buffer.from(emu.HEAPU8.subarray(ptr,ptr+160*144*4));
  const panel=Buffer.concat(Array.from({length:24},(_,i)=>frame.subarray(((20+i)*160+56)*4,((20+i)*160+104)*4)));
  if(!referenceLockedPanel){
   assert.ok(new Set(panel).size>=3,'keyed panel is not blank');
   referenceLockedPanel=panel;
  }
  assert.deepEqual(panel,referenceLockedPanel,'all keyed door panels look alike in the ROM');
  if(process.env.CAPTURE_DIR){
   const id=get('MapGlobalId',room*2)+(get('MapGlobalId',room*2+1)<<8);
   fs.writeFileSync(path.join(process.env.CAPTURE_DIR,'locked-door-'+id+'.rgba'),frame);
  }
 };
 const checkLockedReturn=(door,ack)=>{
  assertPanel('RefugeLocked');
  assert.equal(get('wMenu'),0,'walking into a locked door displays a message');
  pressRaw('up');
  assert.equal(get('wLocation'),door,'direction does not dismiss the lock message');
  assertPanel('RefugeLocked');
  pressRaw(ack);
  assert.equal(get('wMenu'),0,'walking lock warning returns directly to passage');
  assert.equal(get('wHint')|get('wHint',1),0);
  assert.equal(get('wLocation'),door);
  assertPanel('Arrival'+(get('MapGlobalId',door*2)+(get('MapGlobalId',door*2+1)<<8)));
  // A -> examine -> target -> message -> original target list, not the
  // command menu. Check both confirmation buttons across the paired doors.
  seq('A','A');assertPanel('RefugeDoor',0);
  const examineMenu=get('wMenu');
  assert.ok(examineMenu>0);
  press('A');assertPanel('RefugeLocked');
  pressRaw(ack);
  assert.equal(get('wMenu'),examineMenu,'inspection returns to examine target list');
  assert.equal(get('wCursor'),0);
  assert.equal(get('wHint')|get('wHint',1),0);
  assertPanel('RefugeDoor',0);
  seq('B','B');assert.equal(get('wMenu'),0);
 };
 const checkRefuge=(i,global,source,sourceTarget,guest,gate,direction,required,closetTarget=0)=>{
  const cell=localId(global), mask=1<<i;
  const [exit,door]=neighbors(cell).entries().find(([,n])=>n!==255);
  const tryEnter=()=>{place(door);advance(exit^2);};
  checkLockedDoorArt(cell,door,exit^2);
  tryEnter();
  assert.equal(get('wLocation'),door,'locked optional room blocks entry');
  assert.equal(get('wClosetOpened')&mask,0);
  checkLockedReturn(door,'A');
  const other=localId([131,218,283,313][i]), secondMask=mask<<4;
  const [otherExit,otherDoor]=neighbors(other).entries().find(([,n])=>n!==255);
  const trySecond=()=>{place(otherDoor);advance(otherExit^2)};
  checkLockedDoorArt(other,otherDoor,otherExit^2);
  trySecond();
  assert.equal(get('wLocation'),otherDoor,'the second refuge also requires the key');
  assert.equal(get('wClosetOpened')&secondMask,0);
  checkLockedReturn(otherDoor,'B');
  if(!verifyClosets)return;
  inspect(localId(source),sourceTarget);
  assertPanel('ExchangeFound'+i);
  if(i===1){use(8,12,0);assert.equal(held(1),1,'soap cannot be used as a filter');}
  trade(i,localId(guest));
  assert.equal(get('wClosetKeys')&mask,mask,'exchange gives the refuge key');
  assert.equal(get('wExchangeRewards'),0,'exchange grants no essential key');
  assert.equal(get('wSupplies')&9,0,'exchange grants no filter cloth or storehouse key');
  returnHub(localId(318+i),0,required);inspect(80,0);option(0);
  retry();enter(i+1,gate,direction,required);
  assert.equal(get('wClosetKeys')&mask,mask,'unspent key survives retry');
  tryEnter();assert.equal(get('wLocation'),door,'key is not applied automatically');
  pressRaw('B');assert.equal(get('wMenu'),0);
  use(door,17+i,0,()=>{
   const read=a=>emu._emulator_read_mem(e,a);
   for(let guard=0;read(0xff44)<148||read(0xff44)>151;guard++){
    assert.ok(guard<310,'LCD reaches mid-VBlank');
    emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256);
   }
   const map=(read(0xff40)&8)?0x9c00:0x9800;
   // The unlock message starts with the same three characters (へやの).
   const expected=decoder.panel('RefugeOpened').subarray(2*20+1,2*20+4);
   const actual=map+10*32+2;
   for(let c=0;c<3;c++)assert.equal(read(actual+c),expected[c],
                                  'door target keeps its full label after the cursor');
  });assert.equal(get('wLocation'),door,'unlocking does not teleport');
  tryEnter();assert.equal(get('wLocation'),cell,'applying the key opens the room');
  assert.equal(get('wClosetKeys')&mask,mask,'one key opens both rooms');assert.equal(get('wClosetOpened')&mask,mask);
  inspect(cell,closetTarget);assert.equal(get('wState'),3,'refuge closet works');press('A');run(20);
  trySecond();
  assert.equal(get('wLocation'),otherDoor,'first door does not automatically open the second');
  pressRaw('A');assert.equal(get('wMenu'),0);
  use(otherDoor,17+i,0);trySecond();
  assert.equal(get('wLocation'),other);
  assert.equal(get('wClosetOpened')&secondMask,secondMask);
  assert.equal(get('wClosetKeys')&mask,0,'the key is cleared only after both uses');
  inspect(other,0);assert.equal(get('wState'),3,'second closet works');press('A');run(20);
  returnHub(localId(318+i),0,required);inspect(80,0);option(0);
  retry();enter(i+1,gate,direction,required);
  assert.equal(get('wClosetOpened')&(mask|secondMask),mask|secondMask,'both unlocked rooms survive retry');
  assert.equal(done(i),1,'trade survives retry');
  inspect(localId(source),sourceTarget);assert.equal(held(i),0,'gift cannot be collected again');
  tryEnter();assert.equal(get('wLocation'),cell,'unlocked room remains accessible');
 };
 enter(1,82,0,0);
 lorePanel(133,1,'LoreRelics');lorePanel(159,1,'LoreInn');lorePanel(156,1,'AnnexGuestTalk1');lorePanel(156,2,'LoreOldHint1');
 lorePanel(161,2,'LoreMeal');
 lorePanel(18,1,'KnobClue');lorePanel(5,2,'Desk');lorePanel(4,2,'GuestLaundry');
 lorePanel(161,3,'LoreMatchRelic');
 place(localId(129)); // room 13 must be accessible without the reward
 checkRefuge(0,162,127,1,126,82,0,0);
 if(verifyClosets){
  lorePanel(162,1,'LockedGuestScroll',true);
  lorePanel(162,2,'LockedGuestDesk',true);
  lorePanel(162,3,'LockedGuestCup',true);
 }
 inspect(3,3);
 use(1,15,1);inspect(1,1);assert.equal(get('wSupplies')&4,4,'the unlocked drawer gives the tag directly');
 // Inspect the key box before inserting the tag, as a new player would.
 place(5);
 for(let d=0;d<4;d++){
  face(d);lorePanel(5,0,'SocketDescription',true);
  const read=a=>emu._emulator_read_mem(e,a);
  const map=(read(0xff40)&8)?0x9c00:0x9800;
  const rows=[[0x10,0x30,0x10,0x10,0x10,0x10,0x38,0],
              [0x38,0x40,0x40,0x78,0x44,0x44,0x38,0]];
  for(const [i,shape] of rows.entries()){
   const tile=read(map+16*32+2+i);
   assert.ok(tile<128,'hint digit uses a subject-private tile');
   assert.deepEqual(Array.from({length:16},(_,j)=>read(((read(0xff40)&16)?0x8000:0x9000)+tile*16+j)),
                    shape.flatMap(b=>[b,b]),'hint displays the actual digit in all room directions');
  }
 }
 use(5,9,0);puzzle(5,0,0,2,1);inspect(5,0);
 const coveredMenu=()=>{
  seq('A','A');
  assert.equal(get('wCursor'),0);
  seq('up');assert.equal(get('wCursor'),2,'the hidden box is not in the inspect list');
  seq('B','down','A','A'); // key is first available item in this route
  // Verify the actual tool target list too, regardless of selected tool.
  assert.equal(get('wCursor'),0);
  seq('up');assert.equal(get('wCursor'),2,'the hidden box is not a tool target');
  seq('B','B','B');
 };
 place(4);coveredMenu();
 puzzle(4,0,0);
 assert.equal(get('wPuzzleBits',2)&6,2,'one push reaches the intermediate position');
 place(localId(153));place(4);
 assert.equal(get('wPuzzleBits',2)&6,2,'stepping out does not reset the shelf');
 coveredMenu();puzzle(4,0,0);assert.equal(get('wPuzzleBits',2)&6,6);
 inspect(4,3);
 assert.equal(get('wRoomSubject'),4,'locked inspection shows the wooden box');
 use(4,4,3);
 assert.equal(get('wRoomSubject'),4,'unlocking shows the wooden box');
 assert.equal(get('wInventory'),0,'key unlocks without picking up the matches');
 inspect(4,3);
 assert.equal(get('wInventory'),1);
 assert.equal(get('wRoomSubject'),5,'pickup shows the separate matchbox');
 inspect(4,3);
 assert.equal(get('wRoomSubject'),4,'the emptied box still uses the wooden box art');

 returnHub(localId(318),0,1);place(85);advance(3);run(20);assert.equal(get('wMapRegion'),0);enter(2,84,1,1);
 lorePanel(6,0,'ReadKitchen');lorePanel(20,1,'GuestStaff');lorePanel(188,2,'LoreNewGhosts');lorePanel(186,1,'AnnexGuestTalk3');lorePanel(186,2,'LoreOldHint3');lorePanel(222,2,'LoreBath');lorePanel(222,3,'LoreOilRelic');
 // Storage 5 no longer offers hiding; all four actual targets work.
 assert.equal(get('MapClosetFacing',localId(217)),255);
 for(const [target,artifact] of ['Scroll','Shelf','Tray','Lamp'].entries())
  lorePanel(217,target,artifact,true);
 // Storage 1 is the relocated unlocked refuge. Its first action hides.
 assert.notEqual(get('MapClosetFacing',localId(223)),255);
 assert.equal(get('MapClosetFacing',localId(223)),get('MapRoomExits',localId(223)));
 inspect(localId(223),0);assert.equal(get('wState'),3,'relocated storage 1 closet works');
 press('A');run(20);
 checkRefuge(1,189,10,3,216,84,1,1);
 // The new essential cupboard key must be found in a fifth room.
 inspect(9,0);assertPanel('BottleCabinetLocked');
 assert.equal(get('wBottle'),0);assert.equal(get('wPuzzleBits',2)&8,0);
 inspect(localId(187),2);assertPanel('BottleCabinetKeyFound');
 assert.equal(get('wExchangeRewards')&4,4);
 if(verifyClosets){
  returnHub(localId(319),0,1);inspect(80,0);option(0);
  retry();enter(2,84,1,1);
  assert.equal(get('wExchangeRewards')&4,4,'diary preserves the new key before use');
 }
 use(9,23,1);assert.equal(get('wExchangeRewards')&4,4,'wrong target preserves key');
 use(9,23,0);assertPanel('ExchangeUnlocked2');
 assert.equal(get('wExchangeRewards')&4,0);assert.equal(get('wExchangeUnlocked')&4,4);
 puzzle(9,0,0);inspect(9,0);use(10,5,2);cancelIfFirst();option(0);inspect(7,3);
 use(localId(216),7,0);assert.equal(get('wSupplies')&1,1,'guest does not take the essential towel');
 // Oil storage has one vessel, followed by ordinary furnishings.
 place(8);seq('A','A');run(24);assertPanel('Inspect8',0);
 press('down');press('A');run(24);assertPanel('Shelf');
 puzzle(8,0,0);use(8,7,0);puzzle(8,0,0);use(8,5,0);assert.equal(get('wInventory'),3);

 returnHub(localId(319),0,3);enter(3,85,3,3);
 lorePanel(11,0,'ReadOld');lorePanel(23,1,'GuestOld');lorePanel(279,2,'LorePurification');lorePanel(251,2,'LoreBody');lorePanel(246,1,'AnnexGuestTalk6');lorePanel(246,2,'LoreOldHint6');lorePanel(276,2,'LoreSleep');lorePanel(276,3,'LoreLanternRelic');lorePanel(276,0,'AnnexGuestTalk7');lorePanel(16,1,'WickClue');
 checkRefuge(2,249,251,3,282,85,3,3);
 inspect(24,1);use(13,8,0);cancelIfFirst();option(0);
 assert.equal(get('wMechanisms')&64,64,'counterweight holds the cabinet partly open');
 place(localId(24));place(13);
 puzzle(13,0,0);inspect(13,0);
 // A desk alone cannot produce a wick; fetch the uncut wick in room 17.
 inspect(14,1);assertPanel('NeedRawWick');assert.equal(get('wMechanisms')&0x84,0);
 inspect(localId(16),3);assertPanel('WickFound');assert.equal(get('wMechanisms')&0x84,0x80);
 if(verifyClosets){
  returnHub(localId(320),0,3);inspect(80,0);option(0);
  retry();enter(3,85,3,3);
  assert.equal(get('wMechanisms')&0x84,0x80,'diary preserves the uncut wick');
 }
 use(14,6,1);assertPanel('WickReady');assert.equal(get('wMechanisms')&0x84,4);
 // Only visible furnishings are selectable before unlocking; the
 // single lantern is revealed after using the store key.
 place(15);seq('A','A');run(24);assertPanel('LanternCabinetClosed',0);
 press('down');run(20);assertPanel('LanternCabinetClosed',1);
 press('down');run(20);assertPanel('LanternCabinetClosed',2);
 press('down');run(20);assert.equal(get('wCursor'),0,'only three choices before unlocking');
 press('A');run(24);assertPanel('CabinetLocked');
 assert.equal(get('wRoomSubject'),1,'locked cupboard is the displayed object');
 assert.equal(get('wBolt'),0,'inspection alone does not unlock it');
 use(15,10,0,()=>assertPanel('LanternCabinetClosed',0));
 assert.equal(get('wBolt'),1);assertPanel('CabinetOpened');
 assert.equal(get('wRoomSubject'),1,'using the store key shows the cupboard');
 seq('A','A');run(24);assertPanel('Inspect15',0);
 press('down');press('down');press('down');run(24);
 assertPanel('Inspect15',3);
 press('B');press('B');
 inspect(15,2);assertPanel('Scroll');
 inspect(15,0);assertPanel('CabinetAlreadyOpen');
 puzzle(15,3,0);assert.equal(get('wRoomSubject'),4,'the one lantern is drawn');
 use(15,6,3);assert.equal(get('wInventory'),7);

 returnHub(localId(320),0,7);enter(4,86,2,7);
 lorePanel(312,0,'AnnexGuestTalk10');lorePanel(312,2,'LoreOldHint10');lorePanel(316,2,'LoreFarewell');lorePanel(316,3,'LoreRelicsReason');
 // The moved guest room keeps its identity, while the required shutter
 // key follows the entire prep room to the old guest-room position.
 const xy=c=>{const pos=romOffset('DemoGlobalXY')+c*2;return [rom[pos]-1,rom[pos+1]-1]};
 assert.deepEqual(xy(101),[35,9]);assert.deepEqual(xy(312),[35,1]);
 assert.equal(get('MapClosetFacing',localId(312)),255);
 assert.equal(get('MapClosetFacing',localId(316)),255);
 inspect(localId(310),0);assert.equal(get('wState'),3,'guest room 1 now provides cover');
 press('A');run(20);assert.equal(get('wState'),0);
 checkRefuge(3,315,311,1,310,86,2,7);
 inspect(101,2);use(99,16,0);puzzle(99,0,0);
 inspect(97,2);assertPanel('NeedBellPrep');
 inspect(localId(317),1);assertPanel('NeedFinalPuzzles');
 assert.equal(get('wMechanisms')&8,0,'altar cannot be activated before the bell');
 puzzle(100,0,0);puzzle(97,2,1,0);
 place(localId(101));place(97);
 assert.equal(get('wPuzzleStep'),2,'stepping out between bell strikes keeps progress');
 puzzle(97,2,1);assert.equal(get('wMechanisms')&8,0,'bells alone do not open the rite chamber');
 const rite=localId(98),[riteExit,riteDoor]=neighbors(rite).entries().find(([,n])=>n!==255);
 place(riteDoor);advance(riteExit^2);assert.equal(get('wLocation'),riteDoor);
 assertPanel('NeedFinalPrep');pressRaw('B');assert.equal(get('wMenu'),0);
 inspect(localId(317),1);assertPanel('FinalReady');
 assert.equal(get('wMechanisms')&8,8);
 for(let i=0;i<4;i++)assert.equal(done(i),verifyClosets?1:0);
 use(98,3,0);use(98,2,0);use(98,1,0);assert.equal(get('wState'),6);
 // Real match use starts a modal ending in native ROM rather than the
 // old single mountain caption. Each new page waits for its view swap.
 const endingBase=rom.readUInt16LE(romOffset('DemoGlobalCellCount'))*4+1;
 const endingViews=Array.from({length:10},(_,i)=>rom.readUInt16LE(romOffset('EndingViews')+i*2));
 assert.deepEqual(endingViews.slice(0,4),[endingBase,endingBase+1,endingBase+2,endingBase+1]);
 assert.ok(endingViews[4]>endingBase+3,'physician has a separate view');
 assert.equal(new Set(endingViews.slice(4,7)).size,1);
 assert.equal(endingViews[7],endingBase+1,'doctor leaves the hospital room');
 assert.equal(endingViews[8],endingViews[9],'close-up stays on the final screen');
 assert.notEqual(endingViews[8],endingViews[4]);
 assert.notEqual(endingViews[8],endingViews[7]);
 const illustrationPixels=[];
 const settledEnding=(page,name)=>{
  for(let n=0;get('wDirty')||get('wDrawRow')!==18;n++){
   assert.ok(n<120,'ending screen completes');run(1);
  }
  assert.equal(get('wState'),6);
  assert.equal(get('wIntroPage'),page);
  assert.equal(get('wViewActive')+(get('wViewActive',1)<<8),endingViews[page]);
  assert.equal(get('wPopupFlag'),0,'ending is a full-screen illustration');
  assert.equal(get('wMenu'),0);
  assertPanel(name);
  // After the LCD has scanned the committed view, check the actual
  // picture as well as its index. No compass or stamina overlay leaks
  // into the blackout; the hospital has real tonal detail.
  run(2);
  assert.deepEqual([get('wHubWanted'),get('wHubNative')],page?[3,3]:[0,0],
    'ending BGM starts with the hospital scene and continues across all later pages');
  const ptr=emu._get_frame_buffer_ptr(e);
  const pixels=Buffer.from(emu.HEAPU8.subarray(ptr,ptr+160*144*4));
  const shades=new Set();
  for(let i=0;i<160*64*4;i+=4)shades.add(pixels.readUInt32LE(i));
  if(page===0)assert.equal(shades.size,1,'blackout is an uninterrupted solid field');
  else assert.ok(shades.size>=3,'hospital photograph is visible');
  illustrationPixels[page]=pixels.subarray(0,160*64*4);
  if(process.env.CAPTURE_DIR)
   fs.writeFileSync(path.join(process.env.CAPTURE_DIR,'ending-'+page+'.rgba'),pixels);
 };
 settledEnding(0,'EndingDark');
 for(const key of ['up','down','left','right','start','select'])pressRaw(key);
 assert.equal(get('wLocation'),localId(98),'non-dialogue input cannot leave the ending');
 assert.equal(get('wFloorOpen')|get('wPaused'),0);
 settledEnding(0,'EndingDark');
 pressRaw('B');settledEnding(1,'EndingWake');
 emu._set_joyp_A(e,1);run(70);emu._set_joyp_A(e,0);run(2);
 settledEnding(2,'EndingNurse'); // held A cannot skip the nurse's line
 pressRaw('B');settledEnding(3,'EndingWait');
 assert.deepEqual(illustrationPixels[1],illustrationPixels[3],'same empty room after nurse leaves');
 assert.notDeepEqual(illustrationPixels[1],illustrationPixels[2],'nurse arrives in the room');
 pressRaw('A');settledEnding(4,'EndingDoctor');
 assert.notDeepEqual(illustrationPixels[2],illustrationPixels[4],'doctor replaces nurse');
 pressRaw('B');settledEnding(5,'EndingArrest');
 pressRaw('A');settledEnding(6,'EndingObserve');
 pressRaw('B');settledEnding(7,'EndingNotice');
 assert.deepEqual(illustrationPixels[1],illustrationPixels[7],'doctor has left');
 pressRaw('A');settledEnding(8,'EndingLantern');
 assert.notDeepEqual(illustrationPixels[7],illustrationPixels[8],'lantern close-up is a new illustration');
 pressRaw('B');settledEnding(9,'Clear');
 assert.deepEqual(illustrationPixels[8],illustrationPixels[9],'ending holds the lantern image');
 pressRaw('A');pressRaw('B');pressRaw('start');settledEnding(9,'Clear');
 assert.equal(get('wClosetOpened'),verifyClosets?255:0,'all optional, not required for ending');
 assert.equal(get('wClosetKeys'),0);
 assert.deepEqual([...testedCancels].sort((a,b)=>a-b),[2,3,5,7,8,9,13,14,15,16,17,18,19],'all reachable puzzle menus cancel safely');
 if(verifyClosets)console.log('8 optional closets tested: two doors per trade, unlocked and preserved after retry');
 console.log('Verified complete ritual using game input with '+(verifyClosets?'all':'no')+' trades');
})().catch(e=>{console.error(e);process.exitCode=1});
