// Every texture in the video is drawn here in code. No AI output, no downloaded images.
import * as THREE from 'three';
export const SIDE=.66,CAP=[[.18,.83],[.52,.83]],CR=.155;
const lat=(()=>{let s=5;return Float32Array.from({length:65536},()=>(s=s*16807%2147483647)/2147483647)})();
const H=(a,b)=>lat[(a+b*157)&65535];
const vn=(x,y,px)=>{const xi=Math.floor(x),yi=Math.floor(y),fx=x-xi,fy=y-yi,u=fx*fx*(3-2*fx),v=fy*fy*(3-2*fy),a=((xi%px)+px)%px,b=(a+1)%px;return(H(a,yi)*(1-u)+H(b,yi)*u)*(1-v)+(H(a,yi+1)*(1-u)+H(b,yi+1)*u)*v};
export const fbm=(x,y,p,o=4)=>{let s=0,a=.5,n=0;for(let i=0;i<o;i++){s+=vn(x*p,y*p+i*23,p)*a;n+=a;a*=.52;p*=2}return s/n};
export const sm=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*(3-2*x)},mix=(a,b,t)=>a+(b-a)*t;
const cv=(n,m=n)=>{const c=document.createElement('canvas');c.width=n;c.height=m;return c};
export const tex=(c,srgb)=>{const t=new THREE.CanvasTexture(c);t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=16;return t};
/* shade(u,v) -> {c:[r,g,b],m,r,h,ao}; returns the five maps */
export const bake=(N,shade,wrapV=SIDE,k=N/90)=>{const im={};for(const n of['base','metal','rough','normal','ao'])im[n]=new ImageData(N,N);const h=new Float32Array(N*N);
 const put=(n,i,r,g,b)=>{const d=im[n].data;d[i*4]=r;d[i*4+1]=g;d[i*4+2]=b;d[i*4+3]=255};
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x,s=shade((x+.5)/N,(y+.5)/N);put('base',i,...s.c);put('metal',i,s.m*255,s.m*255,s.m*255);const r=Math.min(1,Math.max(.04,s.r))*255;put('rough',i,r,r,r);const a=Math.max(0,s.ao)*255;put('ao',i,a,a,a);h[i]=s.h}
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){const w=y<wrapV*N,xr=w?(x+1)%N:Math.min(N-1,x+1),xl=w?(x+N-1)%N:Math.max(0,x-1),yu=Math.max(0,y-1),yd=Math.min(N-1,y+1);let nx=-(h[y*N+xr]-h[y*N+xl])*k,ny=(h[yd*N+x]-h[yu*N+x])*k;if(Math.abs(y-wrapV*N)<2)nx=ny=0;const l=Math.hypot(nx,ny,1);put('normal',y*N+x,(nx/l*.5+.5)*255,(ny/l*.5+.5)*255,(1/l*.5+.5)*255)}
 const o={canvas:{}};for(const n in im){const c=cv(N);c.getContext('2d').putImageData(im[n],0,0);o.canvas[n]=c;o[n]=tex(c,n==='base')}return o};
