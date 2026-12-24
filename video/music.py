# Original soundtrack, synthesised from scratch: 120 bpm, D major, every hit placed on a cut in the video.
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000;D=60;N=SR*D;rng=np.random.default_rng(4);B=.5
f=lambda m:440*2**((m-69)/12)
bus={k:np.zeros((N+SR*4,2)) for k in('dry','wet','pad','bass')}
def add(b,t,x,g=1,p=0):
    i=int(t*SR);x=np.asarray(x)*g
    if x.ndim==1:x=np.stack([x*np.sqrt(.5*(1-p)),x*np.sqrt(.5*(1+p))],1)*1.2
    e=min(len(x),len(bus[b])-i);bus[b][i:i+e]+=x[:e]
T=lambda d:np.arange(int(d*SR))/SR
filt=lambda x,lo=None,hi=None,o=2:sosfilt(butter(o,[lo,hi] if lo and hi else (lo or hi),btype='band' if lo and hi else('high' if lo else'low'),fs=SR,output='sos'),x,axis=0)
def mar(m,d=.9,b=1.):  # wooden mallet
    t=T(d);w=f(m);a=np.minimum(t/.002,1);return a*(np.sin(2*np.pi*w*t)*np.exp(-t*5.2)+.32*b*np.sin(2*np.pi*w*3.93*t)*np.exp(-t*17)+.13*b*np.sin(2*np.pi*w*9.2*t)*np.exp(-t*38)+.05*b*rng.normal(size=len(t))*np.exp(-t*160))
def bell(m,d=1.8):
    t=T(d);w=f(m);return np.minimum(t/.003,1)*(np.sin(2*np.pi*w*t+1.4*np.exp(-t*5)*np.sin(2*np.pi*w*2*t))*np.exp(-t*2.8))
def kick(g=1):
    t=T(.42);ph=2*np.pi*(48*t+(150-48)/34*(1-np.exp(-34*t)));return np.sin(ph)*np.exp(-t*8.5)*g+filt(rng.normal(size=len(t)),hi=3500)*np.exp(-t*260)*.3
def clap():
    t=T(.35);e=sum(np.exp(-np.maximum(t-o,0)*(70 if o<.02 else 19))*(t>=o) for o in(0,.011,.022));return filt(rng.normal(size=len(t)),900,6500)*e*.5
def hat(o=0):
    t=T(.25 if o else .08);return filt(rng.normal(size=len(t)),lo=7500)*np.exp(-t*(16 if o else 62))*.5
def thock(m=60,g=1):
    t=T(.16);return(np.sin(2*np.pi*f(m)*t*(1+.25*np.exp(-t*60)))*np.exp(-t*42)+filt(rng.normal(size=len(t)),700,4200)*np.exp(-t*120)*.45)*g
def whoosh(d=.7,up=True,hi=5200):
    t=T(d);x=rng.normal(size=(len(t),2));k=10;o=np.zeros_like(x);s=np.linspace(0,len(t),k+1).astype(int)
    q=np.linspace(0,1,k)**1.6;q=q if up else q[::-1]
    for i in range(k):
        y=filt(x,250+q[i]*900,700+q[i]*hi);w=np.interp(np.arange(len(t)),[s[max(0,i-1)],(s[i]+s[i+1])/2,s[min(k,i+2)]],[0,1,0]);o+=y*w[:,None]
    return o*(np.sin(np.pi*(t/d)**(1.7 if up else .6))**1.5)[:,None]
def boom():
    t=T(1.6);return np.sin(2*np.pi*(38*t+3.2*(1-np.exp(-t*22))))*np.exp(-t*3.1)
# chords, one per 2 s bar
CH=[[50,57,62,66,69,73],[47,54,62,66,69,74],[43,55,59,62,66,71],[45,57,61,64,69,71]]
def pad(ch,d,g):
    t=T(d+.7);x=np.zeros((len(t),2))
    for m in ch[1:]:
        for c,s in((-.07,0),(.06,1),(.0,.5)):
            w=f(m+c);y=sum(np.sin(2*np.pi*w*k*t+rng.random()*6)/k**1.7 for k in range(1,7));x[:,0]+=y*(1-s);x[:,1]+=y*s
    e=np.minimum(t/.5,1)*np.minimum((d+.7-t)/.7,1);return filt(x,hi=1500)*e[:,None]*g
