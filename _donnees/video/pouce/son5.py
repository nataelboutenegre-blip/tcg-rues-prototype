# Bande-son synthétique de « Pouce » (17,5 s) : clavier, appuis, transitions, un seul accent sur la prise. Claude ne peut pas l'écouter.
import numpy as np, wave
SR=44100; D=17.5; N=int(SR*D); t=np.arange(N)/SR; s=np.zeros(N); rng=np.random.default_rng(11)
def ajouter(sig, f, gain=1.0):
    i=int(f/30*SR); n=min(len(sig), N-i)
    if n>0: s[i:i+n]+=sig[:n]*gain
def touche():   # frappe de clavier : clic court et sec
    x=np.arange(int(SR*0.045))/SR; return (rng.standard_normal(len(x))*np.exp(-x*160)+np.sin(2*np.pi*(1500+rng.random()*500)*x)*np.exp(-x*110)*0.6)
def appui():    # appui du pouce : petit « toc » feutré
    x=np.arange(int(SR*0.16))/SR; return np.sin(2*np.pi*np.cumsum(90+260*np.exp(-x*40))/SR)*np.exp(-x*28)+rng.standard_normal(len(x))*np.exp(-x*120)*0.25
def souffle(duree=0.45):
    n=int(SR*duree); x=np.arange(n)/n; b=np.convolve(rng.standard_normal(n), np.ones(30)/30, 'same'); return b*np.sin(np.pi*x)**2*3
def coup(f0=120, f1=46, duree=0.36):
    x=np.arange(int(SR*duree))/SR; return np.sin(2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-x*18))/SR)*np.exp(-x*9)
def impact(duree=1.5, f=48):
    x=np.arange(int(SR*duree))/SR; return np.sin(2*np.pi*f*x)*np.exp(-x*2.4)+rng.standard_normal(len(x))*np.exp(-x*14)*0.5
def accord(notes, duree=2.4, amorti=1.6):
    x=np.arange(int(SR*duree))/SR; return sum(np.sin(2*np.pi*f*x) for f in notes)*np.exp(-x*amorti)*(1-np.exp(-x*400))
# nappe très discrète sous tout le film, qui monte pendant le siège
s+=(np.sin(2*np.pi*55*t)+0.5*np.sin(2*np.pi*82.5*t))*0.035*np.clip(t/1.0,0,1)*(t<15.0)
m=(t>9.2)&(t<13.1); x=(t[m]-9.2)/3.9; s[m]+=np.sin(2*np.pi*np.cumsum(160+380*x**2)/SR)*x**2*0.07
ajouter(souffle(0.5), 0, 0.25)
for i in range(10): ajouter(touche(), 16+i*5, 0.32)
for f in (80,176,216,262,318): ajouter(appui(), f, 0.7)
for f in (86,190,272,376): ajouter(souffle(), f-4, 0.28)
ajouter(coup(100,50,0.3), 276, 0.5); ajouter(coup(100,50,0.3), 322, 0.6)     # l'ellipse, la jauge pleine
ajouter(impact(1.5,52), 394, 0.95); ajouter(accord((261.63,329.63,392,523.25,659.25),2.2,1.8), 394, 0.13)   # la prise
ajouter(coup(120,48,0.4), 456, 0.8); ajouter(accord((220,277.18,329.63,440,554.37),2.6,1.5), 456, 0.12)       # la signature
s[-int(SR*0.4):]*=np.linspace(1,0,int(SR*0.4)); s=np.tanh(s*1.1); s=s/np.max(np.abs(s))*0.89
w=wave.open('son5.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.repeat((s*32767).astype('<i2')[:,None],2,axis=1).tobytes()); w.close(); print('ok')
