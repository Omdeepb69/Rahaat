import numpy as np, soundfile as sf
sr=44100;D=57.2;t=np.arange(int(sr*D))/sr;out=np.zeros((len(t),2));rng=np.random.default_rng(4)
ch=[[146.83,220,277.18,369.99],[123.47,185,293.66,369.99],[98,196,246.94,369.99],[110,164.81,277.18,329.63]]
L=7.15
for n in range(8):
    s=n*L; e=np.clip((t-s+1.2)/2.4,0,1)*np.clip((s+L+1.2-t)/2.4,0,1); e=np.sin(e*np.pi/2)**2
    for j,f in enumerate(ch[n%4]):
        for det,pan in((-.35,.3),(.35,.7)):
            w=np.sin(2*np.pi*(f+det)*t)+.28*np.sin(4*np.pi*(f+det)*t+.5)+.1*np.sin(6*np.pi*(f+det)*t)
            out[:,0]+=e*w*(1-pan)*.16;out[:,1]+=e*w*pan*.16
    for k in range(8):   # soft plucks
        a=s+k*L/8
        if a<8.6 or a>D-3: continue
        f=ch[n%4][[0,2,1,3,2,3,1,2][k]]*2;i=int(a*sr);m=min(len(t)-i,int(1.6*sr));u=np.arange(m)/sr
        p=np.sin(2*np.pi*f*u)*np.exp(-u*4.2)*np.clip(u*200,0,1)*.13;q=.35+.3*rng.random();out[i:i+m,0]+=p*(1-q);out[i:i+m,1]+=p*q
out*=(np.clip(t/1.5,0,1)*np.clip((D-t)/2.2,0,1))[:,None];out/=np.abs(out).max();sf.write('music.wav',out*.8,sr)
