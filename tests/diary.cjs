const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sym=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const addr=name=>parseInt(sym.match(new RegExp('^[0-9a-f]+:([0-9a-f]+) '+name+'$','m'))[1],16);
(async()=>{
 const vendor=path.join(root,'web/vendor');
 const emu=await require(path.join(vendor,'binjgb.js'))({locateFile:()=> 'data:application/wasm;base64,'+fs.readFileSync(path.join(vendor,'binjgb.wasm')).toString('base64')});
 let e,pad;
 const withSram=(fn)=>{
  const f=emu._ext_ram_file_data_new(e);
  try{return fn(f,emu.HEAPU8.subarray(emu._get_file_data_ptr(f),emu._get_file_data_ptr(f)+8192));}
  finally{emu._file_data_delete(f);emu._free(f)}
 };
 const readSram=()=>withSram((f,bytes)=>{emu._emulator_write_ext_ram(e,f);return Buffer.from(bytes)});
 const run=n=>{const end=emu._emulator_get_ticks_f64(e)+n*70224;for(let i=0;emu._emulator_get_ticks_f64(e)<end;i++){assert.ok(i<n*5+30);emu._emulator_run_until_f64(e,end)}};
 const boot=(saved)=>{
  if(e){emu._emulator_delete(e);emu._joypad_delete(pad)}
  const p=emu._malloc(rom.length);emu.HEAPU8.set(rom,p);
  e=emu._emulator_new_simple(p,rom.length,48000,4096,2);
  assert.ok(e);pad=emu._joypad_new();emu._emulator_set_default_joypad_callback(e,pad);
  if(saved)withSram((f,bytes)=>{bytes.set(saved);emu._emulator_read_ext_ram(e,f)});
  run(30);
 };
 const read=a=>emu._emulator_read_mem(e,a);
 const get=(name)=>read(addr(name));
 const set=(name,value)=>emu._emulator_write_mem(e,addr(name),value);
 const press=k=>{for(let n=0;k==='A' && [0,2].includes(get('wState')) && !get('wMenu') && (get('wHint')||read(addr('wHint')+1)) && get('wHintWait') && !get('wFloorOpen') && !get('wPaused');n++){assert.ok(n<120,'inspection acknowledgment becomes available');run(1)}emu['_set_joyp_'+k](e,1);run(2);emu['_set_joyp_'+k](e,0);run(29)};
 const seq=(...s)=>s.forEach(press);
 const diary=()=>seq('A','A','A');
 const retryAfterDefeat=()=>{
  // Simulate the defeated state so this test concentrates on SRAM.
  // The real collision, capture audio and lockout are exercised in smoke.cjs.
  set('wState',5);set('wCaughtWait',90);set('wDirty',1);
  press('A');assert.equal(get('wState'),5,'early retry is ignored');
  for(let n=0; get('wCaughtWait')||get('wDrawRow')!==18||get('wDirty');n++){
   assert.ok(n<260,'capture prompt appears'); run(1);
  }
  press('A');
 };
 const payload=()=>Buffer.from(Array.from({length:addr('wProgressEnd')-addr('wPuzzleBits')},(_,i)=>read(addr('wPuzzleBits')+i)));
 boot();
 assert.equal(get('wState'),7);
 assert.equal(get('wHubNative'),2,'title music starts on boot');
 seq('down','A');
 assert.equal(get('wState'),7,'continue is unavailable without a diary record');
 assert.equal(get('wTitleMessage'),1);
 seq('up','A');assert.equal(get('wState'),4);
 for(let i=0;i<6;i++)press('A');
 assert.equal(get('wState'),0);assert.equal(get('wLocation'),80);
 // Without saving, a defeat restarts the prologue and clears progress.
 set('wInventory',1);retryAfterDefeat();
 assert.equal(get('wState'),4);assert.equal(get('wInventory'),0);
 for(let i=0;i<6;i++)press('A');
 diary();seq('down','A');
 assert.equal(get('wUseExistingSave'),0,'cancel does not write');
 // Capture the kind of permanent state mutated by trips to the wings.
 for(const [key,v] of Object.entries({wInventory:1,wReturned:1,wPuzzleBits:5,wClosetOpened:1,wClosetKeys:1,wSupplies:2,wExchangeDone:1,wFacing:3}))set(key,v);
 const first=payload();
 diary();press('A');assert.equal(get('wUseExistingSave'),1);
 const save1=readSram();
 assert.equal(save1[0],0x59);
 for(const [key,v] of Object.entries({wInventory:7,wReturned:3,wPuzzleBits:99,wClosetOpened:0,wSupplies:4,wExchangeDone:2,wFacing:1}))set(key,v);
 retryAfterDefeat();assert.equal(get('wState'),0);assert.equal(get('wLocation'),80);
 assert.deepEqual(payload(),first,'capture rolls back every persisted progression byte');
 assert.equal(get('wFacing'),3,'capture restores the recorded facing');
 boot(save1);seq('down','A');
 assert.equal(get('wLocation'),80);assert.equal(get('wState'),0);
 assert.deepEqual(payload(),first,'Continue loads SRAM in a new emulator');
 assert.equal(get('wFacing'),3);
 // Earlier ROMs consumed the key upon unlocking only the first door.
 const legacyCloset=Buffer.from(save1);
 const keyOffset=7+addr('wClosetKeys')-addr('wPuzzleBits');
 const checksumOffset=7+addr('wProgressEnd')-addr('wPuzzleBits');
 legacyCloset[keyOffset]^=1;legacyCloset[checksumOffset]^=1;
 boot(legacyCloset);seq('down','A');
 assert.equal(get('wClosetKeys')&1,1,'legacy save gets the key for the remaining door');
 assert.equal(get('wClosetOpened')&0x11,1,'first door stays open, new one requires the key');
 set('wInventory',3);set('wReturned',3);set('wFacing',1);
 const second=payload();
 diary();press('A');
 const save2=readSram();
 assert.equal(save2[0x40],0x59,'second record uses the alternate SRAM slot');
 boot(save2);seq('down','A');assert.deepEqual(payload(),second,'latest save wins');
 save2[0x44]^=0xff;
 boot(save2);seq('down','A');assert.deepEqual(payload(),first,'damaged latest save falls back to the other slot');
 boot(save1);press('A');for(let i=0;i<6;i++)press('A');
 retryAfterDefeat();assert.equal(get('wState'),4,'new game does not restore an older playthrough on defeat');
 boot(readSram());seq('down','A');assert.deepEqual(payload(),first,'starting again does not erase previous data before recording');
 // Real SRAM passes through the same storage adapter the Web page uses.
 const diaryStorage=require(path.join(root,'build/web/diary-storage.js'));
 const legacy='yomotsu-yadori:extram', key='yomotsu-yadori:diary';
 const version=diaryStorage.romVersion(rom);
 assert.equal(version,save1[2],'ROM metadata and actual diary bytes agree');
 const map=new Map([[legacy,JSON.stringify([...save1])],['other-game','keep']]);
 const browser={
  getItem:k=>map.get(k)??null, setItem:(k,v)=>map.set(k,v), removeItem:k=>map.delete(k)
 };
 const legacyBrowser={...browser,setItem(){throw new Error('quota')}};
 if (version===1) {
  assert.equal(diaryStorage.load(legacyBrowser,version).status,'migration-pending');
  assert.ok(map.has(legacy),'a failed migration does not erase the old record');
  const compatible=diaryStorage.load(browser,version);
  assert.equal(compatible.status,'loaded');
  assert.equal(map.has(legacy),false,'legacy copy is removed after successful migration');
  assert.deepEqual(Buffer.from(compatible.ram),save1);
 }
 assert.equal(diaryStorage.save(browser,version,save1),true);
 const stored=JSON.parse(map.get(key));
 assert.equal(stored.version,version);
 const same=diaryStorage.load(browser,version);
 boot(same.ram);seq('down','A');assert.deepEqual(payload(),first,'versioned Web save survives cold Continue');
 assert.equal(get('wHubNative'),1,'continue switches from title to hub BGM');
 const bumped=Buffer.from(rom);
 bumped[0x6c]=version+1;
 const next=diaryStorage.romVersion(bumped);
 assert.equal(diaryStorage.load(browser,next).status,'discarded');
 assert.deepEqual(JSON.parse(map.get(key)),{version:next,data:null},'new format retains no old save bytes');
 assert.equal(diaryStorage.load(browser,next).status,'none','only the first visit performs the reset');
 assert.equal(diaryStorage.load(browser,version).status,'newer');
 assert.equal(diaryStorage.save(browser,version,save1),false,'an old tab cannot overwrite the new marker');
 assert.equal(diaryStorage.save(browser,next,save1),true);
 assert.equal(diaryStorage.load(browser,version).status,'newer');
 assert.equal(diaryStorage.save(browser,version,save1),false,'an old tab cannot overwrite a newer record');
 assert.equal(map.get('other-game'),'keep','unrelated storage is untouched');
 assert.throws(()=>diaryStorage.romVersion(new Uint8Array(0)));
 map.delete(key);map.set(legacy,JSON.stringify([...save1]));
 assert.equal(diaryStorage.load(browser,next).status,'discarded');
 assert.equal(map.has(legacy),false,'an incompatible legacy record is erased even if never migrated');
 console.log('Title, diary, capture rollback, cold Continue, latest save, corrupted-slot fallback, and Web compatibility passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
