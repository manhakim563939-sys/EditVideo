"""Swap the white bottle for Firea: LK-track the prop, warp the product photo onto it, keep Janna's fingers in front.

Run from the work folder that holds tmn/: tmn/firea.png is skits/firea.png, tmn/fr/%03d.jpg are the source frames from 40.2 s on.
No argument writes a contact sheet, any argument writes tmn/tail.mp4, which replaces the source picture from 40.2 s on."""
import cv2,numpy as np,sys
P=cv2.imread('tmn/firea.png',-1);ph,pw=P.shape[:2]
fr=lambda i:cv2.imread(f'tmn/fr/{i:03d}.jpg')
def A(p,q,w):                 # photo -> frame; p = cap end, q = base, w = width
    p,q=np.float32(p),np.float32(q);u=(q-p)/np.linalg.norm(q-p);n=np.float32([u[1],-u[0]])
    return cv2.getAffineTransform(np.float32([[pw/2,8],[pw/2,ph-10],[pw-8,ph/2]]),np.float32([p,q,(p+q)/2+n*w/2]))
def track(ref,M0,lo,hi,poly):  # chain similarity estimates away from the reference frame
    R={ref:np.vstack([M0,[0,0,1]])}
    for d in(1,-1):
        g0=cv2.cvtColor(fr(ref),6);T=np.eye(3);pl=np.float32(poly)
        for i in range(ref+d,(hi if d>0 else lo-1),d):
            g1=cv2.cvtColor(fr(i),6)
            m=np.zeros_like(g0);cv2.fillPoly(m,[np.int32(cv2.transform(pl[None],T[:2])[0])],255)
            p0=cv2.goodFeaturesToTrack(g0,250,.004,5,mask=m)
            p1,s,_=cv2.calcOpticalFlowPyrLK(g0,g1,p0,None,winSize=(25,25),maxLevel=4)
            pb,s2,_=cv2.calcOpticalFlowPyrLK(g1,g0,p1,None,winSize=(25,25),maxLevel=4)
            ok=(s[:,0]>0)&(s2[:,0]>0)&(np.linalg.norm((pb-p0)[:,0],axis=1)<.8)
            H,_=cv2.estimateAffinePartial2D(p0[ok],p1[ok],ransacReprojThreshold=1.5)
            T=np.vstack([H,[0,0,1]])@T;R[i]=T@R[ref];g0=g1
    return R
def put(f,M,front,gain,k0,top=0):    # front: hands in front of the bottle beyond this fraction of its length
    h,w=f.shape[:2];s=P.astype(np.float32);x=np.linspace(-1,1,pw)[None,:,None]
    s[...,:3]=np.clip(s[...,:3]*gain*(1-.16*np.clip(-x*k0,0,1)**2-.05*x*x),0,255)
    k=np.hypot(M[0,0],M[1,0]);s=cv2.GaussianBlur(s,(0,0),max(.3,.42/k))
    s[...,:3]*=s[...,3:]/255
    o=cv2.warpAffine(s,M[:2],(w,h),flags=cv2.INTER_AREA if k<1 else 1);a=o[...,3]/255
    if front is not None:
        c=cv2.cvtColor(f,cv2.COLOR_BGR2YCrCb).astype(np.float32);sk=cv2.GaussianBlur(np.clip((c[...,1]-CR[0])/CR[1],0,1)*(c[...,2]<128),(0,0),1)
        I=cv2.invertAffineTransform(M[:2]);Y,X=np.mgrid[:h,:w].astype(np.float32);v=(I[1,0]*X+I[1,1]*Y+I[1,2])/ph
        sk*=np.clip((v-front)/.04,0,1)*np.clip((c[...,0]-95)/25,0,1)
        if top:sk*=np.maximum(np.clip((.84-(I[0,0]*X+I[0,1]*Y+I[0,2])/pw)/.05,0,1),np.clip((v-.95)/.02,0,1))
        keep=1-sk;a=a*keep;o=o*keep[...,None]
    # soft contact shadow just outside the bottle
    sh=np.clip(cv2.GaussianBlur(a,(0,0),7)-a,0,1)*.35
    return np.clip(f*(1-a-sh*(1-a))[...,None]+o[...,:3],0,255).astype(np.uint8)
