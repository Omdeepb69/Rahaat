import puppeteer from 'puppeteer-core'; import fs from 'fs';
export const W='http://localhost:5199', A='http://127.0.0.1:8099';
export const acc=Object.fromEntries(fs.readFileSync('../acc.csv','utf8').trim().split('\n').slice(1).map(l=>l.trim()).map(l=>{const p=l.split(',');return [p[3],p[4]]}));
export const sleep=ms=>new Promise(r=>setTimeout(r,ms));
export async function launch(){return puppeteer.launch({executablePath:'/usr/bin/google-chrome',headless:true,userDataDir:'../chr1',args:['--mute-audio','--hide-scrollbars','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+process.cwd()+'/silence.wav','--force-color-profile=srgb','--autoplay-policy=no-user-gesture-required']})}
export async function record(page,dir){fs.mkdirSync(dir,{recursive:true});const c=await page.createCDPSession();const list=[];let n=0;const marks={};
 c.on('Page.screencastFrame',e=>{const f=`${String(n++).padStart(5,'0')}.jpg`;fs.writeFileSync(`${dir}/${f}`,Buffer.from(e.data,'base64'));list.push([f,e.metadata.timestamp]);c.send('Page.screencastFrameAck',{sessionId:e.sessionId}).catch(()=>{})});
 await c.send('Page.startScreencast',{format:'jpeg',quality:90,everyNthFrame:1});
 return {mark:k=>{marks[k]=Date.now()/1000},stop:async()=>{await c.send('Page.stopScreencast');fs.writeFileSync(`${dir}/index.json`,JSON.stringify({list,marks}))}}}
export async function login(code){const r=await fetch(A+'/api/v1/auth/login',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(code==='state-32'?{level:'state',state_code:'32',password:acc[code]}:{level:'district',state_code:'32',district_code:code.split('-')[1],password:acc[code]})});return (await r.json())}
