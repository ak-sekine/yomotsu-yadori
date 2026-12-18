// Use the same actual map movement and game input as the full chapter
// regression. The default exchanges.cjs run proves these are optional;
// this run additionally opens all four and rechecks them after retries.
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const run=spawnSync(process.execPath,[path.join(__dirname,'exchanges.cjs'),'--closets'],{stdio:'inherit'});
if(run.error)throw run.error;
process.exitCode=run.status??1;
