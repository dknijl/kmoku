"""Extract source points and shoreline in metres east and north of the Atago lookout."""
import csv, json, hashlib, math, struct, sys
from pathlib import Path
from zipfile import ZipFile
import numpy as np

origin=(139.74864721298218,35.66481027168203) # centre of GSI tile sample (59,40)
scales=(111320*math.cos(math.radians(origin[1])),110960)

def local(pts):
    return ((np.array(pts)-origin)*scales).round().astype(int)

def shapes(file,west=False):
    # WGS84 Arc/Polygon parts (ESRI Shapefile). Each region is one exterior
    # or interior ring. Preserve part boundaries when clipping the coastline.
    with ZipFile(file) as z:
        d=z.read(next(f for f in z.namelist() if f.endswith('.shp')))
    pos=100
    while pos<len(d):
        n=struct.unpack_from('>i',d,pos+4)[0]*2
        pos+=8
        part=memoryview(d)[pos:pos+n]
        pos+=n
        if n==4 and not any(part):continue
        kind,x1,y1,x2,y2,m,k=struct.unpack_from('<i4d2i',part)
        assert kind in [3,5,13,15]
        if x2<(139.734 if west else 139.747) or x1>139.779 or y1>35.681 or y2<35.650:continue
        idx=struct.unpack_from('<'+'i'*m,part,44)+(k,)
        coords=np.frombuffer(part,'<f8',2*k,44+4*m).reshape(-1,2)
        for i,j in zip(idx,idx[1:]):
            a=local(coords[i:j])
            if file.name=='machiya.zip':
                if west:
                    if min(a[:,0])<0 and max(a[:,0])>-1200 and min(abs(a[:,1]))<1100:yield a.tolist()
                elif max(a[:,0])>0 and min(a[:,0])<2650 and min(abs(a[:,1]))<1700:yield a.tolist()
            else:
                valid=(a[:,0]>-80)&(a[:,0]<2650)&(abs(a[:,1])<1750)
                for start,end in np.diff(np.r_[0,valid,0]).nonzero()[0].reshape(-1,2):
                    if end-start>=2:yield a[start:end].tolist()

if __name__=='__main__':
    folder=Path(sys.argv[1])
    geo={}
    geo['origin']=origin
    geo['credits']='ROIS-DS人文学オープンデータ共同利用センター 江戸マップ地名データセット・「江戸切絵図」町家領域データセット・江戸末期海岸線／水域データセット CC BY 4.0（抽出・座標変換）／国土地理院 標高タイル DEM5A（抜粋・加工）'
    geo['source_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (folder/s for s in ['dem.txt','coast.zip','machiya.zip','edo.csv','map.jpg','woodcut.jpg'])}
    places={}
    for row in csv.DictReader((folder/'edo.csv').open()):
        if not row['longitude']:continue
        e,n=local([float(row['longitude']),float(row['latitude'])]).tolist()
        if -130<=e<=2550 and abs(n)<=1460 and row['ne_class'] in ('屋敷地','寺社','施設','地名'):
            places[row['entry_id']]=[e,n,row['body'],row['ne_class']]
    geo['places']=places
    geo['coast']=list(shapes(folder/'coast.zip'))
    geo['machiya']=list(shapes(folder/'machiya.zip'))
    dem=np.genfromtxt(folder/'dem.txt',delimiter=',')
    geo['east_profile_m']=[round(float(np.nanmedian(dem[38:43,i])),2) for i in range(59,129)]
    geo['step_m']=round(scales[0]*360/2**23,6)
    Path(__file__).with_name('atago.json').write_text(json.dumps(geo,ensure_ascii=False,separators=(',',':'))+'\n')
    print({k:len(v) for k,v in geo.items() if type(v) in [dict,list]})
    for a in geo['coast'][:16]:print(len(a),a[:4],a[-3:])
    for k,v in places.items():
        if (v[0]<348 and abs(v[1])<180) or k in ['4-001','4-006','4-073','4-283','4-349','2-243']:print(k,v)
    print(geo['east_profile_m'][::5])
