"""GLB -> the small JSON + WebP files the turntable page loads. python tools/web_model.py model.glb docs/generations/props/<prop>-gen<number>"""
import base64,io,json,struct,sys
import numpy as np
from PIL import Image
def node_matrix(n):
    if 'matrix' in n: return np.array(n['matrix'],float).reshape(4,4).T
    x,y,z,w=n.get('rotation',[0,0,0,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    M=np.eye(4); M[:3,:3]=R*np.array(n.get('scale',[1,1,1])); M[:3,3]=n.get('translation',[0,0,0]); return M
def convert(src,out):
    b=open(src,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+n]); blob=b[28+n:]
    def acc(i):
        a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        assert 'byteStride' not in v or v['byteStride']==k*np.dtype(t).itemsize
        return np.frombuffer(blob,t,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
    P,N,U,I=[],[],[],{}; base=0
    def walk(i,M):
        nonlocal base
        nd=g['nodes'][i]; M=M@node_matrix(nd)
        if 'mesh' in nd:
            for p in g['meshes'][nd['mesh']]['primitives']:
                A=p['attributes']; v=acc(A['POSITION']).astype(float); nr=acc(A['NORMAL']).astype(float); L=M[:3,:3]
                P.append(v@L.T+M[:3,3]); q=nr@np.linalg.inv(L); N.append(q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-9))
                U.append(acc(A['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in A else np.zeros((len(v),2))); I.setdefault(p['material'],[]).append(acc(p['indices']).ravel().astype(np.int64)+base); base+=len(v)
        for c in nd.get('children',[]): walk(c,M)
    for r in g['scenes'][g.get('scene',0)]['nodes']: walk(r,np.eye(4))
    P,N,U=map(np.concatenate,(P,N,U)); lo,hi=P.min(0),P.max(0); s=(hi-lo).max(); P=(P-(lo+hi)/2)/(s/2)
    U=U-np.floor(U.min()) if U.min()<0 else U
    print('uv range',U.min().round(3),U.max().round(3)); U=np.clip(U,0,1)
    idx=[];groups=[];st=0
    for m,l in I.items():
        l=np.concatenate(l); mt=g['materials'][m]; q=mt['pbrMetallicRoughness']; e={'start':st,'count':len(l)}
        if 'baseColorTexture' not in q: e|={'color':[round(c,4) for c in q.get('baseColorFactor',[1,1,1])[:3]],'metal':q.get('metallicFactor',1),'rough':q.get('roughnessFactor',1)}
        else: tex=mt
        groups.append(e); idx.append(l); st+=len(l)
    idx=np.concatenate(idx); wide=len(P)>65535; e64=lambda a:base64.b64encode(a.tobytes()).decode()
    d={'vertices':len(P),'triangles':len(idx)//3,'size':[round(float(x),4) for x in ((hi-lo)/s)],'position':e64(np.round(P*32767).astype('<i2')),'normal':e64(np.round(N*127).astype('i1')),'uv':e64(np.round(U*65535).astype('<u2')),'index':e64(idx.astype('<u4' if wide else '<u2')),'wide':wide,'groups':groups}
    open(out+'.json','w').write(json.dumps(d,separators=(',',':')))
    def image(t):
        v=g['bufferViews'][g['images'][g['textures'][t['index']]['source']]['bufferView']]; o=v.get('byteOffset',0); return Image.open(io.BytesIO(blob[o:o+v['byteLength']])).convert('RGB')
    for t,nm,ql in [(tex['pbrMetallicRoughness']['baseColorTexture'],'colour',86),(tex['normalTexture'],'normal',84),(tex['pbrMetallicRoughness']['metallicRoughnessTexture'],'orm',82)]:
        im=image(t); print(nm,im.size,end=' '); im.thumbnail((1024,1024),Image.LANCZOS); im.save(f'{out}-{nm}.webp',quality=ql,method=6)
    print({k:d[k] for k in ('vertices','triangles','size','wide')},len(groups),'groups')
if __name__=='__main__': convert(*sys.argv[1:3])