mel={0:[78,None,76,74,None,71,74,76],1:[78,None,81,78,None,76,74,None],2:[74,None,71,74,None,78,76,74],3:[76,None,73,69,None,71,73,76]}
arp=[1,3,4,2,5,3,4,2]
for bar in range(30):
    t0=bar*2;c=CH[bar%4];dark=45<=t0+.99<55;sec=t0
    if sec>=56:break
    add('pad',t0,pad(c,2,.024 if t0<7 else .034 if not dark else .032))
    if sec>=6 and not dark:
        for k,(o,m,d)in enumerate([(0,c[0]-12,.8),(1.0,c[0]-12,.28),(1.25,c[0],.22),(1.5,c[0]-12,.4)]):
            t=T(d+.08);w=f(m+(12 if m<33 else 0));add('bass',t0+o,(np.sin(2*np.pi*w*t)+.6*np.sin(4*np.pi*w*t)+.34*np.sin(6*np.pi*w*t)+.16*np.sin(8*np.pi*w*t))*np.minimum(t/.006,1)*np.minimum((d+.08-t)/.08,1)*(.45+.55*np.exp(-t*5)),.13)
    if dark:
        t=T(2);w=f(c[0]);add('bass',t0,np.sin(2*np.pi*w*t)*np.minimum(t/.05,1)*np.minimum((2-t)/.2,1),.09)
    quiet=(17<=sec<20) or t0>=54
    for k in range(8):
        tt=t0+k*.25+(.016 if k%2 else 0)
        if t0<6:
            if k%2==0:add('wet',tt,mar(c[arp[k]]+12,.9,.6),.2,(-1)**k*.3)
        elif dark:
            if k in(0,3,6):add('wet',tt,bell(c[arp[k]]+12),.11,.4*(-1)**k)
        else:add('dry' if k%2 else'wet',tt,mar(c[arp[k]]+12,.6,.9),.2 if not quiet else .15,.45*(-1)**k)
    if (sec>=10 and not dark and not quiet and t0<54) and t0 not in(30,):
        for k,m in enumerate(mel[bar%4]):
            if m and (t0>=14):add('wet',t0+k*.25,bell(m,1.2),.125,.1);add('wet',t0+k*.25,mar(m,.8),.085,.1)
# drums
for i in range(int(56/B)):
    t=i*B;dark=45<=t<55
    if (8<=t<17 or 20.99<=t<27 or 28<=t<44.9) and not 30.5<=t<31:add('dry',t,kick(),.5)
    if (12<=t<17 or 23<=t<27 or 35<=t<44.9) and i%2==1:add('wet',t,clap(),.34)
    if (10<=t<17 or 21<=t<27 or 28<=t<44.9):add('dry',t+B/2,hat(1),.3,.2);[add('dry',t+q*.125,hat(),.13,-.3) for q in range(4)]
    if dark and i%2==0:add('dry',t,kick(),.2)
# picture sync
add('wet',.05,whoosh(.8),.2);add('dry',.62,thock(50),.5);add('wet',1.95,whoosh(.8,hi=3500),.13);add('wet',3.5,whoosh(.65),.22)
add('dry',4.05,boom(),.5);[add('wet',4.05+i*.03,bell(m,2.6),.1,p) for i,(m,p)in enumerate([(62,-.4),(69,.3),(74,-.1),(78,.4),(81,0)])]
add('wet',6.5,whoosh(.65),.26)
for i in range(150):
    u=rng.random()**.8;add('dry',7.55+u*2.5,thock(66+int(rng.integers(0,5))*2.4+u*8,.5+.5*rng.random()),.075,rng.uniform(-.8,.8))
