// contact sheet of the cat in motion, seen from the side: node gait.js
const ROOT = require('path').dirname(__dirname), WORK = process.env.WORK || ROOT + '/work';
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:400,height:260}});p.on('pageerror',e=>console.log('ERR',e.stack.slice(0,600)));await p.goto('http://localhost:8123/#capture');await p.waitForFunction(()=>!document.getElementById('go').disabled,null,{timeout:60000});const D=WORK+'/gait';fs.rmSync(D,{recursive:true,force:true});fs.mkdirSync(D);
await p.evaluate(()=>{document.body.classList.add('clean');fez.dry=true;fez.start();fez.hour(1,true);const s=fez.st().souk();fez.P.p.set(s[0],80,s[1]);fez.swap('cat');fez.puss().fur&&0;fez.catView=(w,l)=>{const W=fez.W,x=(W.p.x+W.h.x)/2,z=(W.p.z+W.h.z)/2,a=W.body+(fez.ang??-1.35),r=fez.rr||1.15;w.set(x+Math.sin(a)*r,W.p.y+(fez.up||.34),z+Math.cos(a)*r);l.set(x,W.p.y+.2,z)}});
const R=async(n,pre,k,each)=>{await p.evaluate(pre);for(let i=0;i<k;i++){const u=await p.evaluate(`(()=>{${each};fez.dry=false;fez.snap();fez.st;fez.step(1/600);fez.dry=true;return document.getElementById('view').toDataURL('image/jpeg',.9)})()`);fs.writeFileSync(`${D}/${n}${String(i).padStart(2,'0')}.jpg`,Buffer.from(u.slice(23),'base64'))}};
await R('a','fez.I.keys.KeyW=true;for(let i=0;i<40;i++)fez.step(1/60)',6,'for(let i=0;i<4;i++)fez.step(1/60)');
await R('b','fez.I.keys.ShiftLeft=true;for(let i=0;i<50;i++)fez.step(1/60)',6,'for(let i=0;i<2;i++)fez.step(1/60)');
await R('c','fez.I.keys.ShiftLeft=false;fez.I.keys.KeyA=true;fez.ang=-.4;fez.rr=1.5;for(let i=0;i<20;i++)fez.step(1/60)',6,'for(let i=0;i<6;i++)fez.step(1/60)');
await R('d','fez.ang=-1.35;fez.I.keys={};for(let i=0;i<30;i++)fez.step(1/60);fez.leap()',6,'for(let i=0;i<7;i++)fez.step(1/60)');
await R('e','fez.up=.95;for(let i=0;i<60;i++)fez.step(1/60)',6,'for(let i=0;i<44;i++)fez.step(1/60);fez.ang+=.5');
await b.close()})()
