# Bande-son synthétique de « Qui possède ta ville ? » (15 s). Claude ne peut pas l'écouter : à valider à l'oreille.
import numpy as np, wave
SR=44100; N=SR*15; t=np.arange(N)/SR; s=np.zeros(N); rng=np.random.default_rng(7)
S2,S3,S4,PRISE,S5=60,150,240,342,360
def ajouter(sig, f, gain=1.0):
    i=int(f/30*SR); n=min(len(sig), N-i); s[i:i+n]+=sig[:n]*gain
def coup(f0=110, f1=42, duree=0.32):
    x=np.arange(int(SR*duree))/SR; freq=f1+(f0-f1)*np.exp(-x*18); return np.sin(2*np.pi*np.cumsum(freq)/SR)*np.exp(-x*9)
def impact(duree=1.6, f=40):
    x=np.arange(int(SR*duree))/SR; return np.sin(2*np.pi*f*x)*np.exp(-x*2.4)+rng.standard_normal(len(x))*np.exp(-x*14)*0.5
def souffle(duree, monte=True):
    n=int(SR*duree); x=np.arange(n)/n; b=rng.standard_normal(n); b=np.convolve(b, np.ones(24)/24, 'same'); env=(x**2 if monte else (1-x)**2)*np.sin(np.pi*x)**0.5
    return b*env*3+np.sin(2*np.pi*np.cumsum(120+(700*x**2 if monte else 700*(1-x)**2))/SR)*env*0.25
def accord(notes, duree=2.4, amorti=1.6):
    x=np.arange(int(SR*duree))/SR; return sum(np.sin(2*np.pi*f*x) for f in notes)*np.exp(-x*amorti)*(1-np.exp(-x*400))
# nappe grave continue jusqu'à la prise
nappe=(np.sin(2*np.pi*55*t)+0.6*np.sin(2*np.pi*82.5*t+0.3))*(0.8+0.2*np.sin(2*np.pi*0.4*t)); s+=nappe*np.clip(t/1.5,0,1)*(t<PRISE/30)*0.10
# 1. l'accroche : deux impacts (QUI POSSÈDE, puis le nom)
ajouter(impact(1.2,46), 4, 0.6); ajouter(impact(1.8,38), 16, 0.9)
# 2. la plongée : souffle montant, coup à l'arrivée, petit tintement sur la fiche
ajouter(souffle(1.7), S2-6, 0.5); ajouter(coup(140,50,0.4), S2+46, 0.8); ajouter(accord((880,1318.5),0.7,6), S2+38, 0.05)
# 3. la révélation : souffle descendant puis impact sur le nom du clan
ajouter(souffle(1.1, False), S3-4, 0.35); ajouter(impact(1.9,36), S3+18, 0.95)
# 4. le siège : battement qui accélère et montée
ajouter(impact(1.3,44), S4+10, 0.8)
f=S4+22; pas=14.0
while f<PRISE-2: ajouter(coup(120,46,0.26), f, 0.5+0.4*(f-S4)/(PRISE-S4)); f+=pas; pas=max(3.2, pas*0.86)
m=(t>S4/30+0.6)&(t<PRISE/30); x=(t[m]-S4/30-0.6)/(PRISE/30-S4/30-0.6); s[m]+=np.sin(2*np.pi*np.cumsum(200+700*x**2)/SR)*x**2*0.10+rng.standard_normal(m.sum())*x**3*0.05
# la prise : impact clair et accord majeur
ajouter(impact(1.4,52), PRISE, 1.0); ajouter(accord((261.63,329.63,392,523.25,659.25),2.2,1.8), PRISE, 0.13)
# 5. la signature
ajouter(coup(120,48,0.4), S5, 0.8); ajouter(accord((220,277.18,329.63,440,554.37),2.8,1.5), S5, 0.13)
s[-int(SR*0.4):]*=np.linspace(1,0,int(SR*0.4)); s=np.tanh(s*1.1); s=s/np.max(np.abs(s))*0.89
w=wave.open('son1.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.repeat((s*32767).astype('<i2')[:,None],2,axis=1).tobytes()); w.close(); print('ok')
