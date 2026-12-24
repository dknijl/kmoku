"""Cross-check compiled placements against source anchors and package the active revision."""
import json, hashlib, zipfile, struct
from pathlib import Path
from atago import DATA, PLAIN, terrain
from hill import crest
import numpy as np
from west import WEST,ground,WEST_EYE
from west_survey import SUMMIT,sight

root=Path(__file__).resolve().parent
out=root/'build'
compiled=out/'world'
world=json.loads((compiled/'manifest.json').read_text())
recipe=json.loads((out/'world.json').read_text())
revision=world['revision']
assert revision==json.loads((out/'simulate.json').read_text())['revision']
assert revision in (root/'Fuji-Edo.html').read_text()
assert not any(name.startswith(('bridge-', 'pagoda', 'keep','canal')) for name in recipe['generators'])
assert recipe==world['recipe']
assert abs(crest(0,0)-terrain(0))<.01
assert abs(max(crest(0,-60),PLAIN)-terrain(60))<.5
assert abs(crest(0,-27)-terrain(27))<.01
report={'revision':revision,'placements':{}}
for name,entry in [('makino','4-330'),('katagiri','4-329'),('matsudaira','4-328'),('hama-goten','4-073'),('tsukiji-honganji','2-243')]:
    e,n,label,kind=DATA['places'][entry]
    chunks=[c for c in world['chunks'] if c['prototype']==name+'/shape']
    assert len(chunks)==1 and chunks[0]['count']==1
    raw=(compiled/chunks[0]['file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==chunks[0]['sha256']
    x,y,z=struct.unpack_from('<fff',raw)
    assert x==n and y==-e and abs(z-PLAIN)<.001
    report['placements'][name]=dict(key=entry,east_m=-y,north_m=x,source_label=label)
    print(name,entry, -y,x)
# Verify the finished scene rather than only the survey inputs.
assert not set(recipe['generators']).intersection({'fuji','lake','old-pine','morning-sun','villa','pavilion'})
assert not any(k.startswith(('sail-','hull-','ripples-')) for k in recipe['generators'])
for name,entry in [('tentokuji','4-129'),('residence-4-154','4-154'),('residence-4-138','4-138')]:
    w,n,label,kind=WEST['places'][entry]
    chunk,=[c for c in world['chunks'] if c['prototype']==name+'/shape']
    x,y,z=struct.unpack_from('<fff',(compiled/chunk['file']).read_bytes())
    assert (x,y)==(n,w) and abs(z-ground(n,w))<.001
    report['placements'][name]=dict(key=entry,west_m=y,north_m=x,source_label=label)

def horizon(name):
    key=name+'/shape'
    chunk,=[c for c in world['chunks'] if c['prototype']==key]
    pos=struct.unpack_from('<fff',(compiled/chunk['file']).read_bytes())
    tops=np.array(world['prototypes'][key]['vertices'])[::3]+pos-np.array(WEST_EYE)
    x,y,z=tops.T
    return np.degrees(np.arctan2(x,y)),np.degrees(np.arctan2(z,np.hypot(x,y)))

yaw,distance,angle=sight(*SUMMIT)
assert 250.2<yaw+270<250.4 and 98500<distance<98700 and 1.72<angle<1.75
profile=[]
for i in range(4):
    az,alt=horizon('western-ridge-'+str(i))
    profile.append(float(np.interp(yaw,az,alt)))
assert abs(profile[-1]-angle)<.05 and .44<profile[-1]-max(profile[:-1])<.58
report['fuji']=dict(bearing_deg=yaw+270,distance_m=distance,elevation_deg=angle,rendered_bands_deg=profile)
print(report['fuji'])
archive=out/'Fuji-Edo-world.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(out/'world.json','world.json')
    for spec in recipe['generators'].values():
        asset=spec['source']
        path=asset['file']
        assert hashlib.sha256((out/path).read_bytes()).hexdigest()==asset['sha256']
        z.write(out/path,path)
    for f in ('README.md','atago.json','west.json','survey.py','west_survey.py'):
        z.write(root/f,'sources/'+f)
    z.write(root.parent/'web/src/landscape/atago.html','sources/atago.html')
    z.writestr('sources/check.json',json.dumps(report,ensure_ascii=False,indent=2))
with zipfile.ZipFile(archive) as z:
    assert not z.testzip()
print(revision,len(recipe['generators']),'verified')
