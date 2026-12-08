import numpy as np, json, struct, pickle, base64
merged,report,meta=pickle.load(open('mesh.pkl','rb'))
PIV=np.array(meta['PIV']); BX,BY=meta['BX'],meta['BY']
# name: (sRGB per colourway [white, mint, graphite], metallic, roughness, emissive sRGB)
M={'body':(['#EEE9DD','#B5DAC6','#43474B'],0,0.62,None),
   'liner':(['#D6D2C8','#98BFAC','#303337'],0,0.75,None),
   'tip':(['#E8E5DD','#CDE4D8','#2B2D30'],0,0.82,None),
   'chrome':(['#C9CBCE']*3,1,0.26,None),
   'gold':(['#E6C177']*3,1,0.30,None),
   'mesh':(['#8D9196','#7F8B88','#6F7378'],1,0.42,None),
   'dark':(['#17181A']*3,0,0.55,None),
   'mark':(['#8E8A80','#52776A','#A9ADB2'],0,0.6,None),
   'led':(['#7FA8FF']*3,0,0.3,'#4C7DFF')}
rgb=lambda h:[int(h[i:i+2],16)/255 for i in (1,3,5)]
lin=lambda c:[(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4) for v in c]
NAMES=['white','mint-green','dark-gray']
NODEPOS={'base':np.zeros(3),'lid':PIV,'budR':np.array([BX,BY,0]),'budL':np.array([-BX,BY,0])}
def local(node,P): return P-PIV if node=='lid' else P