const capAt=(u,v)=>{for(const c of CAP){const d=Math.hypot(u-c[0],v-c[1])/CR;if(d<1.08)return{d,x:(u-c[0])/CR,y:(v-c[1])/CR}}return null};
export const barrelMaps=N=>{const l=cv(N),x=l.getContext('2d');x.font=`800 ${N*.112}px Gabarito`;x.textAlign='center';x.textBaseline='middle';x.fillStyle='#fff';for(const c of[.25,.75])x.fillText('EVERCLAY',N*c,N*SIDE*.505,N*.42);const ld=x.getImageData(0,0,N,N).data;
 return bake(N,(u,v)=>{const cap=v>SIDE?capAt(u,v):null;if(v>SIDE&&!cap)return{c:[58,36,44],m:0,r:.6,h:.5,ao:1};
  const vv=v/SIDE,rib=cap?0:Math.max(sm(.055,0,Math.abs(vv-.33)),sm(.055,0,Math.abs(vv-.67))),ends=cap?sm(.72,1,cap.d):Math.max(sm(.09,0,vv),sm(.9,1,vv));
  const wx=(fbm(u,v+5,6,3)-.5)*.09,wy=(fbm(u+.31,v+9,6,3)-.5)*.09,a=fbm(u+wx+2,v+wy,7,5),b=fbm(u,v*1.2+3,30,3),drip=cap?0:fbm(u,v*.18+7,34,2)*Math.max(sm(.33,.36,vv)*sm(.52,.36,vv),sm(.67,.7,vv)*sm(.86,.7,vv),sm(.0,.02,vv)*sm(.2,.03,vv));
  const stripe=!cap&&vv>.39&&vv<.61;let f=a*.86+b*.16+rib*.075+ends*.17+drip*.16-(stripe?.13:0)-(cap?-.02:0);
  const rust=sm(.612,.645,f),steel=cap?1-rust:sm(.588,.6,f)*(1-rust),paint=1-Math.max(rust,steel),t=ld[(Math.floor(v*N)*N+Math.floor(u*N))*4+3]/255;
  const g=fbm(u,v,60,2),fine=fbm(u,v*1.3,150,2),dirt=1-.28*sm(.45,.8,a)-.12*g,P=stripe?[mix(240,34,t),mix(236,54,t),mix(230,206,t)]:[31,54,210],S=[188,190,196],K=[mix(58,158,b*.55+fine*.5),mix(26,78,b*b*.9+fine*.35),mix(16,34,fine)];
  let c=[0,1,2].map(i=>(P[i]*paint+S[i]*steel)*dirt+K[i]*rust);
  const scratch=sm(.985,1,vn(u*40+v*9,v*260,40))*paint;c=c.map((q,i)=>mix(q,S[i]*.8,scratch*.7));
  const dent=cap||(vv>.27&&vv<.39)||(vv>.61&&vv<.73)?0:sm(.57,.74,fbm(u+.5,v*1.15+13,8,2))*sm(.0,.05,Math.min(Math.abs(vv-.27),Math.abs(vv-.39),Math.abs(vv-.61),Math.abs(vv-.73)))*sm(0,.1,vv)*sm(1,.9,vv),bung=cap&&CAP[0][0]>u-.2&&u<.36?Math.max(sm(.13,.1,Math.hypot(cap.x-.52,cap.y-.1)),sm(.09,.07,Math.hypot(cap.x+.55,cap.y+.2))):0;
  let ao=cap?1-.55*sm(.8,.93,cap.d)*sm(1.02,.95,cap.d):1-.42*Math.max(sm(.05,0,vv),sm(.95,1,vv))-.3*Math.max(...[.33,.67].map(q=>sm(.026,0,Math.abs(Math.abs(vv-q)-.052))));ao-=.12*rust*b;
  return{c,m:Math.max(steel,scratch*.6)*.98,r:paint*(.3+.22*g+.12*a)+steel*(.34+.2*b)+rust*(.82+.16*b),h:.5+paint*.034+rust*((b-.4)*.12+(fine-.5)*.09)-dent*1.5+bung*.12-scratch*.02+(g-.5)*.004,ao}})};
export const potMaps=N=>bake(N,(u,v)=>{const vv=v/SIDE,a=fbm(u,v,8,4),b=fbm(u,v,40,2),edge=.36+.13*(fbm(u,3,7,3)-.5)*2+.07*Math.sin(u*Math.PI*2*5)*fbm(u,8,5,2),gl=v>SIDE?0:sm(edge+.012,edge-.012,vv),ring=Math.sin(vv*260)*.5+.5;
 const T=[196+a*26,104+a*24,72+a*16].map(q=>q*(.86+.2*b)),G=[24+a*28,48+a*46,176+a*60];return{c:[0,1,2].map(i=>mix(T[i],G[i],gl)),m:0,r:mix(.86,.09+.1*b,gl),h:.5+gl*.03+(1-gl)*(ring*.008+b*.012),ao:1-.3*sm(.93,1,vv)}});
