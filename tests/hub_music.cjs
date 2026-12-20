const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const sample=fs.readFileSync(path.join(root,'build/web/hub-bgm.wav'));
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
 const press=k=>{emu['_set_joyp_'+k](e,1);run(2);emu['_set_joyp_'+k](e,0);run(14)};
 const seq=(...keys)=>keys.forEach(press);
 const active=(want,native)=>assert.deepEqual([get('wHubWanted'),get('wHubNative')],[want,native]);

 run(30);assert.equal(get('wState'),7);active(0,0);
 press('A');assert.equal(get('wState'),4);assert.equal(get('wIntroPage'),0);active(1,1);
 assert.equal(ra(0xff12),0x32,'lead uses a lighter, quicker-decay envelope');
 assert.equal(ra(0xff17),0x75,'accompaniment envelope stays unchanged');
 const firstNote=get('wHubLead',1)+(get('wHubLead',2)<<8);
 press('A');assert.equal(get('wState'),4);assert.equal(get('wIntroPage'),1);active(1,1);
 seq('A','A','A','A');assert.equal(get('wState'),0);active(1,1);
 assert.notEqual(get('wHubLead',1)+(get('wHubLead',2)<<8),firstNote,'intro-to-exploration transition does not restart the loop');
 press('start');active(0,0);
 press('start');active(1,1);
 // Both parts wrap to the first event and stay synchronized past one loop.
 const at=(name)=>get(name,1)+(get(name,2)<<8);
 assert.equal(at('wHubLead'),addr('HubLeadScore')+3);
 assert.equal(at('wHubBass'),addr('HubBassScore')+3);
 run(1274);
 assert.equal(at('wHubLead'),addr('HubLeadScore')+3);
 assert.equal(at('wHubBass'),addr('HubBassScore')+3);
 press('start');active(0,0);assert.equal(ra(0xff12),0);assert.equal(ra(0xff17),0);
 press('start');active(1,1);
 seq('down','up','right','up','left','up','up');
 assert.equal(get('wMapRegion'),1);active(0,0);
 assert.equal(ra(0xff12),0);assert.equal(ra(0xff17),0);
 seq('down','up');assert.equal(get('wMapRegion'),0);active(1,1);
 set('wHubHost',1);run(3);active(1,0);
 set('wHubHost',0);run(3);active(1,1);

 assert.equal(sample.toString('ascii',0,4),'RIFF');
 assert.equal(sample.readUInt32LE(24),44100);
 assert.equal(sample.readUInt32LE(40)/2,940800);
 assert.equal(sample.readInt16LE(44),0);assert.equal(sample.readInt16LE(sample.length-2),0);
 let plays=0,stops=0;
 const context={
  state:'running',
  decodeAudioData:async bytes=>({length:bytes.byteLength}),
  createBufferSource:()=>({connect(){},disconnect(){},start(){assert.equal(this.loop,true);plays++},stop(){stops++}})
 };
 const box={window:{},fetch:async()=>({ok:true,arrayBuffer:async()=>sample})};
 vm.runInNewContext(fs.readFileSync(path.join(root,'web/heartbeat.js'),'utf8'),box);
 const renderer=new box.window.GameHeartbeat(emu,e);
 renderer.stepHub(context,null);
 await new Promise(r=>setImmediate(r));
 renderer.stepHub(context,null);assert.equal(plays,0,'Web waits for the fallback to stop');
 run(3);active(1,0);
 renderer.stepHub(context,null);renderer.stepHub(context,null);assert.equal(plays,1);
 seq('down','up');assert.equal(get('wMapRegion'),1);active(0,0);
 renderer.stepHub(context,null);assert.equal(stops,1,'BGM stops in the exploration wing');
 seq('down','up');assert.equal(get('wMapRegion'),0);active(1,0);
 renderer.stepHub(context,null);assert.equal(plays,2,'returning to the hub starts a fresh loop');
 renderer.stopAll();assert.equal(stops,2,'background and AudioContext shutdown stop the loop');
 renderer.stepHub(null,null);run(3);active(1,1);
 console.log('Hub BGM: title/pause/area gating, loop, native fallback and Web sample handoff verified');
})().catch(e=>{console.error(e);process.exitCode=1});