def glb(path,default,variants):
    bin_=bytearray(); views=[]; acc=[]
    def put(arr,ctype,typ,target=None,minmax=False,norm=False):
        while len(bin_)%4: bin_.append(0)
        b=arr.tobytes(); v={'buffer':0,'byteOffset':len(bin_),'byteLength':len(b)}
        if target: v['target']=target
        if arr.ndim==2 and arr.dtype==np.uint8: v['byteStride']=4
        views.append(v); bin_.extend(b)
        a={'bufferView':len(views)-1,'componentType':ctype,'count':len(arr),'type':typ}
        if norm:a['normalized']=True
        if minmax:
            a['min']=np.atleast_1d(arr.min(0)).astype(float).tolist(); a['max']=np.atleast_1d(arr.max(0)).astype(float).tolist()
        acc.append(a); return len(acc)-1
    mats=[]; idx={}
    for name,(cols,met,rough,em) in M.items():
        for ci in range(3):
            if name in('chrome','gold','dark','led') and ci: idx[name,ci]=idx[name,0]; continue
            m={'name':f'{name}_{NAMES[ci]}' if name not in('chrome','gold','dark','led') else name,
               'pbrMetallicRoughness':{'baseColorFactor':lin(rgb(cols[ci]))+[1],'metallicFactor':met,'roughnessFactor':rough}}
            if em:m['emissiveFactor']=lin(rgb(em))
            if name=='mesh':m['doubleSided']=True
            idx[name,ci]=len(mats); mats.append(m)
    meshes=[]
    nodename={'base':'Case_Base','lid':'Case_Lid','budL':'Earbud_Left','budR':'Earbud_Right'}
    for node,d in merged.items():
        prims=[]
        for mat,(P,N,F,a) in d.items():
            P2=(local(node,P)*0.001).astype('<f4')
            col=np.full((len(P),4),255,np.uint8); col[:,:3]=np.round((a**2.2)*255)[:,None]
            pr={'attributes':{'POSITION':put(P2,5126,'VEC3',34962,True),'NORMAL':put(N.astype('<f4'),5126,'VEC3',34962),
                'COLOR_0':put(col,5121,'VEC4',34962,norm=True)},'indices':put(F.astype('<u4').ravel(),5125,'SCALAR',34963),'material':idx[mat,default]}
            if variants:
                by={}
                for ci in range(3): by.setdefault(idx[mat,ci],[]).append(ci)
                pr['extensions']={'KHR_materials_variants':{'mappings':[{'material':k,'variants':v} for k,v in by.items()]}}
            prims.append(pr)
        meshes.append({'name':nodename[node],'primitives':prims})
    order=list(merged.keys()); nodes=[]
    for i,node in enumerate(order):
        pos=PIV if node=='lid' else NODEPOS[node]
        nodes.append({'name':nodename[node],'mesh':i,'translation':(pos*0.001).tolist()})
    nodes.append({'name':'Earbuds_Product','children':list(range(len(order)))})
    anims=[]
    def anim(name,tracks):
        s=[];c=[]
        for node,path_,times,vals in tracks:
            t=put(np.array(times,'<f4'),5126,'SCALAR',minmax=True)
            v=put(np.array(vals,'<f4'),5126,'VEC4' if path_=='rotation' else 'VEC3')
            s.append({'input':t,'output':v,'interpolation':'LINEAR'})
            c.append({'sampler':len(s)-1,'target':{'node':order.index(node),'path':path_}})
        anims.append({'name':name,'samplers':s,'channels':c})
    ease=lambda u:u*u*(3-2*u)
    def lidtrack(t0,t1):
        ts=[0]+list(np.linspace(t0,t1,13)) if t0>0 else list(np.linspace(t0,t1,13))
        q=[]
        for t in ts:
            a=-np.radians(112)*ease(np.clip((t-t0)/(t1-t0),0,1)); q.append([np.sin(a/2),0,0,np.cos(a/2)])
        return ('lid','rotation',ts,q)
    def budtrack(node,side,t0):
        home=NODEPOS[node]; ts=[0]; ps=[home*0.001]
        for u in np.linspace(0,1,17):
            up=ease(min(u/0.55,1)); out=ease(max((u-0.55)/0.45,0))
            p=home+np.array([side*24*out,30*up-14*out,24*out]); 
            if t0+u*1.2>ts[-1]: ts.append(t0+u*1.2); ps.append(p*0.001)
        return (node,'translation',ts,ps)
    anim('Lid_Open',[lidtrack(0,1.0)])
    anim('Open_And_Remove_Earbuds',[lidtrack(0,1.0),budtrack('budL',-1,0.9),budtrack('budR',1,1.2)])
    g={'asset':{'version':'2.0','generator':'earbud build script'},'scene':0,'scenes':[{'nodes':[len(order)]}],'nodes':nodes,'meshes':meshes,
       'materials':mats,'accessors':acc,'bufferViews':views,'animations':anims,'buffers':[{'byteLength':len(bin_)}]}
    if variants:
        g['extensionsUsed']=['KHR_materials_variants']
        g['extensions']={'KHR_materials_variants':{'variants':[{'name':n} for n in NAMES]}}
    else:  # drop unused colourway materials
        used=sorted({p['material'] for m in meshes for p in m['primitives']})
        for m in meshes:
            for p in m['primitives']: p['material']=used.index(p['material'])
        g['materials']=[mats[i] for i in used]
    while len(bin_)%4: bin_.append(0)
    g['buffers'][0]['byteLength']=len(bin_)
    j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    with open(path,'wb') as f:
        f.write(struct.pack('<III',0x46546C67,2,28+len(j)+len(bin_)))
        f.write(struct.pack('<II',len(j),0x4E4F534A)+j); f.write(struct.pack('<II',len(bin_),0x004E4942)+bytes(bin_))
glb('../models/earbuds_all_colors.glb',0,True)
for i,n in enumerate(NAMES): glb(f'../models/earbuds_{n}.glb',i,False)

# compact data for the viewer
data={'meta':meta,'mats':{k:{'c':v[0],'m':v[1],'r':v[2],'e':v[3]} for k,v in M.items()},'parts':[]}
b64=lambda a:base64.b64encode(a.tobytes()).decode()
for node,d in merged.items():
    for mat,(P,N,F,a) in d.items():
        assert len(P)<65536,(node,mat,len(P))
        data['parts'].append({'node':node,'mat':mat,'p':b64(np.round(local(node,P)*500).astype('<i2')),
          'n':b64(np.round(np.c_[N*127,a*127]).astype(np.int8)),'i':b64(F.astype('<u2'))})
blob=json.dumps(data,separators=(',',':'))
open('../public/js/model-data.js','w').write('window.OVAE_DATA='+blob+';\n')
open('../extras/viewer.html','w').write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}[hidden]{display:none!important}</style>\n'+open('viewer.template.html').read().replace('/*DATA*/null',blob))