t=T(2.4);add('wet',11.2,np.sin(2*np.pi*(260*t+190*t*t/2))*np.sin(np.pi*t/2.4)**1.2*.5+filt(rng.normal(size=len(t)),1500,6000)*np.sin(np.pi*t/2.4)*.12,.09)
for i in range(4):add('dry',14.25+i*.5,thock(74-i*4,1.2),.42);add('wet',14.25+i*.5,mar(86-i*3,.5),.13)
add('wet',16.6,whoosh(.75,hi=3800),.24);add('dry',17.5,thock(55),.5)
add('wet',18.0,whoosh(1.1,hi=2600),.17);add('wet',18.6,whoosh(1.8,True,3000),.18);add('dry',20.35,thock(48),.45)
t=T(1.7);add('wet',21.2,filt(rng.normal(size=len(t)),2200,7000)*np.sin(np.pi*t/1.7)*(.6+.4*np.sin(2*np.pi*9*t)),.07)
add('wet',22.9,whoosh(.9),.2)
for i,m in enumerate([74,76,78,81,85]):add('wet',24+i*.5,bell(m,1.5),.17,(i-2)*.25);add('dry',24+i*.5,thock(72+i*2),.28)
add('wet',26.7,whoosh(.9,False),.22)
t=T(3);add('wet',28,filt(rng.normal(size=(len(t),2)),lo=1200)*((t/3)**2.4)[:,None],.13);w=np.cumsum(180*2**(t/3*2))/SR;add('wet',28,np.sin(2*np.pi*w)*(t/3)**2.2,.06)
for i in range(4):add('dry',31+i,boom(),.62);add('dry',31+i,kick(),.5);add('wet',31+i,clap(),.3);[add('wet',31+i,bell(m,1.),.1) for m in CH[(i+3)%4][2:5]]
add('dry',35,boom(),.55);add('wet',35,bell(86,2.5),.1);add('wet',34.6,whoosh(.45),.2)
add('wet',38.5,whoosh(.6),.24)
for i in range(5):add('dry',39.35+i*.13,thock(62+i*3),.34,(i-2)*.3);add('wet',41.6+i*.25,whoosh(.28,hi=3000),.13,0);add('dry',41.85+i*.25,thock(57+i*2,1.2),.45,(i-2)*.3);add('wet',41.85+i*.25,mar([74,76,78,81,86][i],.8),.2,(i-2)*.3)
add('wet',44.5,whoosh(.6,False,2600),.26);add('dry',45,boom(),.4)
for tt in(45.08,45.19,45.31,45.42):
    t=T(.06);add('dry',tt,filt(np.sign(np.sin(2*np.pi*100*t))*np.exp(-t*30),600,5000),.09,.4)
t=T(9.8);hum=(np.sin(2*np.pi*50*t)+.4*np.sin(2*np.pi*100*t)+.5*filt(rng.normal(size=len(t)),hi=220))*np.minimum(t/.8,1)*np.minimum((9.8-t)/.6,1);add('dry',45.1,hum,.022)
add('wet',45.3,whoosh(.5),.14)
for i in range(52):
    if rng.random()<.86:add('dry',46+i*2.1/52+rng.uniform(-.006,.006),thock(79+int(rng.integers(0,4)),.6),.1,-.35)
for tt,m in((48.5,74),(49.5,76),(51,81),(52.3,86)):add('wet',tt,bell(m,1.2),.15,-.2)
add('dry',52.2,boom(),.8);add('dry',52.2,thock(43,1.5),.9);t=T(.9);add('wet',52.2,sum(np.sin(2*np.pi*w*t)*np.exp(-t*d) for w,d in((212,7),(371,9),(689,14),(1130,20)))*.5+filt(rng.normal(size=len(t)),hi=900)*np.exp(-t*9),.24);add('dry',52.53,thock(48),.3)
add('wet',54.4,whoosh(.62),.28);add('dry',55,boom(),.65)
for i,(m,p)in enumerate([(50,0),(57,-.3),(62,.3),(66,-.5),(69,.5),(74,-.2),(78,.2),(81,0)]):add('wet',55+i*.045,bell(m,4.6),.15,p);add('wet',55+i*.045,mar(m,2),.12,p)
add('pad',55,pad(CH[0],4,.045))
for i,m in enumerate([81,78,74,69,74]):add('wet',56.5+i*.25,mar(m,1),.12,.2)
# mix
side=np.ones(N+SR*4)
for i in range(112):
    t=i*B
    if 8<=t<17 or 21<=t<27 or 28<=t<44.9:k=int(t*SR);e=np.arange(int(.32*SR))/SR;side[k:k+len(e)]=np.minimum(side[k:k+len(e)],.45+.55*np.minimum(e/.28,1))
bus['pad']*=side[:,None];bus['bass']*=(.4+.6*side)[:,None]
n=int(1.9*SR);ir=rng.normal(size=(n,2))*np.exp(-np.arange(n)/SR*3.4)[:,None];ir=filt(ir,280,6500);ir/=np.sqrt((ir**2).sum(0))
send=bus['wet']*.9+bus['pad']*.35+bus['dry']*.07;rev=np.stack([fftconvolve(send[:,c],ir[:,c])[:len(send)] for c in(0,1)],1)
x=bus['dry']+bus['wet']*.8+bus['pad']+bus['bass']+rev*.42
x=filt(x,lo=28)[:N];x[-int(1.1*SR):]*=(np.linspace(1,0,int(1.1*SR))**1.5)[:,None]
x/=np.percentile(np.abs(x),99.95);x=np.tanh(x*.95);x*=.94/np.abs(x).max()
wavfile.write('raw.wav',SR,(x*32767).astype(np.int16));print('peak',np.abs(x).max())