export const coneMaps=N=>bake(N,(u,v)=>{const vv=v/SIDE,a=fbm(u,v,9,4),b=fbm(u,v,50,2),w=v<SIDE&&((vv>.3&&vv<.48)||(vv>.62&&vv<.74)),d=1-.4*sm(.5,.75,a)*sm(.2,1,vv);return{c:(w?[236,234,228]:[238,84,26]).map(q=>q*d*(.94+.1*b)),m:0,r:w?.28+.2*a:.5+.25*a,h:.5+(w?.02:0)+b*.006,ao:1-.35*sm(.94,1,vv)}});
export const gasMaps=N=>bake(N,(u,v)=>{const cap=v>SIDE,vv=v/SIDE,a=fbm(u,v,7,5),b=fbm(u,v,36,3),f=a*.9+b*.14+(cap?.08:.16*sm(.84,1,vv)+.1*sm(.06,0,vv)),st=sm(.6,.615,f)*(1-sm(.635,.66,f)),ru=sm(.635,.66,f),p=1-Math.max(st,ru),band=!cap&&vv>.5&&vv<.56;const P=band?[245,240,232]:[214,38,40];return{c:[0,1,2].map(i=>P[i]*p*(.9+.14*a)+[190,192,198][i]*st+[108+b*50,52+b*26,26][i]*ru),m:st,r:p*(.26+.2*b)+st*.3+ru*.9,h:.5+p*.015+ru*(b-.4)*.05,ao:1-.3*sm(.95,1,vv)}});
export const woodMaps=N=>bake(N,(u,v)=>{const w=(fbm(u*.25+3,v,6,3)-.5)*.5,g=fbm(u*.12,v*3+w,24,4),l=Math.sin((v*26+w*9+fbm(u*.3,v*2,8,2)*3)*6.28)*.5+.5,b=fbm(u,v,60,2),k=sm(.05,.012,Math.hypot((u-.3)*.5,(v-.42)))+sm(.04,.01,Math.hypot((u-.76)*.5,v-.7)),t=.72*g+.28*l;return{c:[mix(118,186,t)-k*60,mix(76,134,t)-k*46,mix(44,84,t)-k*28].map(q=>q*(.9+.14*b)),m:0,r:.62+.25*g,h:.5+g*.06+l*.03-k*.03,ao:1}},1.1);
export const floorMaps=N=>bake(N,(u,v)=>{const a=fbm(u,v,4,5),b=fbm(u,v,50,3),w=sm(.52,.64,a),cr=sm(.012,.0,Math.abs(fbm(u,v+4,5,4)-.5))*sm(.4,.6,fbm(u,v+9,3,2)),g=92+a*54+b*26;return{c:[g*1.02,g*.95,g*.95].map(q=>q*(1-.45*w)*(1-.5*cr)),m:0,r:mix(.82+.12*b,.16+.1*b,w),h:.5+b*.02*(1-w)-cr*.05,ao:1}},1.1);
export const wallMaps=N=>bake(N,(u,v)=>{const a=fbm(u,v,5,5),b=fbm(u,v,60,2),bx=(u*8+(Math.floor(v*16)%2)*.5)%1,by=(v*16)%1,mo=Math.max(sm(.035,.0,Math.min(bx,1-bx)),sm(.07,0,Math.min(by,1-by))),id=H(Math.floor(u*8+(Math.floor(v*16)%2)*.5)%8,Math.floor(v*16)),t=.75+.3*id;return{c:[mix(120*t+a*30,86,mo),mix(70*t+a*22,66,mo),mix(66*t+a*20,66,mo)].map(q=>q*(.75+.35*a)),m:0,r:.85+.1*b,h:.5-mo*.09+b*.03+id*.03,ao:1-mo*.4}},1.1);
export const checker=N=>{const c=cv(N),x=c.getContext('2d'),q=24,s=N/q;for(let a=0;a<q;a++)for(let b=0;b<q;b++){x.fillStyle=(a+b)%2?`hsl(${228+a*7.4} 82% ${70-b*1.1}%)`:'#fff';x.fillRect(a*s,b*s,s+1,s+1)}return tex(c,1)};
