const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const addr=name=>parseInt(sym.match(new RegExp('^[0-9a-f]+:([0-9a-f]+) '+name+'$','m'))[1],16);
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 const p=emu._malloc(rom.length);emu.HEAPU8.set(rom,p);
 const e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
 const pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
 const run=n=>{const end=emu._emulator_get_ticks_f64(e)+n*70224;for(let i=0;emu._emulator_get_ticks_f64(e)<end;i++){assert.ok(i<n*5+30);emu._emulator_run_until_f64(e,end)}};
 const get=(name,o=0)=>emu._emulator_read_mem(e,addr(name)+o);
 const ra=a=>emu._emulator_read_mem(e,a);
 const set=(name,v)=>emu._emulator_write_mem(e,addr(name),v);
 const press=k=>{emu['_set_joyp_'+k](e,1);run(2);emu['_set_joyp_'+k](e,0);run(14);if(get('wMoveQueued')){for(let n=0;get('wMoveQueued');n++){assert.ok(n<120,'queued movement is accepted');run(1)}for(let n=0;get('wLoopPhase')!==0;n++){assert.ok(n<1000);emu._emulator_run_until_f64(e,emu._emulator_get_ticks_f64(e)+256)}}};
 const seq=(...keys)=>keys.forEach(press);
 const active=(want,native)=>assert.deepEqual([get('wHubWanted'),get('wHubNative')],[want,native]);

 const checkTitleCredit=()=>{
  const ptr=emu._get_frame_buffer_ptr(e);
  const rgba=emu.HEAPU8.subarray(ptr,ptr+160*144*4);
  const ink=Buffer.from(Array.from({length:160*8},(_,i)=>{
   const p=(136*160+i)*4;
   return +(rgba[p]+rgba[p+1]+rgba[p+2]>3*127);
  }));
  assert.equal(crypto.createHash('sha256').update(ink).digest('hex'),
   '21c5d6799b58876aae427e34e1732f7eb5ab0275ed90d225d1ffca18a0b3568f',
   'Pocket Sweeper copyright text is on the last LCD row');
  const top=Buffer.from(Array.from({length:160*8},(_,i)=>{
   const p=(56*160+i)*4;
   return +(rgba[p]+rgba[p+1]+rgba[p+2]>3*127);
  }));
  assert.notDeepEqual(top,ink,'credit is not duplicated above the menu');
  if(process.env.CAPTURE_DIR&&!get('wTitleMessage'))
   fs.writeFileSync(path.join(process.env.CAPTURE_DIR,'title.rgba'),rgba);
 };
 run(30);assert.equal(get('wState'),7);active(2,2);checkTitleCredit();
 const at=(name)=>get(name,1)+(get(name,2)<<8);
 const titlePose=()=>[get('wHubLead'),at('wHubLead'),get('wHubBass'),at('wHubBass')];
 const initial=titlePose();
 assert.ok(at('wHubLead')>addr('TitleLeadScore')&&at('wHubLead')<addr('TitleBassScore'));
 assert.ok(at('wHubBass')>addr('TitleBassScore'));
 assert.equal(ra(0xff12),0x77,'title lead has its own envelope');
 // One complete 8-bar, 896-frame loop must return to the identical
 // playback phase, with real CH1 and CH2 activity along the way.
 let leadAudible=0,bassAudible=0;
 for(let n=0;n<896;n++){
   run(1);active(2,2);
   leadAudible+=!!(ra(0xff26)&1);bassAudible+=!!(ra(0xff26)&2);
 }
 assert.deepEqual(titlePose(),initial,'title voices loop in sync');
 assert.ok(leadAudible>300&&bassAudible>300,'both title APU voices sound');
 // Continue without SRAM remains on the title and does not restart it.
 seq('down','A');
 assert.equal(get('wState'),7);assert.equal(get('wTitleMessage'),1);active(2,2);checkTitleCredit();
 assert.notDeepEqual(titlePose(),initial,'title input leaves playback advancing');
 press('up');
 press('A');assert.equal(get('wState'),4);assert.equal(get('wIntroPage'),0);active(1,1);
 assert.equal(ra(0xff12),0x65,'lead has a moderate envelope');
 assert.equal(ra(0xff17),0x54,'accompaniment remains audible');
 const firstNote=get('wHubLead',1)+(get('wHubLead',2)<<8);
 press('A');assert.equal(get('wState'),4);assert.equal(get('wIntroPage'),1);active(1,1);
 seq('A','A','A','A','A');assert.equal(get('wState'),0);active(1,1);
 assert.notEqual(get('wHubLead',1)+(get('wHubLead',2)<<8),firstNote,'intro-to-exploration transition does not restart the loop');
 press('start');active(0,0);
 press('start');active(1,1);
 // Both parts wrap to the first event and stay synchronized past one loop.
 assert.equal(at('wHubLead'),addr('HubLeadScore')+3);
 assert.equal(at('wHubBass'),addr('HubBassScore')+3);
 run(1274);
 assert.equal(at('wHubLead'),addr('HubLeadScore')+3);
 assert.equal(at('wHubBass'),addr('HubBassScore')+3);
 press('start');active(0,0);assert.equal(ra(0xff12),0);assert.equal(ra(0xff17),0);
 press('start');active(1,1);
 // Enter the tutorial guest room opposite the diary room using real input.
 seq('down','up','up');
 assert.equal(get('wLocation'),102);
 run(360); // start hiding well past the first note of the loop
 const beforeHide=at('wHubLead');
 assert.ok(beforeHide>addr('HubLeadScore')+3);
 seq('A','A','A');
 assert.equal(get('wState'),3,'inspect the closet to hide');
 active(1,1);
 assert.ok(at('wHubLead')>=beforeHide,'entering cover must not reset music');
 const hiddenLead=at('wHubLead');
 const hiddenBass=at('wHubBass');
 for(let i=0;i<180;i++){run(1);active(1,1);}
 assert.notEqual(at('wHubLead'),hiddenLead,'lead advances while hidden');
 assert.notEqual(at('wHubBass'),hiddenBass,'accompaniment advances while hidden');
 const beforeExit=at('wHubLead');
 press('A');assert.equal(get('wState'),0);
 active(1,1);
 assert.ok(at('wHubLead')>=beforeExit,'emerging must not restart music');
 // Leave the guest room, cross the central junction, then walk the
 // full north passage to the relocated guest-wing entrance.
 assert.equal(get('wHint')|get('wHint',1),0,'emerging requires no acknowledgment');
 assert.equal(get('wMenu'),0);
 seq('up','left','up','left','up','up','up','up');
 assert.equal(get('wLocation'),82,'north gate at the outer edge of the hub');
 press('up');
 assert.equal(get('wMapRegion'),1);active(0,0);
 assert.equal(ra(0xff12),0);assert.equal(ra(0xff17),0);
 seq('down','up');assert.equal(get('wMapRegion'),0);active(1,1);
 assert.equal(get('wHubHost'),0,'native music is never replaced by host audio');
 // Simulate arrival at the already tested epilogue, to measure a full
 // music loop without having to play all four wings in this timing test.
 set('wState',6);set('wIntroPage',0);set('wDirty',1);run(45);
 active(0,0);assert.equal(ra(0xff12),0);assert.equal(ra(0xff17),0);
 press('A');run(45);assert.equal(get('wIntroPage'),1);active(3,3);
 assert.ok(at('wHubLead')>addr('EndingLeadScore')&&at('wHubLead')<addr('EndingBassScore'));
 assert.ok(at('wHubBass')>addr('EndingBassScore'));
 const endingPhase=titlePose();
 const endingFrames=Math.round(48*60/72*4194304/70224);
 let endingLead=0,endingBass=0;
 for(let n=0;n<endingFrames;n++){
  run(1);active(3,3);
  endingLead+=!!(ra(0xff26)&1);endingBass+=!!(ra(0xff26)&2);
 }
 assert.deepEqual(titlePose(),endingPhase,'all 16 bars loop in sync');
 assert.ok(endingLead>900&&endingBass>650,'both ending pulse voices sound');
 const beforeNurse=at('wHubLead');
 press('B');run(15);assert.equal(get('wIntroPage'),2);active(3,3);
 assert.notEqual(at('wHubLead'),addr('EndingLeadScore')+3,'nurse page does not restart playback');
 assert.ok(at('wHubLead')>=beforeNurse || beforeNurse>addr('EndingBassScore')-12);
 for(let pg=3;pg<=9;pg++){
  press(pg%2?'A':'B');run(25);assert.equal(get('wIntroPage'),pg);active(3,3);
 }
 press('start');run(60);assert.equal(get('wIntroPage'),9);active(3,3);
 assert.equal(get('wHubHost'),0);
 console.log('Title, hub and ending BGM: native APU loops, title/introduction switching, pause/area/closet gating, silent blackout, continuous 16-bar ending verified');
})().catch(e=>{console.error(e);process.exitCode=1});
