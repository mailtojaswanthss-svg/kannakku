import * as T from './three.module.js'
import {GLTFLoader} from './GLTFLoader.js'
import {RoundedBoxGeometry} from './RoundedBoxGeometry.js'
const V=(...a)=>new T.Vector3(...a),scene=new T.Scene(),camera=new T.PerspectiveCamera(39,1,.025,22)
const canvas=document.querySelector('#vista'),r=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'})
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;r.shadowMap.autoUpdate=false;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.06
scene.background=new T.Color(0x282132);scene.fog=new T.FogExp2(0x44364a,.109)
let seed=72;const rnd=()=>((seed=seed*16807%2147483647)/2147483647)
const cache={},mat=(c,roughness=.67,metalness=.04)=>new T.MeshStandardMaterial({color:c,roughness,metalness})
function mesh(g,c,x,y,z,parent=scene){let m=new T.Mesh(g,c.isMaterial?c:(cache[c]??=mat(c)));m.position.set(x,y,z);m.castShadow=m.receiveShadow=true;parent.add(m);return m}
const cube=new T.BoxGeometry(),ball=new T.SphereGeometry(1,24,16)
function box(x,y,z,w,h,d,c,rad=0,p){let m=mesh(rad?new RoundedBoxGeometry(w,h,d,2,rad):cube,c,x,y,z,p);if(!rad)m.scale.set(w,h,d);return m}
function oval(x,y,z,w,h,d,c,p){let m=mesh(ball,c,x,y,z,p);m.scale.set(w,h,d);return m}
const cyl=(x,y,z,a,b,h,c,p)=>mesh(new T.CylinderGeometry(a,b,h,36),c,x,y,z,p)
function bar(a,b,w,c,p){let m=cyl(...a.clone().lerp(b,.5).toArray(),w,w,a.distanceTo(b),c,p);m.quaternion.setFromUnitVectors(V(0,1,0),b.clone().sub(a).normalize());return m}
const unlit=color=>new T.MeshBasicMaterial({color,toneMapped:false})
function tex(w,h,fn){let el=document.createElement('canvas');el.width=w;el.height=h;fn(el.getContext('2d'),w,h);let t=new T.CanvasTexture(el);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return t}
const wood=mat(0xffffff,.47)
wood.map=tex(1024,512,(c,w,h)=>{c.fillStyle='#865336';c.fillRect(0,0,w,h);for(let i=0;i<6600;i++){c.fillStyle=rnd()<.55?'#ffce8f23':'#341b133b';c.fillRect(rnd()*w-200,rnd()*h,80+rnd()*470,.2+rnd()*1.3)}})
const dark=0x181a22,iron=mat(0x343138,.33,.55),brass=mat(0xca8641,.31,.66),wall=0x24404e
scene.add(new T.HemisphereLight(0xffe6d2,0x666285,1.05))
let sun=new T.DirectionalLight(0xffad66,3.3);sun.position.set(3.3,3.2,-1.8);sun.castShadow=true;Object.assign(sun.shadow.camera,{left:-2,right:2,top:2,bottom:-2,near:.1,far:9});sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.003;sun.shadow.bias=-.00014;scene.add(sun)
function light(x,y,z,c,p,d){let o=new T.PointLight(c,p,d);o.position.set(x,y,z);scene.add(o);return o}
light(.32,1.49,.29,0xffcf9d,.62,1.3);light(.15,1.26,-.08,0x9acfff,.50,1.2);light(-.51,1.21,-.11,0xffb459,1.09,1.4);light(.86,1.63,.79,0xffb773,2.9,2.3)
box(0,1.5,-1.24,8,3,.08,wall);box(0,-.04,0,8,.08,8,wood)
box(1.54,.4,.25,.09,.8,3,wall)
const sky=tex(768,768,(c,w,h)=>{let g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,'#878fbb');g.addColorStop(.53,'#ffcca5');g.addColorStop(.67,'#fff4d6');g.addColorStop(1,'#b86e5d');c.fillStyle=g;c.fillRect(0,0,w,h)
for(let j=0;j<3;j++)for(let i=0;i<44;i++){let x=i*19,y=490+rnd()*100+j*69;c.fillStyle=['#bb8e86','#946e73','#564858'][j];c.fillRect(x,y,60,330);c.fillRect(x+7,y-10,14,12);for(let k=0;k<6;k++){c.fillStyle=rnd()>.6?'#ffdb99':'#59435455';c.fillRect(x+4,y+k*19+7,7,8)}}})
box(1.55,1.5,2,.12,3,1.1,wall);let view=box(2.4,1.8,-.6,.01,3,6,new T.MeshBasicMaterial({map:sky,toneMapped:false}));view.castShadow=false
for(let i=0;i<5;i++)box(1.51,1.84,-1.18+i*.65,.08,2.1,.048,wood)
for(let y of [.82,1.48,2.63])box(1.5,y,.11,.12,.054,2.71,wood)
for(let i=0;i<9;i++)box(1.47,2.59-i*.079,.12,.11,.012,2.65,wood).rotation.z=-.42
box(1.43,.806,0,.29,.05,2.66,wood)
for(let i=0;i<15;i++)oval(1.34+.035*Math.sin(i),1.66,-1.28+i*.037,.074,1.53,.049,i%2?0xa05531:0xbe6a40)
const colors=[0x265369,0x734c40,0xcf8c4d,0x2f5054,0xb34730,0xab9171,0x29313b]
for(let j=0;j<4;j++){
 let y=.52+j*.416
 box(-.76,y,-1.04,2.1,.041,.32,wood)
 for(let k=0;k<30;k++){let x=-1.64+k*.059;if(x>-.17&&j===3)break
 let h=.19+rnd()*.145;box(x,y+.02+h/2,-1.04,.053,h,.16,colors[~~(rnd()*7)]);box(x,y+.06,-.958,.043,.007,.003,brass)}
}
for(let x of [-1.79,.27])box(x,1.15,-1.04,.04,2.12,.34,wood)
let print=tex(380,510,(c,w,h)=>{c.fillStyle='#ebce98';c.fillRect(0,0,w,h);c.fillStyle='#bd4c28';c.beginPath();c.arc(201,188,109,0,7);c.fill();c.fillStyle='#243c40';for(let i=0;i<13;i++)c.fillRect(0,209+i*13,w,i);c.font='bold 42px Georgia';c.fillText('சென்னை',60,454)})
box(.71,1.61,-1.18,.61,.81,.046,wood);box(.71,1.61,-1.153,.56,.76,.004,new T.MeshStandardMaterial({map:print}))
function plant(x,y,z,h){
 cyl(x,y+h*.18,z,h*.19,h*.135,h*.36,0xa55539);cyl(x,y+h*.36,z,h*.17,h*.17,.01,0x39231c)
 for(let i=0;i<19;i++){let a=i*2.4,b=V(x,y+h*.34,z),t=V(x+Math.cos(a)*h*(.12+rnd()*.36),y+h*(.6+rnd()*.67),z+Math.sin(a)*h*.35);bar(b,t,.003,0x3e5732);let l=oval(t.x,t.y,t.z,h*.072,h*.183,h*.023,i%2?0x3f7144:0x60833e);l.rotation.set(.45,a,.85)}}
