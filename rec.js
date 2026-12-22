const {chromium}=require('playwright-core'),{spawn}=require('child_process'),fs=require('fs'),path=require('path'),os=require('os');
const [,,app,mode]=process.argv,sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const T=fs.mkdtempSync(path.join(os.tmpdir(),'rec-')),P=mode==='default'?path.join(process.env.APPDATA,'marmota-office'):path.join(T,'profile');
fs.mkdirSync(P,{recursive:true});fs.writeFileSync(P+'/desktop-settings.json','{"recoverySeconds":15}');
const file=path.join(T,'Präsentation 0.7.pptx');fs.copyFileSync('rec.pptx',file);
const env={...process.env};if(mode!=='default')env.EO_DESKTOP_PROFILE=P;
const p=spawn(app,['--remote-debugging-port=9333',file],{env,stdio:'inherit'});
let b;for(let i=0;i<60&&!b;i++){await sleep(1000);b=await chromium.connectOverCDP('http://127.0.0.1:9333').catch(()=>0)}
let frame;for(let i=0;i<90&&!frame;i++){await sleep(1000);for(const c of b.contexts())for(const pg of c.pages())for(const f of pg.frames())if(await f.evaluate(()=>!!(window.Common&&document.querySelector('#editor_sdk')&&Common.NotificationCenter)).catch(()=>0))frame=f}
console.log('editor',!!frame);await sleep(8000);const top=frame.page();top.on('console',m=>console.log('console',m.text().slice(0,300)));
await top.evaluate(()=>{window.__m=[];const o=RegExp.prototype.test;RegExp.prototype.test=function(x){if(this.source==='storage is full')__m.push(String(x));return o.call(this,x)}});
const st=t=>{const R=path.join(P,'recovery');console.log(mode,t,fs.existsSync(R)?fs.readdirSync(R).map(f=>f.slice(-18)+' '+fs.statSync(path.join(R,f)).size):'no folder','|',fs.existsSync(P+'/desktop-safety.log')?fs.readFileSync(P+'/desktop-safety.log','utf8').trim().split('\n').slice(-8).map(l=>l.slice(11)).join(' ; '):'')};
await frame.evaluate(()=>Asc.editor.AddShapeOnCurrentPage('rect'));await sleep(19000);st('shape');console.log('errors',await top.evaluate(()=>__m));
await frame.evaluate(()=>Asc.editor.DublicateSlide());await sleep(28000);st('slide');console.log('errors',await top.evaluate(()=>__m));
p.kill();setTimeout(()=>process.exit(0),1500)})().catch(e=>{console.log(e);process.exit(1)});
