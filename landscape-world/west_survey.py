"""Extract the view west of Atago from GSI tiles. No downloads at build time."""
import hashlib, sys, csv, json, math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from survey import local, origin, scales, shapes

BASE = Path(__file__).resolve().parent
WEST_EYE = (-10.,32.,8.)
SUMMIT=(138+43/60+39/3600,35+21/60+39/3600,3776.)
VIEW=(origin[0]-WEST_EYE[1]/scales[0],origin[1]+WEST_EYE[0]/scales[1],27.8)

def ecef(lon,lat,h):
    a=6378137.
    e2=6.6943799901413165e-3
    l,p=np.deg2rad(lon),np.deg2rad(lat)
    v=a/np.sqrt(1-e2*np.sin(p)**2)
    return np.array([(v+h)*np.cos(p)*np.cos(l),(v+h)*np.cos(p)*np.sin(l),(v*(1-e2)+h)*np.sin(p)])

def sight(lon,lat,h):
    """WGS84 ellipsoid to the tangent plane at the west eye. No refraction."""
    l,p=map(math.radians,VIEW[:2])
    x,y,z=(a-b for a,b in zip(ecef(lon,lat,h),ecef(*VIEW)))
    r=np.cos(l)*x+np.sin(l)*y
    west=np.sin(l)*x-np.cos(l)*y
    north=-np.sin(p)*r+np.cos(p)*z
    above=np.cos(p)*r+np.sin(p)*z
    d=np.hypot(west,north)
    return np.degrees(np.arctan2(north,west)),d,np.degrees(np.arctan2(above,d))

def tile(file):
    return np.genfromtxt(file,delimiter=',',filling_values=0.)

def samples(grid,z,col,row):
    y,x=np.indices(grid.shape)
    lon=((x+.5)/256+col)*360/2**z-180
    lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*((y+.5)/256+row)/2**z))))
    return sight(lon,lat,grid)

def horizon(az,el,mask,pitch):
    bins=round(180/pitch)+1
    valid=mask & (np.abs(az)<=90)
    idx=np.rint((az[valid]+90)/pitch).astype(int)
    high=np.full(bins,-10.)
    np.maximum.at(high,idx,el[valid])
    keep=high>-9.
    high=np.interp(np.arange(bins),np.flatnonzero(keep),high[keep])
    return high

def extract(folder):
    sources={}
    def load(name):
        file=folder/name
        sources[name]=hashlib.sha256(file.read_bytes()).hexdigest()
        return tile(file)

    # Profile the western half of the near terrain. Preserve DEM detail
    # on the crest; simplify points beyond the first hundred metres.
    near=np.block([[load('dem.txt' if (x,y)==(29104,12905) else f'dem5a-15-{x}-{y}.txt')
                    for x in (29103,29104)] for y in range(12904,12907)])
    near=gaussian_filter(near,.74)
    delta=scales[0]*360/2**23
    ns=np.unique(np.r_[np.arange(-1100,1101,16),np.arange(-104,105,4),0,-10])
    ws=np.unique(np.r_[np.arange(0,1201,16),np.arange(0,112,3)])
    west,north=np.meshgrid(ws,ns)
    heights=map_coordinates(near,[296-north/delta,315-west/delta],order=1,mode='nearest')
    data={'north':ns.tolist(),'west':ws.tolist(),'heights':heights.round(2).tolist()}
    z10=np.block([[load(f'dem-10-{x}-{y}.txt') if (x,y)!=(908,405) else np.zeros((256,256))
                    for x in range(906,910)] for y in range(402,406)])
    az,d,el=samples(z10,10,906,402)
    peak,range_m,angle=sight(*SUMMIT)
    data['peak']=[float(peak),float(range_m),float(angle)]
    print('Fuji (true azimuth, distance, altitude angle):',peak+270,range_m,angle)
    data['ridges']=[]
    for a,b in [(1400,14000),(14000,40000),(40000,76000),(76000,114000)]:
        high=horizon(az,el,(a<=d)&(d<b),.05)
        print('band',a,b,'sightline',round(high[round((peak+90)*20)],3))
        data['ridges'].append(high.round(4).tolist())
    # Resolve the summit rim separately at zoom 12; the formal summit
    # is a point on the far rim, not necessarily the visible high point.
    summit=load('summit.txt')
    az,d,el=samples(summit,12,3626,1617)
    hi=horizon(az,el,summit>0,.01)
    low=int(np.ceil(az.min()*100))+9000
    end=int(np.floor(az.max()*100))+9000
    data['rim']=[low,hi[low:end+1].round(5).tolist()]
    print('Rim angles',az.min(),az.max(),el.max())
    places={}
    for row in csv.DictReader((folder/'edo.csv').open()):
        if not row['longitude']:continue
        e,n=local([float(row['longitude']),float(row['latitude'])]).tolist()
        if -1200<=e<0 and abs(n)<1100 and row['ne_class'] in ('屋敷地','寺社','施設','地名','町村字'):
            places[row['entry_id']]=[-e,n,row['body'],row['ne_class']]
    data['places']=places
    data['machiya']=list(shapes(folder/'machiya.zip',west=True))
    for f in ['west.jpg','precinct.jpg','hokusai.jpg','tentokuji.jpg','edo.csv','machiya.zip']:
        sources[f]=hashlib.sha256((folder/f).read_bytes()).hexdigest()
    data['source_sha256']=sources
    data['credits']='国土地理院 標高タイル DEM5A・DEM10B加工。ROIS-DS人文学オープンデータ共同利用センター 江戸マップ地名データセット・「江戸切絵図」町家領域データセット CC BY 4.0（抽出・座標変換）'
    (BASE/'west.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')

if __name__=='__main__':extract(Path(sys.argv[1]))
