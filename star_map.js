// Project catalog directions on a wrapped Galactic longitude/latitude grid.
const referenceSky=__REFERENCE_SKY__
const rad=Math.PI/180
function position(o){
 if(!o)return null
 if(referenceSky[o.name])return referenceSky[o.name]
 if(o.host)return position(names.get(o.host))
 const {RA,Dec}=o.fields
 if(!RA||!Dec)return null
 function angle(text){
   if(!text.includes(':'))return parseFloat(text)
   const [a,b,c]=text.replace(/^[+-]/,'').split(':').map(Number)
   return (text.startsWith('-')?-1:1)*(a+b/60+c/3600)
 }
 const a=angle(RA)*(RA.includes(':')?15:1)*rad,d=angle(Dec)*rad
 // ICRS to Galactic rotation
 const x=Math.cos(a)*Math.cos(d),y=Math.sin(a)*Math.cos(d),z=Math.sin(d)
 const u=-.05487556*x-.87343709*y-.48383502*z
 const v=.49410943*x-.44482963*y+.74698224*z
 const w=-.86766615*x-.19807637*y+.45598378*z
 return [(Math.atan2(v,u)/rad+360)%360,Math.atan2(w,Math.hypot(u,v))/rad]
}
const skyStars=data.filter(o=>o.group==='Stars'||o.group==='Compact').map(o=>({o,p:position(o)})).filter(s=>s.p)
let mapOpen=false,zoom=1,center=[0,0],hits=[]
function focusMap(o){
 const p=position(o)
 center=p||[0,0]
 zoom=p&&o.name!=='Sol (Sun)'?3:1
}
function mapView(){
 mapOpen=!mapOpen
 $('mapControls').hidden=!mapOpen
 $('mapToggle').textContent=mapOpen?'Object scan':'Star map'
 $('mapToggle').setAttribute('aria-pressed',String(mapOpen))
 $('space').classList.toggle('mapping',mapOpen)
 if(mapOpen)focusMap(current)
 else{
  $('lock').textContent=current?'◈  Target lock':''
  $('scale').textContent='Schematic • not to scale'
 }
 draw()
}
$('mapToggle').onclick=mapView
$('overview').onclick=()=>{center=[0,0];zoom=1;draw()}
$('focus').onclick=()=>{focusMap(current);zoom=Math.max(3,zoom);draw()}
function magnify(factor){zoom=Math.min(64,Math.max(1,zoom*factor));draw()}
$('closer').onclick=()=>magnify(2)
$('farther').onclick=()=>magnify(.5)
function renderMap(c,w,h){
 const width=w-24,height=h-104
 const sx=width*zoom/360,sy=height*zoom/180
 const X=l=>w/2+((center[0]-l+540)%360-180)*sx
 const Y=b=>h/2+(center[1]-b)*sy
 const step=zoom>=16?2:zoom>=4?10:30
 const star=position(current)
 $('focus').disabled=!star
 $('lock').textContent=star?'Galactic sky':'Sky overview'
 $('scale').textContent=star?zoom+'× · '+(current.host?'Host direction':'Click a star'):'No fixed sky position'
 c.save()
 c.beginPath();c.rect(6,42,w-12,h-84);c.clip()
 c.fillStyle='#07101f';c.fillRect(0,0,w,h)
 c.strokeStyle='#233d56';c.fillStyle='#7092b6';c.font='11px Consolas,monospace'
 for(let l=0;l<360;l+=step){
  const x=X(l);c.fillRect(x,48,.4,h-96);c.fillText(l+'°',x+4,60)
 }
 for(let b=-90;b<=90;b+=step){
  const y=Y(b);c.fillRect(12,y,width,.4);c.fillText(b+'°',15,y-5)
 }
 hits=[]
 const labels=[]
 function plot(o,p,active=false){
   const x=X(p[0]),y=Y(p[1])
   if(x<6||x>w-6||y<46||y>h-46)return
   const main=!!referenceSky[o.name],r=active?6:main?4:1.4
   c.fillStyle=active?'#ffbb61':main?'#baf4ff':'#77bef3aa'
   c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill()
   hits.push({x,y,o,main})
   if(active){
    c.strokeStyle='#ffbc64';c.beginPath();c.arc(x,y,14,0,Math.PI*2);c.stroke()
   }
   if(main||active||zoom>=6)labels.push({x,y,o,active})
 }
 for(const {o,p} of skyStars)if(o!==current)plot(o,p)
 if(star)plot(current,star,true)
 const boxes=[]
 c.font='bold 12px Segoe UI,sans-serif'
 for(const {x,y,o,active} of labels.reverse()){
  const width=c.measureText(o.name).width+10
  const left=Math.max(8,Math.min(w-width-8,x+10)),top=y<76?y+8:y-22
  if(boxes.some(b=>b.left<left+width&&b.right>left&&Math.abs(b.top-top)<20))continue
  boxes.push({left,right:left+width,top,o})
  c.fillStyle='#07101fe6';c.fillRect(left,top,width,18)
  c.fillStyle=active?'#ffbc64':'#d8eeff';c.fillText(o.name,left+5,top+13)
 }
 c.restore()
 function pick(e){
   const x=e.offsetX,y=e.offsetY
   const label=boxes.find(b=>x>=b.left&&x<=b.right&&y>=b.top&&y<=b.top+18)
   if(label)return label.o
   let nearest,dist=12
   for(const hit of hits){
     const delta=Math.hypot(x-hit.x,y-hit.y)
     if(delta<=dist){nearest=hit.o;dist=delta}
   }
   return nearest
 }
 const canvas=$('view')
 canvas.onpointermove=e=>{
   if(!mapOpen)return
   const o=pick(e);canvas.title=o?.name||'';canvas.style.cursor=o?'pointer':'crosshair'
 }
 canvas.onclick=e=>{
   if(!mapOpen)return
   const o=pick(e)
   if(o)go(o)
 }
}
