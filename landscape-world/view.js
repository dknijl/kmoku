import { createWorld } from '../web/src/landscape/engine.js'
const $ = id => document.getElementById(id)
const canvas = document.querySelector('canvas'), art=$('art')
const buttons = [...document.querySelectorAll('nav button')]
const rad = Math.PI / 180, clamp = (x,min,max) => Math.max(min,Math.min(max,x))
const presets = [[-19.71,-1.45,2.15],[-19.71,.95,6.2],[175,-6.4,2.22],[180,-4.4,1.12],[207,-6.1,2.18],[90,5,.94]]

async function start(){
 const data=Uint8Array.from(atob($('payload').textContent),c=>c.charCodeAt(0))
 const world=await createWorld(canvas,art,data)
 let yaw=0,pitch=0,zoom=1,move=null,spin=null,chosen=0,frame=0
 const pointers=new Map()
 let width,height,focal
 function draw(){
   focal=world.render(yaw,pitch,zoom)
   $('needle').style.transform='rotate('+(-yaw-270)+'deg)'
   $('angle').textContent=String((Math.round(yaw+270)%360+360)%360).padStart(3,'0')+'°'
   buttons.forEach((b,i)=>b.setAttribute('aria-pressed',i===chosen))
 }
 function resize(){
   width=canvas.clientWidth;height=canvas.clientHeight
   presets[0]=[-19.71,-1.45,width<height?2.75:2.15]
   presets[3]=[180,-3.8,Math.min(1.17,2.98*height/width)]
   buttons[0].textContent='西南西'
   if(chosen>=0 && !move)[yaw,pitch,zoom]=presets[chosen]
   draw()
 }
 function showArt(show){art.hidden=!show;$('original').setAttribute('aria-pressed',show)}
 function stop(){
   move=spin=null
   cancelAnimationFrame(frame)
   $('spin').setAttribute('aria-pressed',false)
   $('spin').querySelector('span').textContent='一周する'
   showArt(false)
 }
 function animate(now){
   if(move){
     const u=clamp((now-move.start)/move.duration,0,1)
     const t=u*u*(3-2*u)
     ;[yaw,pitch,zoom]=move.from.map((v,i)=>v+t*(move.to[i]-v))
     if(u===1)move=null
   }
   if(spin){
     const t=clamp((now-spin.start)/36000,0,1)
     yaw=spin.yaw+360*t
     const s=Math.sin(Math.PI*t)**2
     pitch=spin.pitch*(1-s)-s*(2-2.4*Math.cos(yaw*rad))
     zoom=spin.zoom*(1-s)+s
     if(t===1){chosen=spin.chosen;stop()}
   }
   draw()
   if(move||spin)frame=requestAnimationFrame(animate)
 }
 function go(i){
   stop();chosen=i
   const [target,p,z]=presets[i], delta=((target-yaw)%360+540)%360-180
   move={from:[yaw,pitch,zoom],to:[yaw+delta,p,z],duration:matchMedia('(prefers-reduced-motion: reduce)').matches?1:430+Math.abs(delta)*4,start:performance.now()}
   frame=requestAnimationFrame(animate)
 }
 function change(dx,dy,scale=1){
   stop();chosen=-1
   yaw+=dx;pitch=clamp(pitch+dy,-38,26);zoom=clamp(zoom*scale,.63,8)
   draw()
 }
 const separation=()=>{const [a,b]=pointers.values();return Math.hypot(a.x-b.x,a.y-b.y)}
 canvas.onpointerdown=e=>{stop();canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,e)}
 canvas.onpointermove=e=>{
   const prev=pointers.get(e.pointerId)
   if(!prev)return
   const d=pointers.size===2?separation():0
   pointers.set(e.pointerId,e)
   if(d)change(0,0,separation()/d)
   else change((prev.x-e.x)/focal/rad,(e.y-prev.y)/focal/rad)
 }
 canvas.onpointercancel=canvas.onlostpointercapture=canvas.onpointerup=e=>pointers.delete(e.pointerId)
 canvas.onwheel=e=>{e.preventDefault();change(0,0,Math.exp(-clamp(e.deltaY,-160,160)*.0018))}
 canvas.ondblclick=()=>go(0)
 buttons.forEach((b,i)=>b.onclick=()=>go(i))
 $('reset').onclick=()=>go(0)
 $('in').onclick=()=>change(0,0,1.25)
 $('out').onclick=()=>change(0,0,.8)
 $('hide').onclick=$('restore').onclick=()=>document.body.classList.toggle('clean')
 $('original').onclick=()=>{const show=art.hidden;stop();showArt(show)}
 $('spin').onclick=()=>{
   if(spin){stop();return}
   stop();spin={start:performance.now(),yaw,pitch,zoom,chosen};chosen=-1
   $('spin').setAttribute('aria-pressed',true)
   $('spin').querySelector('span').textContent='停止'
   frame=requestAnimationFrame(animate)
 }
 $('evidence').onclick=()=>{stop();$('sources').showModal()}
 window.onkeydown=e=>{
   if($('sources').open)return
   if(e.metaKey||e.ctrlKey||e.altKey)return
   const key=e.key.toLowerCase()
   const action={arrowleft:()=>change(-4,0),arrowright:()=>change(4,0),arrowup:()=>change(0,3),arrowdown:()=>change(0,-3),
     h:$('hide').onclick,r:()=>go(0),o:$('original').onclick,'+':$('in').onclick,'-':$('out').onclick,
     escape:()=>{stop();document.body.classList.remove('clean')}}
   if(key===' '&&e.target.tagName!=='BUTTON')action[key]=$('spin').onclick
   if(/^[1-6]$/.test(key))go(Number(key)-1)
   else if(action[key]){e.preventDefault();action[key]()}
 }
 new ResizeObserver(resize).observe(canvas)
 resize()
 $('state').hidden=true
}
start().catch(error=>{$('state').textContent='3D 表示を開始できません。WebGL 2 対応ブラウザで開いてください。';console.error(error)})
