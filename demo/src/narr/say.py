import json,sys,soundfile as sf,numpy as np
from kokoro_onnx import Kokoro
k=Kokoro("kk/model.onnx","kk/voices.bin")
voice=sys.argv[1] if len(sys.argv)>1 else "hf_alpha"
R="ɹˈɑːhət"
lines=[
 ("problem","When the water rises, nobody calls for help in perfect English. They call in Malayalam. In Tamil. In Bengali. And every minute counts."),
 ("intro","This is RAAHAT. Anyone can report an emergency, in their own language, straight from a browser."),
 ("call","It asks one short question at a time, and picks out the place, the people, and the danger."),
 ("stack","Underneath is the Sarvam stack. SAARAS listens. BULBUL asks the next question. Sarvam Translate gives the control room English. And Sarvam one oh five B pulls out the facts, kept only when the caller's own words back them up."),
 ("board","The report lands live on the right district's board, with the whole conversation attached."),
 ("dispatch","RAAHAT suggests which team to send, and shows why. A person always makes the decision."),
 ("close","RAAHAT. Help, in every language. Built with Sarvam."),
]
sub={"RAAHAT":R,"SAARAS":"sˈɑːɹəs","BULBUL":"bˈʊlbʊl","Sarvam":"sˈɑːɹvəm","Malayalam":"mˌæləjˈɑːləm"}
out={}
import re
for key,text in lines:
    parts=re.split("("+"|".join(sub)+")",text); ph=""
    for p in parts:
        if p in sub: ph+=sub[p]
        elif p.strip():
            m=re.match(r"^(\s*)(.*?)(\s*)$",p,re.S); q=k.tokenizer.phonemize(m[2],"en-gb") if re.search(r"\w",m[2]) else m[2]
            ph+=m[1]+q+m[3]
        else: ph+=p
    a,sr=k.create(ph,voice=voice,speed=1.08,is_phonemes=True)
    nz=np.where(np.abs(a)>0.01)[0]; a=a[max(0,nz[0]-1200):nz[-1]+2400]
    sf.write(f"narr/{key}.wav",a,sr); out[key]={"dur":len(a)/sr,"text":text.replace("RAAHAT","Raahat").replace("SAARAS","Saaras").replace("BULBUL","Bulbul")}
    print(key,round(len(a)/sr,2),ph)
json.dump(out,open("narr/lines.json","w"),indent=1); print(sum(v["dur"] for v in out.values()))