plant(1.26,.83,.26,.64);plant(.07,1.8,-.97,.44)
box(0,.703,-.07,2.63,.074,.85,wood,.012)
for(let x of [-1.12,1.12])for(let z of [-.39,.23])box(x,.337,z,.071,.68,.071,iron)
box(.01,.744,.083,.99,.008,.47,0x25343b,.004)
for(let i=0;i<4;i++){let m=box(-.89,.76+.04*i,.044,.302,.038,.22,colors[i+2],.005);m.rotation.y=i*.141;let pages=box(-.89,.76+.04*i,.048,.297,.028,.22,0xe2c99e);pages.rotation.y=m.rotation.y}
plant(.65,.74,-.26,.32)
cyl(.54,.813,.18,.061,.052,.145,0xcda57d);cyl(.54,.886,.18,.055,.055,.002,0x543321)
let handle=mesh(new T.TorusGeometry(.042,.01,10,32),0xcda57d,.60,.82,.18)
cyl(-.63,.757,-.18,.095,.099,.034,iron)
bar(V(-.63,.77,-.18),V(-.78,1.23,-.20),.011,brass);bar(V(-.78,1.23,-.2),V(-.55,1.43,-.14),.012,brass)
oval(-.78,1.23,-.20,.028,.028,.028,iron)
let shade=cyl(-.545,1.36,-.14,.046,.117,.148,0x283732);shade.rotation.z=.31
cyl(-.521,1.29,-.14,.11,.111,.009,unlit(0xffe3a1)).rotation.z=.31
box(0,.758,-.188,.29,.019,.19,iron,.009);box(0,.946,-.239,.076,.38,.044,iron,.01)
box(0,1.066,-.18,.752,.449,.042,dark,.012)
const display=tex(1152,648,()=>{}),dc=display.image.getContext('2d')
const monitor=mesh(new T.PlaneGeometry(.728,.41),new T.MeshBasicMaterial({map:display,toneMapped:false}),0,1.072,-.157);monitor.castShadow=false
box(0,.764,.171,.495,.028,.166,iron,.01)
for(let i=0;i<6;i++)for(let j=0;j<18;j++){if(i===5&&j>4&&j<11)continue;box(-.227+.0267*j,.784,.108+.025*i,i===5&&j===4?.18:.023,.016,.021,j===17?0xbe673d:0x373943)}
oval(.35,.781,.173,.043,.034,.072,iron)
box(0,.449,.52,.526,.098,.51,0x28383c,.042)
box(0,.755,.776,.488,.516,.071,0x324345,.032).rotation.x=.146
cyl(0,.218,.51,.04,.044,.42,iron)
for(let x of [-.192,.192])bar(V(x,.41,.58),V(x,1,.805),.017,wood)
const model=(await new GLTFLoader().loadAsync('/static/studio/student.glb')).scene
scene.add(model);model.rotation.y=Math.PI;model.position.set(0,-.405,.535)
model.traverse(m=>{if(m.isMesh){m.castShadow=m.receiveShadow=true;if(m.name==='Hair'){m.material.alphaTest=.35;m.material.transparent=false;m.material.depthWrite=true}if(m.name==='Body'||m.name==='Skin_original')m.material.color.set(0xcca888);if(m.name==='Shoes')m.visible=false}})
const bone=n=>model.getObjectByName('mixamorig'+n),pos=m=>m.getWorldPosition(V())
function aim(a,b,v){let q=a.getWorldQuaternion(new T.Quaternion()),inv=a.parent.getWorldQuaternion(new T.Quaternion()).invert(),delta=new T.Quaternion().setFromUnitVectors(pos(b).sub(pos(a)).normalize(),v.normalize());a.quaternion.copy(inv.multiply(delta).multiply(q))}
for(let s of ['Left','Right']){
 let k=s==='Left'?-1:1
 aim(bone(s+'UpLeg'),bone(s+'Leg'),V(.055*k,-.065,-.42));aim(bone(s+'Leg'),bone(s+'Foot'),V(.016*k,-.39,-.09))
 aim(bone(s+'Arm'),bone(s+'ForeArm'),V(.052*k,-.225,-.09));aim(bone(s+'ForeArm'),bone(s+'Hand'),V(-.077*k,.036,-.213));aim(bone(s+'Hand'),bone(s+'HandMiddle1'),V(-.03*k,-.026,-.1))
}
const head=bone('Head'),base=head.quaternion.clone(),phones=new T.Group();scene.add(phones)
phones.position.copy(pos(head));phones.position.y+=.043
for(let x of [-.095,.095]){oval(x,0,0,.028,.077,.061,0x191d24,phones);oval(x*1.21,0,0,.018,.063,.052,0x363633,phones);oval(x*1.37,0,0,.005,.038,.032,brass,phones)}
for(let z of [-.015,.015]){let hoop=mesh(new T.TorusGeometry(.105,.011,10,44,Math.PI),dark,0,.029,z,phones);hoop.scale.y=1.17}
// A soft emission halo around the lamp, in world space.
const glow=tex(128,128,c=>{let g=c.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'#ffc06bc4');g.addColorStop(.34,'#ff903e53');g.addColorStop(1,'#ff722000');c.fillStyle=g;c.fillRect(0,0,128,128)})
let halo=new T.Sprite(new T.SpriteMaterial({map:glow,blending:T.AdditiveBlending,depthWrite:false,opacity:.66}));halo.scale.set(.54,.42,1);halo.position.set(-.526,1.252,-.071);scene.add(halo)
light(-.28,1.18,.54,0xa9cfff,.12,.71)

