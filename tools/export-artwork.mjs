import os from 'node:os';import {spawn} from 'node:child_process';import fs from 'node:fs';const port=9877,out=process.argv[2];
const p=spawn('google-chrome',['--headless=new',`--remote-debugging-port=${port}`,`--user-data-dir=${os.tmpdir()}/mh-artwork`,'--no-first-run','about:blank'],{stdio:'ignore'});
const sl=t=>new Promise(r=>setTimeout(r,t));let t;for(let i=0;i<60;i++){try{t=(await(await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x=>x.type=='page');if(t)break}catch{}await sl(250)}
const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0;const q={};ws.onmessage=e=>{const m=JSON.parse(e.data);q[m.id]?.(m.result)};
const c=(method,params={})=>new Promise(r=>{q[++id]=r;ws.send(JSON.stringify({id,method,params}))});
await c('Emulation.setDeviceMetricsOverride',{width:1700,height:1000,deviceScaleFactor:1,mobile:false});
await c('Page.navigate',{url:'http://localhost:8765/models/artwork/artwork.html'});await sl(2500);
const ev=async x=>(await c('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true})).result.value;
await ev('document.fonts.ready.then(()=>1)');
const L=await ev('[...document.querySelectorAll(".a")].map(e=>{const r=e.getBoundingClientRect();return[e.id,r.x+scrollX,r.y+scrollY,r.width,r.height]})');
const cap=async([n,x,y,width,height],s='')=>fs.writeFileSync(`${out}/${n}${s}.png`,Buffer.from((await c('Page.captureScreenshot',{captureBeyondViewport:true,clip:{x,y,width,height,scale:1}})).data,'base64'));
for(const r of L)await cap(r);await ev('document.body.classList.add("mask")');await cap(L.find(r=>r[0]=='onyx_top'),'_foil');
console.log(L.length);p.kill();process.exit(0)
