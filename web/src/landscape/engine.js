import * as T from 'three'

const rad = Math.PI / 180, clamp = T.MathUtils.clamp
const vertexShader = `
varying vec3 pos, rgb;
varying vec3 block;
void main(){
 vec4 p=vec4(position,1.);
 block=position;
 #ifdef USE_INSTANCING
 p=instanceMatrix*p;
 vec3 centre=instanceMatrix[3].xyz;
 vec3 delta=(p.xyz-centre)/length(instanceMatrix[0].xyz);
 vec2 side=normalize(vec2(centre.y,-centre.x)+vec2(.0001));
 block=vec3(dot(delta.xy,side),delta.z,fract(centre.x*.17+centre.y*.49));
 #endif
 pos=(modelMatrix*p).xyz;
 rgb=color;
 gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
}`
const fragmentShader = `
uniform sampler2D printArt;
uniform int style;
varying vec3 pos,rgb;
varying vec3 block;
const vec3 paper=vec3(.992,.925,.81), ink=vec3(.084,.189,.312);
vec3 tex(vec2 q){return texture2D(printArt,clamp(q,vec2(.5),vec2(2171.5,723.5))/vec2(2172.,724.)).rgb;}
vec2 mirror(vec2 p){return abs(fract(p*.5)*2.-1.);}
float hash(vec2 p){
 vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
vec3 stone(vec2 coord){
   return tex(vec2(14.,602.)+mirror(coord)*vec2(134.,120.));
}
// Use the reference paper as the lightest colour. Carve out a warm key,
 // a middle blue and indigo contours, with much fainter contrast in the mist.
vec3 pigment(float key){
 vec3 base=mix(vec3(.068,.169,.292),vec3(.185,.329,.475),smoothstep(.04,.35,key));
 base=mix(base,vec3(.48,.584,.645),smoothstep(.34,.64,key));
 return mix(base,paper,smoothstep(.62,.93,key));
}
vec3 haze(vec3 color,float d,float z){
 float cover=.43*smoothstep(47.,526.,d)+.38*smoothstep(470.,1640.,d);
 float bank=exp(-pow(abs(z+18.)/13.,2.))*smoothstep(245.,923.,d)*.11;
 vec3 veil=mix(vec3(.60,.72,.81),vec3(.87,.84,.77),smoothstep(141.,690.,d));
 return mix(color,veil,min(.86,cover+bank));
}
vec3 rockColor(vec3 n,float dist){
 vec3 w=pow(abs(n),vec3(3.));
 w/=dot(w,vec3(1.));
 vec3 q=pos*vec3(.282,.282,-.282);
 vec3 vein=stone(q.yz)*w.x+stone(q.xz+.41)*w.y+stone(q.xy+.7)*w.z;
 float value=vein.g;
 if(style==8){
   // One carved face per rock, its grain wrapping the shoulder.
   float t=block.z;
   float x=block.x*(t>.5?1.:-1.);
   float y=block.y+.04*x*x;
   vec2 stroke=vec2(83.+x*9.7+26.*(t-.5),647.-y*16.+9.*sin(.66*x+t*6.)+28.*t);
   stroke.y+=17.+14.*sin(2.*t+x*.41);
   float plate=tex(clamp(stroke,vec2(4.,567.),vec2(158.,721.))).g;
   value=mix(plate,value,.42);
   float arch=y+.18*x+sin(1.6*x+t*23.)*.17+vein.g*.31;
   float crest=smoothstep(4.36,4.95,arch);
   float cuts=smoothstep(.9,.994,cos(arch*14.+3.2*plate));
   value=clamp((value-.38)*1.06+.265+.105*crest-.16*cuts,0.,1.);
 }
 return haze(pigment(value),dist,pos.z);
}
void main(){
 vec3 rel=pos-cameraPosition;
 float dist=length(rel);
 vec2 px=gl_FragCoord.xy;
 vec3 fiber=tex(vec2(781.,34.)+mirror(px/vec2(609.,554.))*vec2(609.,554.));
 vec3 grain=(fiber-paper)*.95;
 float noise=hash(floor(px))-.5;
 vec3 c=rgb;
 if(style==2){
   // A narrow bokashi wash where the sky meets the western skyline.
   vec3 direction=normalize(rel);
   float sunset=smoothstep(.07,.92,direction.y);
   float belt=exp(-abs(direction.z-.024)*17.);
   float blue=smoothstep(.03,.32,direction.z);
   c=fiber+sunset*(belt*vec3(.003,-.065,-.103)+blue*vec3(-.23,-.122,-.021));
 }else if(style>=18){
   // Angle-calibrated mountain profiles. Colour changes down each slope
   // without moving the measured crest or copying the poster's silhouette.
   float yaw=degrees(atan(pos.x+10.,pos.y-32.));
   float alt=degrees(atan(pos.z-8.,length(pos.xy-vec2(-10.,32.))));
   float depth=rgb.g;
   float lines=stone(vec2(.46*yaw+.32*alt,alt*.67)).g;
   float textureInk=(lines-.42)*.07+noise*.058;
   float key=style==21?.55:style==20?.445:style==19?.56:.62;
   vec3 blue=pigment(key+textureInk);
   c=mix(blue,paper,.14+.81*smoothstep(.01,.54,depth));
   if(style==21&&abs(yaw+19.7)<3.25){
      float edge=yaw+19.65;
      float ribs=sin(73.*edge/(2.2-alt)+2.4*sin(36.*edge))+.61*sin(yaw*192.-19.*alt);
      float snow=smoothstep(1.304,1.39,alt+.054*ribs+.18*(lines-.48));
      c=mix(c,vec3(1.,.947,.831),snow*.98);
      c=mix(c,vec3(.14,.3,.46),1.-smoothstep(.0,.008,depth));
   }
   c=mix(paper,c,rgb.b)+grain;
 }else if(style==8||style==10){
   vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
   c=rockColor(n,dist)+1.24*grain+noise*.046;
   if(style==10){
     // Exposed soil in the court, cooler woodcuts on the wooded slopes.
     float field=stone(pos.xy*.076).g;
     float grit=stone(pos.xy*vec2(1.82,1.96)).g;
     float courtyard=(1.-smoothstep(11.,39.,abs(pos.x)))*(1.-smoothstep(20.,34.,abs(pos.y-13.)));
     float slope=smoothstep(.024,.33,1.-max(0.,n.z));
     float slopeInk=clamp(.045+.44*slope+.08*field+.013*sin(pos.x*.23+pos.y*.29),0.,1.);
     vec3 soil=mix(vec3(.947,.847,.675),vec3(.255,.393,.514),slopeInk*(1.-courtyard*.76));
     float cuts=smoothstep(.72,.96,grit)*.17;
     float border=smoothstep(.12,.73,slope);
     float terrace=smoothstep(.64,.81,grit+.18*field);
     soil=mix(soil,vec3(.25,.39,.49),(.19*border+.13*terrace)*(1.-courtyard));
     // Local contact washes beneath the stone sills and lamps.
     vec2 lantern=abs(vec2(abs(pos.x-4.)-6.,abs(pos.y-12.95)-3.45));
     float shadow=1.-smoothstep(.37,.96,length(lantern));
     shadow+=1.-smoothstep(.0,.94,length(max(abs(pos.xy-vec2(5.4,23.3))-vec2(5.6,4.49),0.)));
     shadow+=1.-smoothstep(.0,.72,length(max(abs(pos.xy-vec2(6.,3.9))-vec2(4.,1.85),0.)));
     c=haze(soil-(cuts+.05*field+.13*shadow),dist,pos.z)+grain*1.19+noise*.049;
   }
 }else if(style==7){
   float brush=stone(vec2(pos.x+pos.y*.36,-pos.z)*vec2(.41,.69)).g;
   c=haze(pigment(.075+.56*rgb.g+.265*brush),dist,pos.z)+grain;
 }else if(style==9){
   vec2 xy=vec2(pos.x-.51*pos.y,-pos.z+.13*pos.y);
   c=mix(c,tex(vec2(470.,117.)+mirror(xy*vec2(.78,1.5))*vec2(81.,26.)),.32)+grain;
   c=haze(c,dist,pos.z)+grain*.76+noise*.046;
 }else if(style==14){
   vec2 p=vec2(block.x*1.31,-block.y*.79);
   float flake=tex(vec2(30.,378.)+mirror(p)*vec2(72.,103.)).g;
   float bark=smoothstep(.29,.64,rgb.g);
   c=haze(pigment(.135+rgb.g*.21+bark*(.079+flake*.57)),dist,pos.z)+grain*1.23+noise*.064;
 }else if(style==17){
   float wave=.5+.5*sin(.25*dist+sin(8.*atan(pos.x,-pos.y)));
   c=mix(vec3(.35,.54,.68),paper,.24+.45*smoothstep(1200.,3600.,dist)+.23*wave)+grain;
 }else if(style==16){
   // Tile ridges and white plaster use the same blues as the lakeside villa.
   vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
   float light=rgb.g;
   float key=.107+.94*light;
   vec2 grainUV=vec2(pos.x+.47*pos.y,-pos.z+.13*pos.y);
   float ridge=tex(vec2(183.,480.)+mirror(grainUV*vec2(.062,.136))*vec2(56.,22.)).g;
   if(light<.59) key+=.185*(ridge-.63)+.085*max(n.z,0.);
   if(n.z>.4 && light<.6){
     float x=abs(n.y)>abs(n.x)?pos.x:pos.y;
     float pitch=abs(fwidth(x))/.29;
     float tile=cos(x*21.67);
     key+=smoothstep(.12,.86,1.-pitch)*(.05*tile-.045*smoothstep(.7,1.,tile));
   }
   if(light>.8)key-=.105+.11*ridge;
   key+=.14*(stone(grainUV*.37).g-.39);
   vec3 paint=pigment(key);
   if(rgb.r>rgb.b+.23){
     float wood=stone(vec2((pos.x+pos.y)*1.83,pos.z*.16)).g;
     paint=mix(vec3(.53,.16,.1),vec3(.92,.44,.21),.26+.26*wood+.16*n.z);
   }
   c=haze(paint,dist,pos.z)+grain*1.26+noise*.045;
 }else{
   vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
   float l=dot(n,normalize(vec3(.52,.7,1.)));
   c=mix(ink,c,.83+.17*l);
   c=haze(c,dist,pos.z);
   c+=grain*1.23;
 }
 float printed=(style==8||style==14||style==16||style==9)?1.:0.;
 gl_FragColor=vec4(c,printed*(1.-smoothstep(88.,460.,dist)));
}`
function style(name){
 if(name.startsWith('western-ridge-'))return 18+Number(name.at(-1))
 if(name==='edo-bay')return 17
 if(name==='boulders')return 8
 if(name==='woodland')return 7
 if(name.startsWith('pine-'))return 9
 if(name==='bluff'||name==='western-ground')return 10
 if(name.startsWith('black-pine-'))return 14
 if(/^(tentokuji|stone-lantern|precinct-rail|residence-|atago-honden|nio-gate|tea-shelter|machiya|makino|katagiri|matsudaira|atago-temples|yashiki-|tsukiji-|hatamoto|distant-tiles|hama-goten)/.test(name))return 16
 return 0
}
// Each bundle starts with a padded UTF-8 mesh index followed by aligned arrays.
// The scroll view and the standalone file use the same camera and print shader.
export async function createWorld(canvas,art,data){
 const buf=await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 const headerSize=new DataView(buf).getUint32(0,true)
 const index=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,headerSize)))
 await art.decode()
 const renderer=new T.WebGLRenderer({canvas,antialias:false,alpha:false})
 const scene=new T.Scene(), camera=new T.PerspectiveCamera()
 const target=new T.WebGLRenderTarget(1,1,{samples:4,depthTexture:new T.DepthTexture(1,1)})
 const press=new T.Scene(), flat=new T.OrthographicCamera(-1,1,1,-1,0,1)
 const step=new T.Vector2()
 press.add(new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
   uniforms:{colors:{value:target.texture},depths:{value:target.depthTexture},pixel:{value:step}},
   vertexShader:`varying vec2 st;
     void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
   fragmentShader:`uniform sampler2D colors,depths;
     uniform vec2 pixel;
     varying vec2 st;
     float inv(vec2 p){return 1.-texture2D(depths,p).r;}
     void main(){
       vec4 center=texture2D(colors,st);
       float d=inv(st);
       vec2 dx=vec2(pixel.x,0.), dy=vec2(0.,pixel.y);
       vec4 sides=vec4(inv(st-dx),inv(st+dx),inv(st-dy),inv(st+dy));
       float split=max(abs(sides.x+sides.y-2.*d),abs(sides.z+sides.w-2.*d));
       float edge=smoothstep(.016,.079,split/max(.00003,d));
       float ink=center.a*edge;
       vec3 g=mix(center.rgb,vec3(.054,.155,.287),ink*.71);
       gl_FragColor=vec4(g,1.);
     }`
 })))
 camera.up.set(0,0,1)
 const texture=new T.Texture(art)
 texture.flipY=false;texture.needsUpdate=true
 const materials=Array.from({length:22},(_,style)=>new T.ShaderMaterial({vertexShader,fragmentShader,
    uniforms:{printArt:{value:texture},style:{value:style}},side:T.DoubleSide,vertexColors:true}))
 const sky=new T.SphereGeometry(5100,42,28)
 sky.setAttribute('color',new T.BufferAttribute(new Float32Array(sky.attributes.position.count*3),3))
 scene.add(new T.Mesh(sky,materials[2]))
 let offset=4+headerSize
 function get(Type,count){
   const arr=new Type(buf,offset,count)
   offset+=arr.byteLength
   return arr
 }
 for(const [name,n,k,instances] of index){
   const geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.BufferAttribute(get(Float32Array,n*3),3))
   geo.setIndex(new T.BufferAttribute(get(Uint32Array,k),1))
   const rows=get(Float32Array,instances*8)
   geo.setAttribute('color',new T.BufferAttribute(get(Uint8Array,n*3),3,true))
   offset=(offset+3)&~3
   const byCell=new Map()
   for(let i=0;i<rows.length;i+=8){
     const [x,y,z,s,yaw]=rows.subarray(i,i+5)
     const cell=Math.floor(x/62)+','+Math.floor(y/62)
     if(!byCell.has(cell))byCell.set(cell,[])
     byCell.get(cell).push(new T.Matrix4().makeRotationZ(yaw).scale(new T.Vector3(s,s,s)).setPosition(x,y,z))
   }
   for(const group of byCell.values()){
     const mesh=new T.InstancedMesh(geo,materials[style(name)],group.length)
     group.forEach((m,i)=>mesh.setMatrixAt(i,m))
     mesh.name=name
     scene.add(mesh)
   }
 }
 if(offset!==buf.byteLength)throw new Error('Invalid scene size')

 let width,height
 function resize(){
   width=canvas.clientWidth
   height=canvas.clientHeight
   renderer.setPixelRatio(Math.min(devicePixelRatio,2,Math.sqrt(3456000/(width*height))))
   renderer.setSize(width,height,false)
   target.setSize(canvas.width,canvas.height)
   const stroke=Math.max(1.,renderer.getPixelRatio()*.79)
   step.set(stroke/canvas.width,stroke/canvas.height)
 }
 function render(yaw,pitch,zoom,lift=0,shiftX=0,shiftY=0){
   if(canvas.clientWidth!==width || canvas.clientHeight!==height)resize()
   const a=yaw*rad, b=pitch*rad
   const W=width,H=height
   const focal=Math.max(W,H*1.28)*1450/2172*zoom
   const near=.24
   // Cross the summit between two outlooks, keeping the eye at 27.8 m.
   const t=clamp((.82-Math.cos(a))/1.64,0,1)
   const crossing=t*t*(3-2*t)
   camera.position.set(-10*(1-crossing)-8*Math.sin(Math.PI*crossing),32-38*crossing,8+lift)
   camera.lookAt(camera.position.clone().add(new T.Vector3(Math.sin(a)*Math.cos(b),Math.cos(a)*Math.cos(b),Math.sin(b))))
   camera.projectionMatrix.makePerspective(-W*.5/focal*near,W*.5/focal*near,H*.5/focal*near,-H*.5/focal*near,near,5700)
   // Offset the optical centre to match the responsive crop of the opening frame.
   camera.projectionMatrix.elements[8]=-2*shiftX/W
   camera.projectionMatrix.elements[9]=2*shiftY/H
   camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
   renderer.setRenderTarget(target)
   renderer.render(scene,camera)
   renderer.setRenderTarget(null)
   renderer.render(press,flat)
   return focal
 }
 function dispose(){
   for(const object of [...scene.children,...press.children]){
     if(object.isInstancedMesh)object.dispose()
     object.geometry.dispose()
   }
   for(const m of materials)m.dispose()
   press.children[0].material.dispose()
   target.dispose()
   texture.dispose()
   renderer.dispose()
 }
 return {render,dispose}
}
