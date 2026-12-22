// Validate every generated compact scene with an independent decoder.
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const root=path.join(__dirname,'..');
const rom=fs.readFileSync(path.join(root,'build/yomotsu-yadori.gb'));
const symbols=fs.readFileSync(path.join(root,'obj/yomotsu-yadori.sym'),'utf8');
const offsets=new Map([...symbols.matchAll(/^([0-9a-f]+):([0-9a-f]+) (\S+)$/gm)].map(m=>{const b=parseInt(m[1],16),a=parseInt(m[2],16);return [m[3],b?b*0x4000+a-0x4000:a]}));
const at=n=>{assert.ok(offsets.has(n),n);return offsets.get(n)};
const bankTable=at('DemoViewBanks'), addrTable=at('DemoViews'), countTable=at('DemoViewCounts');
const count=addrTable-bankTable, floorBase=rom.readUInt16LE(at('DemoFloorViewBases'));
let maps=0, art=0, refs=0;
function decode(start,limit,allowDictionary) {
 let p=start; const bytes=[];
 while (true) {
  assert.ok(p<limit,'unterminated stream');
  const code=rom[p++];
  if(code===0)break;
  if(code===127 && allowDictionary) {
   assert.ok(p+2<=limit);const ordinal=rom.readUInt16LE(p);p+=2;
   const label=at('DemoDictTile'+ordinal);
   assert.equal(label,3*0x4000+ordinal*16);
   for(let k=0;k<16;k++)bytes.push(rom[label+k]);
   refs++;
  } else if(code<127) {
   assert.ok(p+code<=limit);for(let k=0;k<code;k++)bytes.push(rom[p++]);
  } else {
   assert.ok(code>=128 && p<limit);
   const distance=rom[p++], length=(code&127)+3;
   assert.ok(distance>0 && distance<=bytes.length);
   for(let k=0;k<length;k++)bytes.push(bytes.at(-distance));
  }
  assert.ok(bytes.length<=2048);
 }
 return {bytes,end:p};
}
for(let i=0;i<count;i++) {
 const bank=rom[bankTable+i], address=rom.readUInt16LE(addrTable+i*2);
 const start=bank*0x4000+address-0x4000,limit=(bank+1)*0x4000;
 assert.ok(bank>0 && address>=0x4000 && address<0x8000);
 const map=decode(start,limit,false);
 assert.equal(map.bytes.length,i>=floorBase?320:160,'map length '+i);
 const slots=rom[countTable+i];
 assert.ok(slots<=128);
 for(const tile of map.bytes) assert.ok(tile>=128 || tile<slots,'tile index '+i);
 const pixels=decode(map.end,limit,true);
 assert.equal(pixels.bytes.length,slots*16,'art size '+i);
 maps+=map.end-start;art+=pixels.end-map.end;
}
console.log('Compact views:',count,'verified; map streams',maps,'bytes, tile streams',art,'bytes (includes aliases), dictionary references',refs);