CR=(131.5,4)
K24=(585-200,1230-200)
a=lambda x,y:(x+K24[0],y+K24[1])
M1=A(a(60,216),a(373,203),117)
R1=track(24,M1,4,194,[a(66,180),a(180,155),a(360,150),a(370,250),a(180,262),a(66,248)])
KEY={8:(640,1145,81,196,361,206),16:(625,1255,90,194,385,183),24:(585,1230,61,214,371,204),32:(505,1200,52,188,367,188),40:(480,1125,47,188,360,207),
56:(515,1010,60,209,368,228),64:(480,990,104,188,412,216),72:(560,965,45,200,350,228),80:(540,955,72,186,380,215),96:(500,930,45,194,353,230),112:(430,1000,3,191,314,226),
128:(370,1095,27,193,333,222),144:(300,1210,58,194,350,221),160:(240,1360,45,195,337,187),176:(200,1465,41,211,332,192),192:(180,1500,63,231,351,208)}
E0=np.float32([[pw/2,8],[pw/2,ph-10]])
D={i:np.float32([[k[0]-200+k[2],k[1]-200+k[3]],[k[0]-200+k[4],k[1]-200+k[5]]])-cv2.transform(E0[None],R1[i][:2])[0] for i,k in KEY.items()}
I0=sorted(D)
for i in R1:
    e=cv2.transform(E0[None],R1[i][:2])[0]+np.float32([[np.interp(i,I0,[D[j][r][c] for j in I0]) for c in(0,1)] for r in(0,1)])
    u=(e[1]-e[0])/np.linalg.norm(e[1]-e[0]);up=np.float32([u[1],-u[0]])*np.interp(i,[8,12,24,32,152,160,170,192],[1,9,9,4,1,6,14,17])
    e=e+up-u*np.float32([[6],[0]])
    R1[i]=np.vstack([A(e[0],e[1],np.linalg.norm(e[1]-e[0])*np.interp(i,[32,40,152,165],[.40,.385,.385,.40])),[0,0,1]])
K216=(690-200,1570-200);b=lambda x,y:(x+K216[0],y+K216[1])
M2=A(b(312,206),b(48,228),108)
R2=track(216,M2,208,285,[b(0,170),b(330,150),b(330,330),b(280,390),b(0,390)])
def swap(i,f):
    if i in R1:return put(f,R1[i],.46 if i>=44 else None,1.06,1,i>=62)
    if i in R2:return put(f,R2[i],.58,1.12,-1)
    return f
if __name__=='__main__' and len(sys.argv)>1:
    import subprocess
    p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 50 -i - -c:v libx264 -preset veryfast -crf 8 -pix_fmt yuv420p tmn/tail.mp4'.split(),stdin=subprocess.PIPE)
    for i in range(285):p.stdin.write(swap(i,fr(i)).tobytes())
    p.stdin.close();p.wait()
elif __name__=='__main__':
    S=[]
    for i in(8,12,16,24,40,48,52,56,64,80,96,104,120,136,152,160,170,184,192,215,230,245,260,284):
        M=(R1 if i in R1 else R2)[i];c=M[:2]@[pw/2,ph/2,1];g=cv2.copyMakeBorder(swap(i,fr(i)),420,420,420,420,0)
        x,y=int(c[0])+220,int(c[1])+220;g=g[y:y+400,x:x+400].copy();cv2.putText(g,str(i),(4,30),0,1,(0,0,255),2);S.append(g)
    cv2.imwrite('tmn/thumbs/sw.jpg',np.vstack([np.hstack(S[i:i+6]) for i in range(0,24,6)]))
