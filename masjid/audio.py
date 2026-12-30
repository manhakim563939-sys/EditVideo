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
T=lambda d:np.arange(int(d*SR))/SR
def boom():t=T(.6);return np.sin(2*np.pi*np.cumsum(50+70*np.exp(-t*9))/SR)*np.exp(-t*6)
for t in(V+8.0,O+17.28):put(boom(),t,.5)
out=np.tanh(out*1.05)*.92;st=(np.clip(out,-1,1)*32767).astype(np.int16)
w=wave.open(sys.argv[2],"w");w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes())
