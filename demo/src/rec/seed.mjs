import * as m from './lib.mjs';
const J={'content-type':'application/json'};
export async function call(answers,pos,district='555'){
 const s=await (await fetch(m.A+'/api/v1/public/calls',{method:'POST',headers:J,body:JSON.stringify({state_code:'32',district_code:district})})).json();
 const H={'X-Call-Token':s.token};
 if(pos) await fetch(`${m.A}/api/v1/public/calls/${s.call_id}/position`,{method:'PUT',headers:{...J,...H},body:JSON.stringify({latitude:pos[0],longitude:pos[1],accuracy_m:12})});
 let st=s; for(const k of Object.keys(answers)){ if(st.done) break; const a=answers[st.step]??'skip'; const f=new FormData(); f.set('step',st.step); f.set('text',a); st=await (await fetch(`${m.A}/api/v1/public/calls/${s.call_id}/turns`,{method:'POST',headers:H,body:f})).json(); console.log(st.step,st.heard,JSON.stringify(st.facts),st.detail??'')}
 if(!st.done) st=await (await fetch(`${m.A}/api/v1/public/calls/${s.call_id}/finish`,{method:'POST',headers:H})).json();
 console.log('ticket',st.ticket)}
if(process.argv[2]==='seed'){
await call({situation:'Water has entered the ground floor and is still rising',location:'Near Kalady bridge',people:'4 people',safety:'My mother is elderly and cannot walk',callback:'9000000001',name:'skip'},[10.1665,76.4390]);
await call({situation:'सड़क पर पानी भर गया है और गाड़ी फँस गई है',location:'परावूर बाज़ार के पास',people:'2 लोग',safety:'नहीं',callback:'9000000002',name:'skip'},[10.1410,76.2300]);
await m.sleep(500);
const t=await m.login('district-555');const H={...J,authorization:'Bearer '+t.access_token};
const d=await (await fetch(m.A+'/api/v1/disasters',{headers:H})).json(); const id=(d.items??d)[0].id; console.log(id);
console.log(JSON.stringify(await (await fetch(m.A+'/api/v1/resources/options',{headers:H})).json()));
for(const [callsign,resource_type,name,capacity,base,lat,lon] of [['BOAT-ALV-1','rescue_boat','Aluva rescue boat',8,'Aluva fire station',10.1060,76.3570],['BOAT-PRV-2','rescue_boat','Paravur rescue boat',6,'Paravur jetty',10.1440,76.2280],['AMB-EKM-4','ambulance','Ernakulam ambulance',2,'General Hospital',9.9750,76.2830]]){
 const r=await (await fetch(m.A+'/api/v1/resources',{method:'POST',headers:H,body:JSON.stringify({disaster_id:id,callsign,resource_type,name,capacity,crew_size:3,base_name:base})})).json(); console.log(r.id??JSON.stringify(r));
 if(r.id) await fetch(`${m.A}/api/v1/resources/${r.id}/position`,{method:'PUT',headers:H,body:JSON.stringify({latitude:lat,longitude:lon})});
}}
