const $=i=>document.getElementById(i), cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), io=k=>{k=cl(k);return k<.5?4*k**3:1-(-2*k+2)**3/2}, out=k=>1-(1-cl(k))**4, P=(t,a,d)=>cl((t-a)/d), mix=(a,b,k)=>a+(b-a)*k;
window.T={problem:.5,intro:9.5,call:15.9,stack:24.1,board:38.3,dispatch:44.4,close:51.6,end:57};
const CAP=[[9.6,15.3,'Report in your own language, straight from a browser'],[16,23.4,'Speak or type. It asks for the place, the people, the danger'],
[24.2,25.9,'Underneath is the Sarvam stack'],[26.05,27.1,'Saaras listens'],[27.2,29.1,'Bulbul asks the next question'],[29.25,32.1,'Sarvam Translate gives the control room English'],[32.2,34.9,'Sarvam 105B pulls out the facts'],[35,37.6,"Kept only when the caller's own words back them up"],
[38.4,43.9,"Live on the right district's board, conversation attached"],[44.5,46.7,'RAAHAT suggests which team to send'],[46.8,47.75,'And shows why'],[47.85,51,'A person always makes the decision']];
const WORDS=[['സഹായിക്കൂ','Malayalam',4.3],['உதவுங்கள்','Tamil',5.85],['সাহায্য করুন','Bengali',6.7]];
$('words').innerHTML=WORDS.map((w,i)=>`<div class="w" style="position:absolute;left:${110+i*580}px;width:540px;top:390px;text-align:center"><div class="serif" style="font-size:${i==2?84:88}px;line-height:1.7;white-space:nowrap">${w[0]}</div><div style="font-size:30px;color:#26308f;font-weight:500;margin-top:8px">${w[1]}</div></div>`).join('');
$('wave').innerHTML=Array.from({length:23},(_,i)=>`<rect x="${i*15}" width="7" rx="3.5" fill="${i%4?'#fb760c':'#5b6be0'}"/>`).join('');
$('rings').innerHTML=[0,1,2,3].map(()=>`<circle cx="171" cy="85" fill="none" stroke="#5b6be0" stroke-width="3"/>`).join('')+'<circle cx="171" cy="85" r="24" fill="#fb760c"/>';
$('tr').innerHTML='<div class="serif" style="position:absolute;left:0;top:28px;font-size:92px;line-height:1.1;color:#c2540a">അ</div><div style="position:absolute;left:120px;top:78px;width:100px;height:4px;background:#5b6be0;border-radius:2px" id="ar"></div><div class="serif" style="position:absolute;right:20px;top:20px;font-size:112px;line-height:1.1;color:#26308f" id="A">A</div>';
$('qt').innerHTML='<div style="font-size:19px;color:#6a6d82">Illustration</div><div style="font-size:26px;line-height:1.5;margin-top:4px">ഞങ്ങൾ <span id="hl" style="background:linear-gradient(#ffd9b8,#ffd9b8) no-repeat 0 0/0% 100%;border-radius:6px;padding:2px 6px">5 പേർ</span></div><div id="fact" style="margin-top:14px;display:inline-block;background:#e9edff;color:#26308f;font-size:25px;font-weight:600;padding:9px 18px;border-radius:30px">People: 5</div>';
const cache={};const at=(k,t)=>{const a=FOOT[k].f;let i=0;while(i+1<a.length&&a[i+1][1]<=t)i++;return a[i]};
async function set(id,k,t){const f=at(k,t),u=`../take2/${k}/${f[0]}`,e=$(id);if(e.dataset.u!==u){e.src=u;e.dataset.u=u;await e.decode()}return f}
const vis=(id,t,a,b,f=.45)=>{const o=Math.min(P(t,a,f),1-P(t,b-f,f));$(id).style.opacity=o;$(id).style.visibility=o>0?'visible':'hidden';return o>0};
// footage clock: [video time, footage time]
const map=(t,ks)=>{for(let i=1;i<ks.length;i++)if(t<=ks[i][0]){const[a,b]=[ks[i-1],ks[i]];return b[2]==='cut'?a[1]:mix(a[1],b[1],P(t,a[0],b[0]-a[0]))}return ks.at(-1)[1]};
const cam=(t,ks)=>{let r=ks[0].slice(1);for(let i=1;i<ks.length;i++){const k=io(P(t,ks[i][0],ks[i][4]||1.1));r=r.map((v,j)=>mix(v,ks[i][j+1],k))}return r};
window.DESK=[[38,3.3],[41,6.3],[41.02,9.2],[41.6,10],[43.4,13.2],[44.3,13.8],[44.32,21.35],[45.3,22.3],[47.3,22.75],[47.7,23.5],[48.4,25.6],[49.7,27.5],[51.6,30.2]];
window.CAMS=[[0,720,405,1],[39.2,330,330,1.75],[41.1,1210,420,1.75],[44.2,1210,490,1.8,.5],[47.3,770,430,1.5,.8],[49.8,1190,470,1.65]];
window.seek=async t=>{
 // background
 const hero=Math.max(1-P(t,8.7,1.2),P(t,51,1.2)), dia=Math.min(P(t,23.6,.9),1-P(t,37.6,.9));
 const br=Math.sin(t*.55)*26;$('b2').style.top=mix(mix(-900,-760,dia),-560,io(hero))+br+'px';$('b1').style.top=mix(-880,-420,io(Math.max(hero,dia*.4)))-br+'px';
 $('b2').style.transform=`translateX(${Math.sin(t*.3)*60}px) scale(${1+.03*Math.sin(t*.8)})`;
 if(vis('s1',t,-.5,9.3)){const e=P(t,.35,.9);$('s1a').style.opacity=Math.min(out(e),1-P(t,3.75,.4));$('s1a').style.transform=`translateY(${(1-out(e))*50}px)`;
  document.querySelectorAll('.w').forEach((w,i)=>{const k=out(P(t,WORDS[i][2]-.05,.7));w.style.opacity=Math.min(k,1-P(t,7.35,.35));w.style.transform=`translateY(${(1-k)*60}px)`});
  const c=out(P(t,7.6,.6));$('s1c').style.opacity=c;$('s1c').style.transform=`scale(${.94+.06*c})`}
 if(vis('s2',t,9.1,15.8)){await set('land','land',map(t,[[9.1,0],[11.4,1.3],[15.8,4.6]]));const s=1400/2160;$('land').style.width='2160px';$('land').style.transform=`scale(${s*mix(1,1.05,io(P(t,9.4,5)))})`;const k=out(P(t,9.1,1));$('lf').style.transform=`translateY(${(1-k)*90}px)`}
 if(vis('s3',t,15.5,24)){const f=await set('ph1','phone',map(t,[[15.5,1.2],[16.8,3],[23.6,16.2]]));const u=`../take2/phone/${f[0]}`;for(const i of['ph2','ph3'])if($(i).dataset.u!==u){$(i).src=u;$(i).dataset.u=u;await $(i).decode()}
  const [c1,c2,c3]=f[2];const place=(p,i,w,c,h,bottom)=>{const s=w/460,H=(c[1]-c[0])*s,vh=h||H;$(p).style.height=vh+'px';$(i).style.width='500px';const y=bottom&&H>vh?-(c[1]*s)+vh:-c[0]*s;$(i).style.transform=`translate(${-20.5*s}px,${y}px) scale(${s})`};
  place('p1','ph1',540,[c1[0],(f[3]||500)-9]);place('p3','ph3',520,c2);
  const s=560/460,H=(c3[1]-c3[0])*s;place('p2','ph2',560,c3,Math.min(650,H),true);
  ['p1','p2','p3'].forEach((p,i)=>{const k=out(P(t,15.6+i*.18,.9));$(p).style.translate=`0 ${(1-k)*90}px`})}
 if(vis('s4',t,23.7,38.1)){$('s4h').style.transform=`translateY(${(1-out(P(t,23.8,.8)))*40}px)`;const on=[26.05,27.2,29.25,32.2];
  document.querySelectorAll('.card').forEach((c,i)=>{const k=out(P(t,on[i]-.15,.8)),act=t>=on[i]&&t<(on[i+1]||99);c.style.opacity=k;c.style.transform=`translateY(${(1-k)*80-(act?io(P(t,on[i],.5))*14:0)}px)`});
  const L=1760;const pr=[0,447,894,1341].reduce((a,x,i)=>a+io(P(t,on[i]-.1,.8))*(i?447:250),0);$('wp').style.strokeDasharray=L;$('wp').style.strokeDashoffset=L-Math.min(L,pr+io(P(t,33.2,1))*200);
  [...$('wave').children].forEach((r,i)=>{const h=16+Math.abs(Math.sin(t*5+i*.7)*Math.cos(t*2.1+i*.33))*130;r.setAttribute('height',h);r.setAttribute('y',85-h/2)});
  [...$('rings').querySelectorAll('circle')].slice(0,4).forEach((c,i)=>{const k=((t*.55+i/4)%1);c.setAttribute('r',24+k*58);c.setAttribute('opacity',1-k)});
  $('ar').style.width=io(P(t,30,.8))*100+'px';$('A').style.opacity=P(t,30.6,.5);$('hl').style.backgroundSize=io(P(t,35.2,.7))*100+'% 100%';$('fact').style.opacity=out(P(t,33.2,.5))}
 if(vis('s5',t,37.8,51.7)){await set('desk','desk',map(t,DESK));const [x,y,z]=cam(t,CAMS),s=1500/1440*z,W=1500,H=843;const tx=cl(W/2-x*s,W-1440*s,0),ty=cl(H/2-y*s,H-809*s,0);$('desk').style.width='1440px';$('desk').style.transform=`translate(${tx}px,${ty}px) scale(${s})`;$('df').style.transform=`translateY(${(1-out(P(t,37.8,1)))*90}px)`}
 if(vis('s6',t,51.3,58,.5)){['c1','c2','c3','c4'].forEach((c,i)=>{const k=out(P(t,[51.5,52.3,53.6,54.2][i],.9));$(c).style.opacity=k;$(c).style.transform=`translateY(${(1-k)*40}px)`})}
 const c=CAP.find(c=>t>=c[0]&&t<c[1]);if(c){$('cap').textContent=c[2];$('cap').style.opacity=Math.min(P(t,c[0],.2),1-P(t,c[1]-.15,.15))}else $('cap').style.opacity=0;
};
