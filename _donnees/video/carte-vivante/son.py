# Bande-son synthétique de « La carte vivante » (20 s). Claude ne peut pas l'écouter : à valider à l'oreille.
import json, numpy as np, wave
SR=44100; N=SR*20; t=np.arange(N)/SR; s=np.zeros(N)
D=json.load(open('donnees.json')); F1,F2,FS2,FS3=30,396,420,510
def tps(f): return 0 if f<=F1 else D['duree'] if f>=F2 else D['duree']*((f-F1)/(F2-F1))**1.12
jours=[]; j=0
for f in range(FS2):
    jj=int(tps(f)//86400)+1
    if jj!=j: j=jj; jours.append(f)
def ajouter(sig, f, gain=1.0):
    i=int(f/30*SR); n=min(len(sig), N-i); s[i:i+n]+=sig[:n]*gain
def coup(f0=110, f1=42, duree=0.32):   # battement grave
    x=np.arange(int(SR*duree))/SR; freq=f1+(f0-f1)*np.exp(-x*18); ph=2*np.pi*np.cumsum(freq)/SR; return np.sin(ph)*np.exp(-x*9)
rng=np.random.default_rng(4)
# 1. nappe grave qui monte pendant la saison
env=np.clip(t/13.2,0,1)**1.3*(t<13.2); nappe=(np.sin(2*np.pi*55*t)+0.6*np.sin(2*np.pi*82.5*t+0.3)+0.35*np.sin(2*np.pi*110*t))*(0.75+0.25*np.sin(2*np.pi*0.35*t)); s+=nappe*env*0.16
# 2. un battement par jour de saison
for k,f in enumerate(jours): ajouter(coup(), f, 0.55+0.03*k)
# 3. le crépitement des prises d'assaut (une par événement, très court)
ev=[e for e in D['ev'] if e[3]]; fr=0
tic=np.exp(-np.arange(int(SR*0.012))/SR*420)
for e in ev:
    while fr<F2 and tps(fr+1)<=e[0]: fr+=1
    i=int((fr+rng.random())/30*SR); n=len(tic)
    if i+n<N: s[i:i+n]+=tic*rng.standard_normal(n)*0.035
# 4. montée avant la coupure, puis silence net
m=(t>9.5)&(t<13.2); x=(t[m]-9.5)/3.7; bruit=rng.standard_normal(m.sum()); s[m]+=np.sin(2*np.pi*(180+520*x**2)*t[m])*x**2*0.10+bruit*x**3*0.05
s[int(13.2*SR):int(14.0*SR)]*=np.linspace(1,0,int(14.0*SR)-int(13.2*SR))**3
# 5. la phrase : deux impacts graves
def impact(duree=1.8, f=38):
    x=np.arange(int(SR*duree))/SR; return (np.sin(2*np.pi*f*x)*np.exp(-x*2.2)+rng.standard_normal(len(x))*np.exp(-x*14)*0.5)
ajouter(impact(), FS2, 0.85); ajouter(impact(1.6,44), FS2+18, 0.7)
# 6. la signature : un accord clair et un battement
x=np.arange(int(SR*2.6))/SR; accord=sum(np.sin(2*np.pi*f*x) for f in (220,277.18,329.63,440,554.37))*np.exp(-x*1.6)*(1-np.exp(-x*400))
ajouter(accord, FS3, 0.13); ajouter(coup(120,48,0.4), FS3, 0.8)
s[-int(SR*0.4):]*=np.linspace(1,0,int(SR*0.4))
s=np.tanh(s*1.1); s=s/np.max(np.abs(s))*0.89
w=wave.open('son.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.repeat((s*32767).astype('<i2')[:,None],2,axis=1)).tobytes()); w.close()
print('battements aux images', jours, '· prises', len(ev))
