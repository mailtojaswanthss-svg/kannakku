window.study={lines:[],options:[],state:'ready',msg:'',view:'home',hidden:false,quiet:matchMedia('(prefers-reduced-motion:reduce)').matches}
;(()=>{
const d=study,el=$('cinema'),panel=$('response'),output=$('liveText'),buttons=$('answers'),form=$('studioForm'),entry=$('entry'),prefs=$('prefs')
// Teacher links, bookmarks and the accessible notebook keep their original entry point.
if(new URLSearchParams(location.search).has('notebook') || location.hash){
 d.hidden=true
 return
}
const paths={
 wave:'M3 10v4m4-9v14m5-17v20m5-16v12m4-8v4',
 settings:'M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7ZM13 15h4v4h-4Z',
 book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
 mic:'M9 5a3 3 0 1 1 6 0v7a3 3 0 1 1-6 0ZM5 11a7 7 0 0 0 14 0m-7 7v4',
 play:'M8 5v14l11-7Z',stop:'M6 6h12v12H6Z',close:'M6 6l12 12M6 18 18 6',
 home:'M3 11l9-8 9 8v10h-6v-7H9v7H3Z',keys:'M2 5h20v14H2ZM6 9h.2M10 9h.2M14 9h.2M18 9h.2M6 12h.2M10 12h.2M14 12h.2M18 12h.2M8 15h8',
 repeat:'M4 10a8 8 0 1 1 1 7M4 4v6h6',undo:'M9 5l-6 6 6 6M4 11h9q7 0 7 8',
 why:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M9 9a3 3 0 1 1 4 3q-1 .5-1 2m0 3h.1',
 down:'M12 4v16m-7-7 7 7 7-7',
 next:'M4 12h16m-7-7 7 7-7 7',send:'M3 4l18 8-18 8 3-8ZM6 12h13',
 sound:'M3 9h4l5-4v14l-5-4H3Zm13 0q3 3 0 6m3-9q6 6 0 12',
 motion:'M3 7h14m-9 5h13M3 17h12',feather:'M4 20 16 8m-9 9V9l5-5a5.7 5.7 0 0 1 8 8l-5 5Z',
 sun:'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0'}
function icon(b,name){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path')
 for(let [k,v] of Object.entries({'aria-hidden':true,width:19,height:19,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round'}))svg.setAttribute(k,v)
 path.setAttribute('d',paths[name]);svg.append(path);b.querySelector('svg')?.remove();b.prepend(svg)
}
document.querySelectorAll('#cinema [data-icon],#tour [data-icon]').forEach(b=>icon(b,b.dataset.icon))
let demo=null,controller,serial=0,held='home',navWas=false,lastBook,exampleIndex=0,previous='',roomPromise,latest=[],playID=0
const inputs=[...EXAMPLE,...AND_THEN] // the same example as in the notebook, from story.js
const english=()=>language===ENGLISH
// Every other language uses only words that the notebook already has.
const say=(en,name)=>english()?en:words(name)
const text=parts=>parts?.map(x=>x.text).join(' ')||''
function sync(book,msg,spans){
 lastBook=book
 const eq=(id,x,status)=>({id,left:x.left,right:x.right,line:x.left+' = '+x.right,status})
 d.lines=book.lines.map(x=>eq(x.id,x.meaning,x.status))
 d.options=(book.pending?.options||[]).map((x,i)=>eq(i+1,x,'ask'))
 d.msg=msg
 d.names=Object.fromEntries(['start','ok','check','unverified','first','second','lines'].map(name=>[name,words(name)]))
 if(output.textContent.trim()!==msg.trim()){
 output.lang=document.documentElement.lang
 output.classList.toggle('long',msg.length>(english()?85:60))
 output.replaceChildren(...(spans||[msg]))
 output.scrollTop=0
 }
 $('doc').textContent=demo?say('Example','playExample')+' '+(exampleIndex+1)+' / '+inputs.length:d.options.length?say('Choose a meaning','photoQuestion'):!d.lines.length?'':english()?d.lines.length+(d.lines.length===1?' line':' lines'):words('lines')+': '+d.lines.length
}
// The part that is being said lights up in the reply. A side of the equation is a solid block, as in the notebook.
function light(part,index){
 const spans=[...output.querySelectorAll('span')]
 spans.forEach((span,i)=>{
 const on=i===index&&span.textContent===part?.text,side=on&&part.side!=='centre'
 span.classList.toggle('lit',side);span.classList.toggle('now',on&&!side)
 if(on&&output.scrollHeight>output.clientHeight)output.scrollTop=span.offsetTop-output.offsetTop-20
 })
}
// Follow the same audio boundaries as the existing notebook, including "read all".
const play=sound.play
sound.play=async(parts,question,callback)=>{
 const run=++playID
 let line=0
 if(!d.hidden&&parts.length)latest=parts
 try{return await play(parts,question,i=>{
 callback?.(i)
 if(d.hidden||run!==playID)return
 light(parts[i],i)
 const part=parts[i],named=part.text.match(/(?:line|லைன்|लाइन|లైన్|ലൈൻ|লাইন|ओळ|લાઇન|લਾਈਨ|ଲାଇନ)\s*(\d+)/i)
 if(named)line=Number(named[1])
 const side=part.side==='centre'&&parts[i+1]?.side==='right'&&!named?'equals':part.side
 if(d.options.length&&part.side==='left')line=Math.min(2,parts.slice(0,i+1).filter(x=>x.side==='left').length)
 d.active={line:line||notebook.lines.at(-1)?.id,side,phrase:part.text}
 })}finally{if(run===playID){d.active=null;light()}}
}
function move(view){d.view=view}
function lock(v){held=v;move(v)}
function show(){el.classList.add('engaged');panel.hidden=false}
function add(label,fn,symbol,advance=false){
 const b=document.createElement('button');b.textContent=label;b.onclick=fn
 if(symbol)icon(b,symbol);if(advance)b.className='advance';buttons.append(b);return b
}
// The two meanings, drawn as real fractions, with the words to say: first, second or no.
function offer(answer){
 d.options.forEach((meaning,i)=>{
 const name=i?'second':'first',b=choice(name,words(name),meaning)
 delete b.dataset.say;b.classList.add('option');b.onclick=()=>answer(name);buttons.append(b)
 })
 add(words('no'),()=>answer('no'))
}
function answerControls(){
 buttons.replaceChildren()
 if(d.options.length){
 if(form.contains(document.activeElement))output.focus({preventScroll:true})
 typing(false);offer(submit);return // the choice needs the room
 }
 if(notebook.pending){add(words('yes'),()=>submit('yes'));add(words('no'),()=>submit('no'));return}
 if(notebook.lines.length){add(words('why'),()=>submit('why'),'why');add(words('undo').replace(/\u200b/g,''),()=>submit('undo'),'undo');add(words('readAll'),()=>submit('read all'),'sound')}
}
function halt(){
 serial++;playID++;controller?.abort();controller=null;demo=null;d.active=null;cancelRecording();stopVoice();sound.stop();buttons.replaceChildren();previous='';d.state='ready'
}
function typing(v){form.hidden=!v;$('typeBtn').setAttribute('aria-expanded',v)}
function home(){
 halt();refresh();lock('home');el.classList.remove('engaged');panel.hidden=true;typing(false);prefs.close()
 latest=[];sync(notebook,'');$('home').focus({preventScroll:true});scrollTo(0,0);follow();tick()
}
function open(nav=false){
 halt();d.hidden=true;el.hidden=true;$('native').hidden=false;$('returnStudio').hidden=false
 window.dispatchEvent(new Event('resize'));aimCamera();scrollTo(0,0)
 $(nav?'voice-nav':'talk').focus({preventScroll:true})
 if(nav)$('voice-nav').click()
}
$('returnStudio').onclick=()=>{window.helpDesk?.end();window.voiceNote?.cancel();$('demo-tamil').pause();$('note-sound').pause();d.hidden=false;el.hidden=false;$('native').hidden=true;$('returnStudio').hidden=true;home()}
$('home').onclick=$('restore').onclick=home
$('openBook').onclick=$('enter').onclick=()=>open()
$('navigate').onclick=()=>open(true)
function cancel(){
 halt();sync(notebook,say('Stopped. Speak again or type a line.','stopped'));answerControls();show();previous=state;latest=[];tick()
}
window.addEventListener('keydown',e=>{
 if(d.hidden||prefs.open)return
 if(e.target===entry&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.stopImmediatePropagation();return}
 if(e.altKey&&e.key.toLowerCase()==='v'){e.preventDefault();e.stopImmediatePropagation();open(true);return}
 if(e.key==='Escape'){e.stopImmediatePropagation();if(busy())cancel();else home();return}
 if(e.key===' '&&e.target===document.body&&scrollY<innerHeight/2){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)$('tryVoice').click()}
},true)
function busy(){return !!(controller||pendingPost||micRequest||state!=='ready'||going||d.state!=='ready')}
for(let [id,v] of [['tryVoice','student'],['hear','monitor']]){
 let b=$(id)
 for(let ev of ['focus','pointerenter'])b.addEventListener(ev,()=>{if(!busy())move(v)})
 for(let ev of ['blur','pointerleave'])b.addEventListener(ev,()=>{if(!busy())move(held)})
}
$('cancelTurn').onclick=cancel
$('tryVoice').onclick=()=>{
 if(demo&&d.state==='thinking'){cancel();return}
 if(!demo&&['listening','starting','thinking'].includes(state)){if(state==='listening'){lock('monitor');pressTalk()}else cancel();return}
 halt();typing(false);show();lock('student');sync(notebook,say('Requesting the microphone…','wait'));pressTalk();tick()
}
function submit(q){
 if(!q.trim())return
 const refocus=buttons.contains(document.activeElement)
 halt();show();lock('monitor');sync(notebook,say('Working…','wait'));sendText(q);tick()
 if(refocus)output.focus({preventScroll:true})
}
$('typeBtn').onclick=()=>{if(!form.hidden){typing(false);return}halt();show();lock('monitor');typing(true);sync(notebook,text(reply)||say('Ready for your first line.','type'),reply.length?replyWords(reply):null);answerControls();previous=state;entry.focus()}
form.onsubmit=e=>{
 e.preventDefault()
 if(!entry.value.trim())return
 // On a phone the keyboard would cover the reply.
 if(matchMedia('(max-aspect-ratio:95/100),(max-width:740px)').matches){typing(false);$('typeBtn').focus({preventScroll:true})}
 submit(entry.value)
 entry.value=''
}
$('hear').onclick=()=>{if(busy())return;halt();demo=emptyNotebook();exampleIndex=0;typing(false);show();lock('monitor');example()}
let snapshot,said
async function example(replay=false,line=inputs[exampleIndex]){
 const token=++serial,idx=exampleIndex
 if(!replay){snapshot=demo;said=line}
 buttons.replaceChildren();sound.stop();sound.wake();sync(snapshot,'“'+said+'”')
 const f=new FormData();f.set('text',said);f.set('language',language);f.set('notebook',JSON.stringify(snapshot))
 controller=new AbortController();let abort=controller
 const timer=setTimeout(()=>abort.abort(),25000)
 d.state='thinking';tick()
 try{
 // The student has a voice of its own, so you can tell who is talking.
 if(voice==='kannakku'&&AND_THEN.includes(said)){d.state='speaking';await sound.play([{text:said,language:'student',side:'centre'}],false,()=>{})
 if(token!==serial)return
 d.state='thinking'}
 const r=await fetch('/api/turn',{method:'POST',body:f,signal:abort.signal}),a=await r.json()
 if(token!==serial)return
 if(!r.ok||!a.notebook)throw Error(say(a.error||'Could not check the example.','service'))
 demo=a.notebook;sync(demo,text(a.say),replyWords(a.say));latest=a.say
 let result
 if(voice==='kannakku'){d.state='speaking';result=await sound.play(a.say,!!demo.pending,()=>{})
 if(token!==serial)return
 if(result==='failed')output.append(' '+say('Audio unavailable. Read the reply above.','noVoice'))}
 const next=()=>{exampleIndex++;example()}
 if(d.options.length)offer(answer=>example(false,answer))
 // It plays by itself. With a screen reader, or without sound, each step waits for a button.
 else if(idx<inputs.length-1){if(result==='done')return next();const sign=['next','why','next','next'][idx];add(say(['Try a mistaken step','Ask why','Correct line 2','Hear two meanings'][idx],sign),next,sign,true)}
 else add(say('Try your own equation','yourTurn'),()=>$('typeBtn').click(),'keys',true)
 }catch(e){if(token===serial){sync(demo,e.name==='AbortError'?say('Timed out. Please retry.','service'):e.message);add(say('Retry','again'),()=>example(true),'repeat')}}
 finally{clearTimeout(timer);if(token===serial){controller=null;d.state='ready';tick();if(document.activeElement===document.body)buttons.firstChild?.focus({preventScroll:true})}}
}
$('again').onclick=()=>{if(demo)example(true);else if(voice==='reader'){output.textContent='';requestAnimationFrame(()=>output.textContent=d.msg)}else submit('repeat')}
$('studioLanguage').innerHTML=$('language').innerHTML
function pressed(b,on){(b.nodeType?b:$(b)).setAttribute('aria-pressed',on)}
for(const node of document.querySelectorAll('[data-studio]'))node.dataset.english=node.textContent
// The numbers are places in HELP (words.js), which has the same order in every language.
const PHRASES=[['To look back',0,1,2,14],['To find a mistake',3,4,5,6],['To get help',12,7,13,11],['To practise',8,15,9,10]]
function translate(){
 el.lang=webName(language);el.classList.toggle('other',!english())
 for(const node of document.querySelectorAll('[data-studio]'))node.textContent=say(node.dataset.english,node.dataset.studio)
 $('navigate').textContent=document.querySelector('[data-voice-nav]').textContent=$('voice-nav').textContent
 $('phrase-list').replaceChildren(...PHRASES.map(([title,...all])=>{
 const box=document.createElement('div'),name=document.createElement('h3'),list=document.createElement('ul')
 name.className='en-only';name.textContent=title;list.append(...all.map(i=>$('help').children[i].cloneNode(true)));box.append(name,list);return box
 }))
 for(const b of $('tongue-list').children)pressed(b,b.value===language)
 $('studioLanguage').setAttribute('aria-label',words('language'))
 $('typeBtn').setAttribute('aria-label',say('Type instead','type'))
 $('returnStudio').lang=ENGLISH;$('returnStudio').textContent=english()?'← Return to the study':'← Kannakku'
}
function refresh(){
 translate()
 output.setAttribute('aria-live',voice==='reader'?'polite':'off')
 $('studioLanguage').value=language
 pressed('handsBtn',handsFree);pressed('readerBtn',voice==='reader')
 $('handsBtn').disabled=voice==='reader';$('navigate').disabled=voice==='reader'
}
// ---- the tour, under the first screen (tour.css)
const calm=()=>d.quiet?'auto':'smooth'
$('more-below').onclick=()=>{$('how').scrollIntoView({behavior:calm()});$('how-title').focus({preventScroll:true})}
// While you scroll, the camera goes to the computer, and its screen shows the same lines as the words.
const line=(id,left,right,status)=>({id,left,right,line:left+' = '+right,status})
const ASKED=line(1,'2x + 5','15','start'),WRONG=line(2,'2x','20','check'),FIXED=line(2,'2x','10','ok')
const SCENES=[[],[ASKED],[ASKED,WRONG],[ASKED,WRONG],[ASKED,FIXED]],steps=[...$('steps').children]
let scene=-1
function follow(){
 if(d.hidden||el.classList.contains('engaged'))return
 const box=$('how').getBoundingClientRect(),end=$('finish').getBoundingClientRect().top<innerHeight
 d.past=box.bottom<0&&!end
 const at=end?SCENES.length:box.top>innerHeight*.45?-1:Math.min(SCENES.length-1,Math.max(0,Math.floor(-box.top/(box.height-innerHeight)*SCENES.length)))
 if(at===scene)return
 scene=at
 const inside=at>=0&&!end
 el.classList.toggle('touring',inside)
 move(inside?'monitor':'home')
 if(at<0)sync(notebook,'')
 else d.lines=end?[ASKED,FIXED,line(3,'x','5','ok')]:SCENES[at]
 d.active=at===3?{line:1,side:'left'}:null
 steps.forEach((step,i)=>step.classList.toggle('now',i===Math.min(steps.length-1,Math.max(0,at))))
}
addEventListener('scroll',follow,{passive:true});addEventListener('resize',follow)
$('hear-all').onclick=()=>{scrollTo(0,0);$('hear').click();output.focus({preventScroll:true})}
for(const option of $('language').options){
 const b=document.createElement('button');b.value=option.value;b.lang=option.lang;b.textContent=option.textContent
 b.onclick=()=>{$('studioLanguage').value=b.value;$('studioLanguage').onchange({target:b})};$('tongue-list').append(b)
}
$('hear-sides').onclick=async()=>{
 if(busy())return
 halt();sound.wake()
 const mark=side=>{for(const part of $('sides').children)part.classList.toggle('on',part.dataset.side===side)}
 const parts=[['left','3 x plus 1'],['centre','equals'],['right','2 x plus 6.']].map(([side,text])=>({side,text,language:ENGLISH}))
 await play(parts,false,i=>mark(parts[i].side));mark()
}
for(const b of document.querySelectorAll('[data-start]'))b.onclick=()=>{
 const to=b.dataset.start
 if(to==='#voice-nav')return open(true)
 open()
 if(to==='teachers'){const box=$('make-link').closest('details');box.open=true;box.scrollIntoView();box.firstElementChild.focus({preventScroll:true})}
 else if(to!=='#talk')document.querySelector('#native '+to).click()
}
$('studioLanguage').onchange=e=>{halt();$('language').value=e.target.value;$('language').dispatchEvent(new Event('change',{bubbles:true}));home()}
$('access').onclick=()=>{refresh();prefs.showModal();$('access').setAttribute('aria-expanded','true')}
$('closePrefs').onclick=()=>prefs.close()
prefs.onclose=()=>{$('access').setAttribute('aria-expanded','false');$('access').focus({preventScroll:true})}
$('handsBtn').onclick=()=>{if(busy())cancel();handsFree=!handsFree;save();showPage();refresh()}
$('readerBtn').onclick=()=>{if(busy())cancel();const target=document.querySelector('[name=voice][value='+(voice==='reader'?'kannakku':'reader')+']');target.click();refresh()}
function toggle(id,init,fn){const b=$(id);let v=init;function update(){pressed(id,v);fn(v)}b.onclick=()=>{v=!v;update()};update()}
toggle('motionBtn',d.quiet,v=>{d.quiet=v;el.classList.toggle('still-life',v)})
toggle('strongBtn',false,v=>el.classList.toggle('strong',v))
toggle('simple',!!navigator.connection?.saveData||navigator.deviceMemory<=2||location.search.includes('lite'),v=>{el.classList.toggle('light',v);d.lite=v;if(!v)roomPromise??=import('./room.js').catch(()=>{el.classList.add('light');pressed('simple',true);d.lite=true})})
const g=$('spectrum').getContext('2d'),vals=Array(37).fill(0)
function tick(){
 if(document.hidden)return
 if(d.hidden){
 if(window.pilot?.active&&pilot.screen!=='home')navWas=true
 if(navWas&&window.pilot?.active&&pilot.screen==='home'){navWas=false;$('returnStudio').click()}
 if(!window.pilot?.active)navWas=false
 return
 }
 if(!demo){
 d.state=state
 if(previous!==state||lastBook!==notebook){
 previous=state
 if(state!=='ready')show()
 if(state==='listening'||state==='starting'){lock(state==='listening'||micRequest?'student':'monitor');sync(notebook,state==='listening'?say('Listening. Press again to finish.','talkName'):say(micRequest?'Starting microphone…':'Preparing…','wait'))}
 else if(state==='thinking'){lock('monitor');sync(notebook,say('Checking your words…','wait'))}
 else if(!panel.hidden){let msg=$('reply').textContent.trim()||text(reply)
 if(msg||notebook.lines.length){const spans=[...$('reply').childNodes].map(node=>node.cloneNode(true));sync(notebook,msg,spans.length?spans:null);answerControls();if(notebook.lines.length||notebook.pending)lock('monitor')}
 }
 }
 }
 const waits=d.state==='thinking'||d.state==='starting'
 const status=english()?{starting:'Starting',listening:'Listening',thinking:'Processing',speaking:'Speaking',ready:'Ready'}[d.state]:waits?words('wait'):''
 if($('phase').textContent!==status)$('phase').textContent=status
 d.status=status
 const label=english()?{listening:'Stop recording',thinking:'Cancel',starting:'Cancel',speaking:'Interrupt & talk'}[d.state]||'Try with your voice':words(waits||d.state==='listening'?'stop':'talk')
 const voiceLabel=$('tryVoice').querySelector('span')
 if(voiceLabel.textContent!==label||$('tryVoice').dataset.state!==d.state){
 voiceLabel.textContent=label;$('tryVoice').dataset.state=d.state
 icon($('tryVoice'),waits||d.state==='listening'?'stop':'mic')
 }
 el.classList.toggle('listening',d.state==='listening')
 const active=busy()
 $('again').disabled=active||!latest.length
 $('cancelTurn').disabled=!active
 $('again').hidden=$('again').disabled
 $('cancelTurn').hidden=!active
 $('restore').hidden=panel.hidden
 buttons.hidden=panel.hidden||active||!buttons.childElementCount
 $('hear').setAttribute('aria-disabled',String(active))

 if(!d.quiet&&!d.lite&&!d.past){
 let level=sound.level();d.level=level;el.style.setProperty('--level',level.toFixed(3));vals.shift();vals.push(level)
 g.clearRect(0,0,220,56);g.fillStyle='#ffd39b'
 vals.forEach((v,i)=>{let h=Math.min(52,4+v*75);g.fillRect(i*6,28-h/2,3,h)})
 }
}
$('native').hidden=true
el.hidden=false
addEventListener('hashchange',()=>{
 if(!d.hidden && new URLSearchParams(location.hash.slice(1)).has('q')) open()
})
refresh();sync(notebook,'');tick();setInterval(tick,85)
})()
