const {chromium}=require('playwright-core'),{spawn}=require('child_process'),fs=require('fs'),path=require('path'),os=require('os');
const app=process.argv[2],run=process.argv[3],sleep=ms=>new Promise(r=>setTimeout(r,ms));fs.mkdirSync('out',{recursive:true});
(async()=>{const P=path.join(os.tmpdir(),'fontprofile');const file=path.join(os.tmpdir(),'Fonts.pptx');fs.copyFileSync('rec.pptx',file);
const p=spawn(app,['--remote-debugging-port=9333',file],{env:{...process.env,EO_DESKTOP_PROFILE:P},stdio:'ignore'});const t0=Date.now();
let b;while(!b){await sleep(300);b=await chromium.connectOverCDP('http://127.0.0.1:9333').catch(()=>0)}
let frame;while(!frame){await sleep(100);for(const c of b.contexts())for(const pg of c.pages())for(const f of pg.frames())if(await f.evaluate(()=>!!(window.Asc&&Asc.editor&&Asc.editor.WordControl&&Asc.editor.WordControl.m_oLogicDocument&&Asc.editor.WordControl.m_oLogicDocument.Slides.length)).catch(()=>0))frame=f}
let last='',n=0;const names=['PT Sans','PT Sans Caption','PT Serif','PT Mono','Century Gothic','Gill Sans MT','Palatino Linotype','Lato','Calibri'];
while(Date.now()-t0<60000&&n<12){const s=await frame.evaluate(names=>{const L=Common.ElixirLocalFonts;return JSON.stringify([L&&L.localNames().length,!!(L&&L.desktopPolicy),names.map(n=>{try{return AscFonts.g_fontApplication.GetFontFileWeb(n,0).m_wsFontName}catch(e){return 'ERR'}})])},names).catch(e=>'x');
if(s!==last){console.log(run,Date.now()-t0,s);last=s;for(const w of [0,1500]){await sleep(w);await frame.page().screenshot({path:`out/${run}-${n++}.png`}).catch(()=>0)}}await sleep(100)}
p.kill();setTimeout(()=>process.exit(0),1000)})().catch(e=>{console.log(e);process.exit(1)});
