"""Bundle only validated compiled World v2 geometry, pigments and placements."""
from pathlib import Path
import os,json,base64,gzip,hashlib,subprocess,struct
import numpy as np
from build import ROOT,out,SRC
modules=Path(os.environ.get('PREVIEW_MODULES',ROOT.parent.parent/'astrally/build/preview/node_modules')).resolve()
assert json.loads((modules/'three/package.json').read_text())['version']=='0.187.0'
world=out/'world'
manifest=json.loads((world/'manifest.json').read_text())
assert manifest['revision']==json.loads((out/'simulate.json').read_text())['revision']
packed=bytearray()
info=[]
for name,p in manifest['prototypes'].items():
    v=np.asarray(p['vertices'],dtype='<f4')
    f=np.asarray(p['faces'],dtype='<u4')
    c=np.asarray(p['colors'])
    c=np.rint(255*np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)).astype('u1')
    chunks=[]
    for ch in manifest['chunks']:
        if ch['prototype']!=name:continue
        data=(world/ch['file']).read_bytes()
        assert hashlib.sha256(data).hexdigest()==ch['sha256']
        chunks.append(data)
    rows=b''.join(chunks)
    info.append([name.split('/')[0],len(v),f.size,len(rows)//32])
    packed+=v.tobytes()+f.tobytes()+rows+c.tobytes()
    packed+=b'\0'*(-len(packed)%4)
header=json.dumps(info,separators=(',',':')).encode()
header+=b' '*(-len(header)%4)
scene=gzip.compress(struct.pack('<I',len(header))+header+packed,compresslevel=6,mtime=0)
(ROOT.parent/'web/src/landscape/fuji-edo.world').write_bytes(scene)
def encoded(raw):return base64.b64encode(raw).decode()
js=subprocess.check_output([modules/'.bin/esbuild',ROOT/'view.js','--bundle','--minify','--target=es2022'],
                          env={**os.environ,'NODE_PATH':str(modules)})
html=(ROOT/'view.html').read_text()
assets=ROOT.parent/'web/src/landscape'
html=html.replace('ATAGO_NOTES',(assets/'atago.html').read_text()).replace('ATAGO_STYLES',(assets/'atago.css').read_text())
html=html.replace('BUILT_SCENE',encoded(scene)).replace('SOURCE_ART',encoded(SRC.read_bytes()))
html=html.replace('WORLD_HASH',manifest['revision'])
html=html.replace('THREE_LICENSE',(modules/'three/LICENSE').read_text()).replace('VIEW_SCRIPT',js.decode().replace('</script','<\\/script'))
(ROOT/'Fuji-Edo.html').write_text(html)
print(len(html),'characters',len(info),'meshes',sum(n for _,_,_,n in info),'instances')
