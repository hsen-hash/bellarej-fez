// node shots.js outdir WxH name=js ...   (each view runs after the world is loaded, frozen in #capture mode)
const {chromium}=require('playwright');const [,,dir,size,...V]=process.argv;const [w,h]=size.split('x').map(Number);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:w,height:h}});
p.on('console',m=>['error','warning'].includes(m.type())&&!/ReadPixels|GPU stall/.test(m.text())&&console.log(m.type(),m.text().slice(0,900)));p.on('pageerror',e=>console.log('PAGEERR',e.stack.slice(0,900)));
const t=Date.now();await p.goto('http://localhost:8123/#capture');await p.waitForFunction(()=>document.getElementById('cover').classList.contains('ready')||document.getElementById('go').hidden,{timeout:80000});console.log('ready',Date.now()-t);
await p.waitForFunction(()=>!fez.st||!fez.st()||!fez.st().folk||fez.st().folk(),{timeout:20000}).catch(()=>console.log('no folk'));
for(const v of V){const i=v.indexOf('=');const t=Date.now();await p.evaluate(v.slice(i+1));await p.waitForTimeout(900);await p.evaluate(()=>fez.step(.001));await p.screenshot({path:`${dir}/${v.slice(0,i)}.png`,timeout:60000});console.log(v.slice(0,i),Date.now()-t,JSON.stringify(await p.evaluate(()=>({c:fez.info().calls,t:fez.info().triangles}))))}
await b.close()})().catch(e=>{console.log(String(e).slice(0,600));process.exit(1)})