head.attach(phones)

let stamp='',lastStep='',mouse=[0,0],last=0,next=0
const dest=V(),look=V(),target=V()
// Material detail only. Do not consume the room's seeded random sequence.
const grain=tex(512,256,(c,w,h)=>{
 c.fillStyle='#999';c.fillRect(0,0,w,h)
 for(let j=0;j<190;j++){
  c.strokeStyle=j%4?'#747474':'#bbb';c.lineWidth=.8;c.beginPath()
  for(let x=0;x<=w;x+=8)c.lineTo(x,j*1.36+1.8*Math.sin(x*.019+j*.07)+.7*Math.cos(x*.045+j*.5))
  c.stroke()
 }
})
wood.bumpMap=grain;wood.bumpScale=.0024
const weave=tex(256,256,(c,w,h)=>{
 c.fillStyle='#bcbcbc';c.fillRect(0,0,w,h)
 for(let j=0;j<256;j+=3){c.fillStyle='#696969';c.fillRect(j,0,1,h);c.fillStyle='#e2e2e277';c.fillRect(0,j,w,1)}
})
for(let id of [0x28383c,0x324345]){
 if(cache[id]){cache[id].bumpMap=weave;cache[id].bumpScale=.0015;cache[id].roughness=.94}
}
for(let id of [0x3f7144,0x60833e,...colors]){
 if(!cache[id])continue
 const leaf=id===0x3f7144||id===0x60833e
 cache[id].roughness=leaf?.58:.84
 cache[id].map=tex(128,128,(c,w,h)=>{
 let fade=c.createLinearGradient(0,0,w,h)
 fade.addColorStop(0,'#bebebd');fade.addColorStop(.47,'#ffffff');fade.addColorStop(1,'#d8d6d4')
 c.fillStyle=fade;c.fillRect(0,0,w,h)
 if(leaf){c.fillStyle='#84946733';for(let i=0;i<126;i+=7)c.fillRect(0,i,128,1)}
 else{c.fillStyle='#65554626';c.fillRect(0,6,w,2);c.fillRect(0,118,w,2)}
 })
}
model.traverse(m=>{
 if(!m.isMesh)return
 if(m.name==='Hair'){m.material.roughness=.62;m.material.metalness=0;m.material.alphaToCoverage=true}
 if(m.name==='Body'||m.name==='Skin_original'){m.material.roughness=.81;m.material.metalness=0}
 if(m.name==='Outfit_original'){m.material.roughness=.94;m.material.bumpMap=weave;m.material.bumpScale=.0008}
})
const torso=bone('Spine2'),torsoRest=torso.quaternion.clone(),restHand=bone('LeftHand'),handQ=restHand.quaternion.clone()
const lids=[];model.traverse(b=>{if(b.isBone&&b.name.includes('EyeBlink'))lids.push([b,b.position.x,b.name.endsWith('Top')?-.009:.0026])})
const idleQ=new T.Quaternion(),axis=V(0,0,1)
function breathe(now,d){
 const t=now*.001,m=d.quiet?0:1
 torso.quaternion.copy(torsoRest).multiply(idleQ.setFromAxisAngle(axis,.004*m*Math.sin(t*1.52)))
 restHand.quaternion.copy(handQ).multiply(idleQ.setFromAxisAngle(axis,.018*m*Math.sin(t*1.65)*(d.state==='listening'?1:.38)))
 const blink=Math.max(0,1-Math.abs((t%11.4)-4.1)/.118,1-Math.abs((t%11.4)-10.2)/.107)
 for(let [b,x,a] of lids)b.position.x=x+a*m*blink
}
const sheen=dc.createLinearGradient(285,650,1152,0)
sheen.addColorStop(0,'#8fb8cd00');sheen.addColorStop(.81,'#a6cee108');sheen.addColorStop(.92,'#ffdfac11');sheen.addColorStop(1,'#98daff0b')

