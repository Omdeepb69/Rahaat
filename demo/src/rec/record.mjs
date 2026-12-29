import * as m from './lib.mjs'; import puppeteer from 'puppeteer-core';
const {sleep,W}=m; const log=(...a)=>console.log(...a); const OUT=process.argv[2];
const L=(dir,w,h,s)=>puppeteer.launch({executablePath:'/usr/bin/google-chrome',headless:true,userDataDir:dir,defaultViewport:null,args:['--mute-audio','--hide-scrollbars','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+process.cwd()+'/silence.wav','--force-device-scale-factor='+s,`--window-size=${w},${h}`]});
const light=[{name:'prefers-color-scheme',value:'light'}];
const db=await L('../chrD',1440,896,1.5); const d=(await db.pages())[0]; await d.emulateMediaFeatures(light);
// landing
await d.goto(W+'/'); await sleep(2500); log(await d.evaluate(()=>[innerWidth,innerHeight])); const rl=await m.record(d,OUT+'/land'); rl.mark('a'); await sleep(1800); await d.evaluate(()=>{const t0=performance.now();(function f(t){const k=Math.min(1,(t-t0)/2600),e=k<.5?2*k*k:1-2*(1-k)**2;scrollTo(0,e*760);if(k<1)requestAnimationFrame(f)})(t0)}); await sleep(3400); await rl.stop();
// sign in
await d.goto(W+'/login'); await d.waitForSelector('select'); await sleep(1000);
await (await d.$$('select'))[0].select('32'); await sleep(300); await (await d.$$('select'))[1].select('555'); await d.type('input[type=password]',m.acc['district-555']); await d.click('button[type=submit]'); await sleep(4500);
await d.evaluate(()=>{const x=[...document.querySelectorAll('details[open]')].find(e=>/Legend/.test(e.textContent)); if(x) x.open=false;
 const c=document.createElement('div');c.id='__cur';c.style.cssText='position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;transform:translate(700px,500px)';c.innerHTML='<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2l15 11-7 1-4 7z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>';document.documentElement.appendChild(c);document.addEventListener('mousemove',e=>{c.style.transform=`translate(${e.clientX-4}px,${e.clientY-2}px)`},true)});
let mx=700,my=500; async function move(x,y,ms=600){const n=Math.round(ms/33);for(let i=1;i<=n;i++){const e=i/n,k=e<.5?2*e*e:1-2*(1-e)**2;await d.mouse.move(mx+(x-mx)*k,my+(y-my)*k);await sleep(28)}mx=x;my=y}
async function clickText(re){const h=await d.evaluateHandle(s=>{const r=new RegExp(s,'i');return [...document.querySelectorAll('button')].filter(x=>x.offsetParent!==null&&!x.disabled&&r.test(x.textContent.trim()))[0]},re);const el=h.asElement();if(!el){log('MISSING',re);return false}
 await el.evaluate(async e=>{let s=e.parentElement;while(s&&!(s.scrollHeight>s.clientHeight+4&&/auto|scroll/.test(getComputedStyle(s).overflowY)))s=s.parentElement;const r=e.getBoundingClientRect();if(s&&s!==document.documentElement&&s!==document.body&&(r.top<150||r.bottom>innerHeight-90)){s.scrollBy({top:r.top-430,behavior:'smooth'})}window.scrollTo(0,0)});await sleep(700);const r=await el.boundingBox();await move(r.x+r.width/2,r.y+r.height/2,550);await sleep(150);await d.mouse.click(mx,my);return true}
// caller
const pb=await L('../chrP',500,2087,2); const p=(await pb.pages())[0]; await pb.defaultBrowserContext().overridePermissions(W,['geolocation','microphone']); await p.emulateMediaFeatures(light); await p.setGeolocation({latitude:10.1083,longitude:76.3560,accuracy:9});
await p.goto(W+'/report'); await sleep(1800); log(await p.evaluate(()=>[innerWidth,innerHeight]));
await (await p.$$('select'))[0].select('32'); await sleep(300); await (await p.$$('select'))[1].select('555'); await sleep(300);
await p.evaluate(()=>[...document.querySelectorAll('button')].find(x=>/Share my location/.test(x.textContent)).click()); await sleep(900);
const rp=await m.record(p,OUT+'/phone'); await p.evaluate(()=>document.querySelector('form button[type=submit]').click()); await sleep(2200); rp.mark('call');
const boxes=()=>p.evaluate(()=>['.stage','.question','.facts-card','.transcript-card','.type-row'].map(s=>{const r=document.querySelector(s)?.getBoundingClientRect();return r?[s,Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]:[s]}));
log(JSON.stringify(await boxes())); await p.screenshot({path:'q0.png'});
const seg=new Intl.Segmenter('ml',{granularity:'grapheme'});
async function answer(t,k){await p.focus('input[aria-label="Type your answer"]');rp.mark('type'+k);for(const {segment} of seg.segment(t)){await p.keyboard.sendCharacter(segment);await sleep(50)}await sleep(200);rp.mark('send'+k);await p.keyboard.press('Enter');await sleep(1700);rp.mark('after'+k);await p.screenshot({path:`q${k}.png`});log(JSON.stringify(await boxes()))}
await answer('വീട്ടിൽ വെള്ളം കയറി, ഞങ്ങൾ 5 പേർ മുകളിൽ കുടുങ്ങി',1);
await answer('ആലുവ റെയിൽവേ സ്റ്റേഷൻ',2);
await answer('9000000003',3);
const rd=await m.record(d,OUT+'/desk'); rd.mark('start'); await sleep(1500);
await answer('ലക്ഷ്മി',4); rd.mark('sent'); await rp.stop(); await pb.close();
for(let i=0;i<40;i++){ if(await d.evaluate(()=>/ആലുവ/.test(document.querySelector('main')?.innerText||''))) break; await sleep(150)} rd.mark('arrived'); await sleep(1800); await d.screenshot({path:'e1.png'});
const q=await d.$$('.queue-item'); const texts=await Promise.all(q.map(x=>x.evaluate(e=>e.innerText.replace(/\n/g,' ')))); log(texts); const r=await q[texts.findIndex(t=>/ആലുവ/.test(t))].boundingBox(); await move(r.x+190,r.y+45,700); await sleep(150); await d.mouse.click(mx,my); rd.mark('open'); await sleep(2600); await d.screenshot({path:'e2.png'});
rd.mark('convo'); await d.evaluate(()=>{const h=[...document.querySelectorAll('h2,h3,h4')].find(x=>/^Reports?/i.test(x.textContent.trim()));let s=h.parentElement;while(!(s.scrollHeight>s.clientHeight+4&&/auto|scroll/.test(getComputedStyle(s).overflowY)))s=s.parentElement;window.__p=s;s.scrollBy({top:h.getBoundingClientRect().top-300,behavior:'smooth'})}); await sleep(2500); await d.screenshot({path:'e3.png'});
rd.mark('ops'); await clickText('^Confirm$'); await sleep(1200); rd.mark('verify'); await d.evaluate(()=>window.__p.scrollTo({top:0})); await clickText('^Verify$'); await sleep(1500);
rd.mark('approve'); await clickText('^Approve$'); await sleep(1400); await d.screenshot({path:'e4.png'}); rd.mark('dialog'); await clickText('^Approve dispatch$'); rd.mark('approved'); await sleep(2600); await d.screenshot({path:'e5.png'}); rd.mark('end'); await rd.stop(); await db.close();
