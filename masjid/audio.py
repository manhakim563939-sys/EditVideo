"""Bina trek audio: suara asal + suara penerangan + kesan bunyi. python3 audio.py <in.mp4> <out.wav>"""
import subprocess,sys,wave,numpy as np
SR=44100;D=62.5;O=16.7;V=10
def load(f,af):
    b=subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-af",af+f",aresample={SR}","-f","s16le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(b,np.int16).astype(np.float64)/32768
out=np.zeros(int(D*SR))
def put(x,t,g=1):
    i=int(t*SR);x=x[:len(out)-i];out[i:i+len(x)]+=g*x
def fade(x,d=.03):
    n=int(d*SR);x=x.copy();x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n);return x
ch="acompressor=threshold=-20dB:ratio=2.5,loudnorm=I=-15:TP=-1.5:LRA=9"
s=load(sys.argv[1],"highpass=f=70,"+ch);c=lambda a,b:s[int(a*SR):int(b*SR)]
put(fade(c(0,9.75)),0);put(fade(c(9.75,21.9)),9.75+O);put(fade(c(21.9,24.4),.3),38.6,.25)
for k,t in(("a",V),("b",38.9),("c",42.35),("d",50.15)):put(load(f"assets/{k}.mp3",ch),t)
r=np.random.default_rng(1);T=lambda d:np.arange(int(d*SR))/SR
def pop():t=T(.12);f=1000*np.exp(-t*9)+300;return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*38)
def whoosh():
    t=T(.45);n=np.convolve(r.normal(0,1,len(t)),np.ones(24)/24,"same");return n*np.sin(np.pi*t/.45)**2*2
def ding():t=T(1.4);return(np.sin(2*np.pi*1318*t)+.6*np.sin(2*np.pi*1976*t))*np.exp(-t*4)*.6
def tick():t=T(.03);return np.sin(2*np.pi*2400*t)*np.exp(-t*150)
def boom():t=T(.6);return np.sin(2*np.pi*np.cumsum(50+70*np.exp(-t*9))/SR)*np.exp(-t*6)
for t in(7.2,9.7,V+3.2,V+7.2,V+11.6,O+9.7,O+12.05,O+14.65,O+16.25,38.55,39.8,42.05,49.85):put(whoosh(),t-.1,.22)
for t in(.75,4.36,6.1,8.95,V+2.3,V+10,O+10.5,O+11.6,O+12.98,O+13.3,O+13.6,O+13.9,O+15.7,40.2,44.95,52.65,56.15):put(pop(),t,.22)
for t in(8.1,V+1.9,V+8.2,V+15.3,O+16.1,48.6,50.0):put(ding(),t,.13)
for t in(V+8.0,O+17.28):put(boom(),t,.5)
for a,b,n in((V+3.8,V+6.2,34),(V+12.7,V+15.2,34),(O+14.85,O+15.9,14)):
    for t in np.linspace(a,b,n):put(tick(),t,.09)
out=np.tanh(out*1.05)*.92;st=(np.clip(out,-1,1)*32767).astype(np.int16)
w=wave.open(sys.argv[2],"w");w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes())