// Writes the maths of maths.js on the monitor, with real fractions. Returns how wide it is. Without paint it only measures.
function write(c,node,x,y,size,paint){
 if(node.nodeType===3){
 c.font='italic '+size+'px Georgia, serif'
 if(paint)c.fillText(node.data,x,y)
 return c.measureText(node.data).width
 }
 if(node.className==='fraction'){
 const small=size*.68,[top,bottom]=node.children,a=write(c,top,0,0,small),b=write(c,bottom,0,0,small),wide=Math.max(a,b)+size*.2
 if(paint){
 write(c,top,x+(wide-a)/2+size*.06,y-size*.42,small,true)
 write(c,bottom,x+(wide-b)/2+size*.06,y+size*.3,small,true)
 c.fillRect(x+size*.06,y-size*.31,wide,size*.05)
 }
 return wide+size*.12
 }
 let wide=0
 for(const child of node.childNodes)wide+=write(c,child,x+wide,y,size,paint)
 return wide
}
const FONT='"Anek Tamil", Arial, sans-serif',ROW=172
function draw(d){
 const active=d.active,opts=d.options.length>0
 const all=opts?d.options:d.lines
 const index=all.findIndex(row=>row.id===active?.line)
 const end=index<0?all.length:Math.min(all.length,Math.max(3,index+2))
 const rows=all.slice(Math.max(0,end-3),end)
 const key=JSON.stringify([rows.length?0:Math.floor((d.level||0)*8),rows,d.state,d.status,active,d.names])
 if(stamp===key)return
 stamp=key
 const c=dc
 c.fillStyle='#101e29';c.fillRect(0,0,1152,648)
 c.fillStyle='#ffca86';c.font='700 42px '+FONT;c.fillText('Kannakku',58,76)
 c.textAlign='right';c.font='600 32px '+FONT;c.fillStyle='#aaf3dc'
 c.fillText((d.state==='listening'?'●  ':'')+(d.status||''),1092,73)
 c.textAlign='left';c.fillStyle='#48606b';c.fillRect(58,108,1034,2)
 if(!rows.length){
 c.fillStyle='#ffce8d'
 for(let i=0;i<43;i++){let h=(104+66*(d.level||0))*Math.pow(Math.sin(i*.075),2)*(.35+.65*Math.abs(Math.cos(i*.43)));c.fillRect(224+i*16,370-h,6,2*h+6)}
 }
 for(let [i,l] of rows.entries()){
 const y=238+i*ROW,lit=active?.line===l.id
 const color=l.status==='check'?'#ffa38d':l.status==='ok'?'#98efd1':'#f6f4ee'
 c.fillStyle=lit?'#223844':'#162935';c.beginPath();c.roundRect(42,y-112,1068,ROW-12,16);c.fill()
 if(lit||l.status==='check'){c.fillStyle=lit?'#ffd291':color;c.fillRect(42,y-92,8,120)}
 c.fillStyle='#c0d4db';c.font='600 38px '+FONT;c.fillText(l.status==='ask'?'':String(l.id),74,y-18)
 const sides=[drawMaths(l.left),document.createTextNode(l.sign||'='),drawMaths(l.right)],size=104
 const widths=sides.map(side=>write(c,side,0,0,size)),gap=26
 const fit=Math.min(1,690/(widths.reduce((a,b)=>a+b)+2*gap))
 c.save();c.translate(l.status==='ask'?84:134,y);c.scale(fit,fit)
 let x=0
 for(let j=0;j<3;j++){
 const match=lit&&active.side===['left','equals','right'][j]
 if(match){c.fillStyle='#ffcf92';c.beginPath();c.roundRect(x-13,-104,widths[j]+26,142,12);c.fill()}
 c.fillStyle=match?'#0c1722':color;write(c,sides[j],x,0,size,true);x+=widths[j]+gap
 }
 c.restore()
 c.fillStyle=l.status==='ask'?'#ffd49b':color;c.font='700 42px '+FONT;c.textAlign='right'
 const name=d.names?.[l.status==='ask'?['first','second'][i]:l.status]||''
 c.fillText(({check:'!  ',ok:'✓  '}[l.status]||'')+name,1084,y-18,250);c.textAlign='left'
 }
 c.fillStyle=sheen;c.fillRect(0,0,1152,648)
 display.needsUpdate=true
}
document.fonts.load('600 32px "Anek Tamil"').then(()=>stamp='').catch(()=>{})
// The light in the room moves to the ear that hears: left side on the left, right side on the right.
const ears=light(0,1.32,.02,0xffc07a,0,2.4),EAR={left:-.62,right:.62}
let ear=0,shine=0
function hear(d,dt){
 const speaks=d.state==='speaking'&&!d.quiet
 ear+=((EAR[d.active?.side]||0)-ear)*(1-Math.exp(-dt*7))
 shine+=((speaks?.5+Math.min(1,(d.level||0)*2.2)*2.6:0)-shine)*(1-Math.exp(-dt*11))
 ears.position.x=ear;ears.intensity=shine
}
let rise=0
function resize(){let w=innerWidth,h=innerHeight;r.setPixelRatio(Math.min(1.5,devicePixelRatio,Math.sqrt(2100000/(w*h))));r.setSize(w,h,false);camera.clearViewOffset();rise=0;camera.aspect=w/h;camera.updateProjectionMatrix();next=0}
resize();addEventListener('resize',resize);addEventListener('pointermove',e=>{if(e.pointerType==='mouse')mouse=[e.clientX/innerWidth-.5,e.clientY/innerHeight-.5]})
r.shadowMap.needsUpdate=true
let first=true,arriving=true,slow=0,prev=0
function loop(now){
 requestAnimationFrame(loop)
 const d=window.study
 if(d.hidden||d.lite||document.hidden)return
 let dt=Math.min(.1,(now-last)/1000)
 if(now<next&&lastStep===d.view)return
 lastStep=d.view;next=now+(d.quiet?140:30);last=now
 if(!first&&now-prev>95&&now-prev<600){slow++;if(slow===7)r.setPixelRatio(Math.min(.85,r.getPixelRatio()));if(slow===20)r.setPixelRatio(.65)}
 prev=now
 const mobile=camera.aspect<.95||innerWidth<=740
 const angles=mobile?{home:[-1.37,1.37,2.72,.042,.76,.1],student:[-1.03,1.29,.18,0,1.026,.52],monitor:[-.86,1.16,1.34,-.03,1.06,-.16,43,.2]}:{home:[-1.42,1.46,1.91,-.509,1.07,-.10],student:[-.80,1.31,.21,-.09,1.15,.31],monitor:[-.49,1.18,.928,-.278,1.052,-.158]}
 const a=angles[d.view]||angles.home
 // It comes in slowly once, then moves quickly when somebody presses a button.
 if(d.view!=='home')arriving=false
 const alpha=d.quiet?1:1-Math.exp(-dt*(arriving?1.5:4.6))
 dest.fromArray(a);look.fromArray(a,3)
 if(first){camera.position.copy(dest).add(V(-.16,.1,.62));target.copy(look)}
 if(!d.quiet){dest.x+=mouse[0]*.055;dest.y-=mouse[1]*.05}
 camera.position.lerp(dest,alpha);target.lerp(look,alpha);camera.lookAt(target)
 // On a phone the monitor moves up, so the words below it have room. Shifting the picture does not tilt the screen.
 const fov=a[6]||(d.view==='monitor'?39*Math.max(1,1.52/camera.aspect):39),up=a[7]||0
 if(Math.abs(camera.fov-fov)>.05||Math.abs(rise-up)>.001){
 camera.fov+=(fov-camera.fov)*alpha;rise+=(up-rise)*alpha
 camera.setViewOffset(innerWidth,innerHeight,0,rise*innerHeight,innerWidth,innerHeight)
 }
 if(!d.quiet)head.quaternion.copy(base).multiply(new T.Quaternion().setFromEuler(new T.Euler(.011*Math.sin(now*.0014),.023*Math.sin(now*.00094),.008*Math.sin(now*.0016))))
 breathe(now,d)
 hear(d,dt)
 draw(d)
 r.render(scene,camera)
 if(first){document.body.classList.add('loaded3d');performance.mark('study-ready');first=false}
}
requestAnimationFrame(loop)


