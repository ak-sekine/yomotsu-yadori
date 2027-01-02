const assert=require('node:assert/strict');
// Independent bytecode reader for the emulator's expected tile-map output.
module.exports=function textDecoder(rom,offset){
 const [dakuten,handakuten,arrow,blank]=rom.subarray(offset('DemoTextCodeConstants'),offset('DemoTextCodeConstants')+4);
 const frame=rom.subarray(offset('DemoTextFrame'),offset('DemoTextFrame')+200);
 const readRow=(start,framed=true)=>{
  const row=framed?Buffer.from(frame.subarray(20,60)):Buffer.alloc(40,blank);
  let x=1,p=start;
  for(let guard=0;guard<=36;guard++){
   const b=rom[p++];
   if(b===127)return {row,next:p};
   assert.ok(x<=18,'text row fits');
   if(b===dakuten||b===handakuten){assert.equal(row[x],blank);row[x]=b}
   else{assert.ok(b<10||b>=128,'glyph code');row[20+x++]=b}
  }
  assert.fail('missing end of text row');
 };
 const panel=name=>{
  let p=offset('DemoText'+name),result=Buffer.from(frame);
  const flag=rom[p++];assert.ok(flag<=1);
  if(flag)result[199]=arrow;
  for(let i=0;i<4;i++){
   const r=readRow(p);result.set(r.row,20+40*i);p=r.next;
  }
  // Only the title replaces the lower frame border with a private
  // artwork row. Keep comparing all 200 tile IDs; hub_music.cjs also
  // checks the exact credit glyph pixels at LCD y136 on both title states.
  if(name==='Title'||name==='TitleNoSave'){
   const credit=offset('DemoTitleCreditRow');
   result.set(rom.subarray(credit,credit+20),180);
  }
  return result;
 };
 const tool=id=>{
  const p=offset('DemoToolRows')+2*(id-1);
  const bank=Math.floor(p/16384),addr=rom.readUInt16LE(p);
  return readRow(bank*16384+addr-16384).row;
 };
 return {panel,readRow,tool};
};
