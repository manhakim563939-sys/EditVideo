// node shoot.js <outdir> <t0> <t1> <fps>   |  node shoot.js <outdir> t1,t2,...
const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const [,,o,a,b,f]=process.argv;const br=await chromium.launch();const pg=await br.newPage({viewport:{width:1080,height:1920}});
pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.goto('file://'+__dirname+'/overlay.html');await pg.evaluate(async()=>{await Promise.all([...document.fonts].map(f=>f.load()));await Promise.all([...document.images].map(i=>i.decode()))});
const c=await pg.context().newCDPSession(pg);await c.send('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
const fr=b?Array.from({length:b-a},(_,i)=>[+a+i,(+a+i)/f]):a.split(',').map((t,i)=>[i,+t]);
for(const [i,t] of fr){await pg.evaluate(t=>seek(t),t);const r=await c.send('Page.captureScreenshot',{format:'png',optimizeForSpeed:true});fs.writeFileSync(`${o}/${String(i).padStart(5,'0')}.png`,Buffer.from(r.data,'base64'))}
await br.close()})()
