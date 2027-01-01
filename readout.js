// Speak short, individually paced observations. Never auto-play a new selection.
let piper=__VOICE_SERVICE__
// A tab can outlive the short-lived speech worker. Ask the same local app
// for a fresh session without reloading the catalog or losing the selection.
function reconnect(signal){
 return new Promise((resolve,reject)=>{
   const frame=document.createElement('iframe')
   frame.hidden=true
   const origin=parent.location.origin
   const timeout=setTimeout(()=>finish(null),20000)
   function finish(service){
     clearTimeout(timeout)
     window.removeEventListener('message',receive)
     signal.removeEventListener('abort',cancel)
     frame.remove()
     if(service){piper=service;resolve()}else reject(Error('Service offline'))
   }
   function cancel(){finish(null)}
   function receive(event){
     if(event.origin!==origin||event.source?.parent!==frame.contentWindow)return
     const service=event.data?.voiceService
     if(/^http:\/\/127\.0\.0\.1:\d+\/speak$/.test(service?.endpoint)&&service.key)finish(service)
   }
   window.addEventListener('message',receive)
   signal.addEventListener('abort',cancel,{once:true})
   frame.src=origin+'/?voice_reconnect=1&embed=true'
   document.body.append(frame)
 })
}
const recordings=new Map()
const synth=window.speechSynthesis
let report=null, speechTimer=0
const units={'R⊕':'Earth radii','M⊕':'Earth masses','M☉':'solar masses','R☉':'solar radii',
 'L☉':'solar luminosities',ly:'light years',AU:'astronomical units',K:'kelvin',d:'days',
 h:'hours',km:'kilometers',Hz:'hertz','°':'degrees'}
function spoken(value){
 return String(value).replace(/Sol \(Sun\)/g,'Sol, the Sun')
  .replace(/TRAPPIST-1\s*([b-h])?\b/gi,(_,letter)=>'Trappist one'+(letter?' '+letter.toUpperCase():''))
  .replace(/\b(TIC|KIC|Gaia DR3)\s+(\d+)/g,(_,id,num)=>id+' '+num.split('').join(' '))
  .replace(/Sagittarius A\*/g,'Sagittarius A star')
  .replace(/\b(NGC|PSR|TOI|TIC|KIC|HD|IC)(?=[ -])/g,x=>x.split('').join(' '))
  .replace(/([a-z])-(?=\d)/gi,'$1 ')
  .replace(/(\d)\s+(M☉|R☉|L☉|R⊕|M⊕|ly|AU|K|d|h|km|Hz|°)$/u,(_,n,unit)=>n+' '+units[unit])
}
function briefing(o){
 const f=o.fields
 const sol=o.name==='Sol (Sun)'
 const lines=sol?['Sol, the Sun, is our home system star.','A main sequence star of spectral class G two V.']:
   [spoken(o.name)+'.','Classification, '+o.kind+'.']
 if(o.host)lines.push(o.host==='Sol (Sun)'?'Host star, Sol.':'Host star, '+spoken(o.host)+'.')
 const massType={'Mass':'Measured mass','Msini':'Minimum mass','M-R relationship':'Mass estimated from radius','Msin(i)/sin(i)':'Inclination-corrected mass'}[f['Mass basis']]
 const named=new Set([o.name,o.host,f.Identifier,f['Planet name'],f.Designation,...o.note.split(',')].filter(Boolean).map(norm))
 if(f.Messier){named.add(norm(f.Messier));named.add('messier'+f.Messier.slice(1))}
 if(sol||o.host==='Sol (Sun)')for(const word of ['Solar System','Sun','Sol','Home System Star'])named.add(norm(word))
 const labels={'Equilibrium temp':'Equilibrium temperature','Orbit':'Orbital semi-major axis',
   'Discovery year':'Year of discovery','Mass basis':'Mass determination','Epoch (JD)':'Epoch, Julian date'}
 for(const [label,value] of Object.entries(f)){
   let text=spoken(value),key=labels[label]||label
   if(sol){
     if(label==='Temperature')key='Surface temperature'
     if(['Spectral class','Radius','Luminosity'].includes(label))continue
     if(label==='Mass'){
       lines.push('Its mass, radius and luminosity each define one solar unit.')
       continue
     }
     if(label==='Distance'){lines.push('Mean distance from Earth, one astronomical unit.');continue}
   }
   if(label==='Mass estimate'&&massType)key=massType
   if(label==='Mass basis'&&massType&&f['Mass estimate'])continue
   if(label==='Designation'&&o.name.split(' ')[0]===value)continue
   if(label==='RA'||label==='Dec'){
     key=label==='RA'?'Right ascension':'Declination'
     if(value.includes(':')){
       const [a,b,c]=value.split(':')
       text=a+(label==='RA'?' hours, ':' degrees, ')+b+' minutes, '+c+' seconds'
     }
   }
   lines.push(key+', '+text+'.')
 }
 if(o.note&&!sol)lines.push('Notes. '+spoken(o.note))
 const aliases=[]
 for(const a of o.aliases.split('|').map(a=>a.trim()).filter(Boolean)){
   const id=norm(a).replace(/^(ngc|ic)0+(?=\d)/,'$1')
   if(named.has(id)||!id)continue
   if(/^(eps Eri|Proxima Cen|51 Peg|55 Cnc)( [a-z])?$/i.test(a))continue
   if(o.group==='Objects'&&norm(o.name).includes(id))continue
   named.add(id)
   aliases.push(spoken(a))
 }
 for(let i=0;i<aliases.length;i+=3){
   lines.push((i===0?'Other identifiers, ':'')+aliases.slice(i,i+3).join('; ')+'.')
 }
 const source=o.source.replace('PSCompPars','composite planetary parameters')
  .replace('SBDB','Small Body Database').replace('JPL','J P L')
  .replace('TOI','objects of interest').replace('KOI','objects of interest')
  .replace('OpenNGC','Open N G C').replace(/[·/]/g,',')
 lines.push('Source, '+source+'.')
 return lines
}
function pauseAfter(lines,index){
 // index points to the next item. Allow a longer beat between sections.
 if(index>=lines.length)return 0
 if(index===1)return 580
 if(index===2)return 480
 if(/^(Notes|Source|Distance|Right ascension|Detection|Survey|Orbital period)/.test(lines[index]))return 500
 if(lines[index].startsWith('Other identifiers'))return 360
 return 290
}
function preference(key,value){
 try{
   if(value!==undefined)localStorage.setItem('astro-'+key,value)
   return localStorage.getItem('astro-'+key)
 }catch{return null}
}
function stopReport(){
 const old=report
 report=null
 clearTimeout(speechTimer)
 if(old){
   old.controller?.abort()
   if(old.audio){
     old.audio.onended=null
     old.audio.pause()
     URL.revokeObjectURL(old.audio.src)
   }else{
     synth.cancel()
     if(synth.paused)synth.resume()
   }
   old.reset()
 }
}
function audioControls(o){
 const panel=el('div','','audioPanel'), controls=el('div','','audioRow')
 const play=button('▶ Play Audio',toggle), stop=button('Stop',stopReport)
 play.id='playAudio';stop.id='stopAudio';stop.hidden=true
 const options=el('details',''),summary=el('summary','Voice')
 const voice=el('select',''),rate=el('select',''),status=el('span','','audioStatus')
 status.setAttribute('role','status')
 voice.setAttribute('aria-label','Readout voice')
 rate.setAttribute('aria-label','Reading pace')
 for(const [speed,label] of [['0.8','Slow'],['0.94','Measured'],['1','Normal'],['1.15','Brisk']])
   rate.add(new Option(label,speed))
 rate.value=preference('pace')||'0.94'
 rate.onchange=()=>preference('pace',rate.value)
 voice.onchange=()=>{preference('voice',voice.value);pitch.disabled=voice.value==='piper'}
 function voices(){
   const available=(synth?.getVoices()||[]).filter(v=>v.localService&&/^en[-_]/i.test(v.lang))
   const preferred=available.find(v=>/Zira|Samantha|Serena/i.test(v.name))||
     available.find(v=>/Victoria|Karen|Hazel|Moira|Linda|Fiona/i.test(v.name))
   const previous=voice.options.length?voice.value:preference('voice')
   voice.replaceChildren(new Option('System'+(preferred?' · '+preferred.name:''),''))
   if(piper)voice.prepend(new Option('Federation computer · A','piper'))
   for(const v of available)voice.add(new Option(v.name,v.voiceURI))
   const saved=previous
   voice.value=available.some(v=>v.voiceURI===saved)?saved:(piper&&saved!==''?'piper':'')
   pitch.disabled=voice.value==='piper'
   return available.find(v=>v.voiceURI===voice.value)||preferred||available[0]
 }
 const pitch=el('select','')
 pitch.setAttribute('aria-label','Voice pitch')
 for(const [value,label] of [['0.8','Lower register'],['0.92','Warm register'],['1','Natural pitch'],['1.08','Higher register']])
   pitch.add(new Option(label,value))
 pitch.value=preference('pitch')||'0.92'
 pitch.onchange=()=>preference('pitch',pitch.value)
 const preview=button('Preview voice',()=>toggle(true))
 const file=el('input',''),load=el('button','Use recording')
 file.type='file';file.hidden=true;file.accept='audio/*'
 const note=el('p','')
 function recordingLabel(){
   const clip=recordings.get(o)
   note.textContent=clip?'Local report · '+clip.name:'Optional. Choose a spoken report for this object only. It stays in this tab until reload.'
   load.textContent=clip?'Remove recording':'Use recording'
 }
 load.onclick=()=>{
   if(recordings.delete(o))recordingLabel()
   else file.click()
 }
 file.onchange=()=>{
   if(file.files.length)recordings.set(o,file.files[0])
   file.value=''
   recordingLabel()
 }
 recordingLabel()
 options.append(summary,voice,rate,pitch,preview,load,file,note)
 options.ontoggle=()=>{if(options.open)voices()}
 controls.append(play,stop,options)
 panel.append(controls,status)
 function reset(){
   play.textContent='▶ Play Audio';stop.hidden=true;status.textContent=''
   preview.disabled=load.disabled=voice.disabled=rate.disabled=false
   pitch.disabled=voice.value==="piper"
 }
 function toggle(sample=false){
   const clip=sample===true?null:recordings.get(o)
   if(!clip&&voice.value!=='piper'&&(!synth||!window.SpeechSynthesisUtterance)){
     status.textContent='Speech unavailable. Open in a browser with text-to-speech support.'
     return
   }
   if(report){
     const r=report
     r.paused=!r.paused
     play.textContent=r.paused?'▶ Resume':'Ⅱ Pause'
     if(r.audio){
       if(r.paused)r.audio.pause()
       else if(r.audio.src&&!r.loading&&!r.audio.ended){
         status.textContent=r.caption||status.textContent
         r.audio.play().catch(r.failed)
       }
     }else if(r.paused){clearTimeout(speechTimer);synth.pause()}
     else{synth.resume();if(!r.utterance)r.next()}
     return
   }
   const speaker=voices()
   const lines=sample===true?briefing(o).slice(0,2):briefing(o)
   const r={paused:false,index:0,lines,reset,next,failed,utterance:null}
   report=r
   play.textContent='Ⅱ Pause';stop.hidden=false
   preview.disabled=load.disabled=pitch.disabled=voice.disabled=rate.disabled=true
   if(clip){
     r.audio=new Audio(URL.createObjectURL(clip))
     status.textContent='Local report · '+clip.name
     r.audio.onended=()=>{if(r===report)stopReport()}
     r.audio.play().catch(failed)
     return
   }
   if(piper&&voice.value==='piper'){
     r.audio=new Audio()
     r.controller=new AbortController()
     const pace={'0.8':1.32,'0.94':1.17,'1':1.04,'1.15':.93}[rate.value]||1.17
     // Render a short introduction first. Prepare one observation ahead.
     async function render(text){
       for(let attempt=0;attempt<2;attempt++){
         const controller=new AbortController()
         const cancel=()=>controller.abort()
         r.controller.signal.addEventListener('abort',cancel,{once:true})
         const timer=setTimeout(cancel,30000)
         try{
           const response=await fetch(piper.endpoint,{method:'POST',signal:controller.signal,
             headers:{'X-Voice-Key':piper.key,'Content-Type':'application/json'},
             body:JSON.stringify({text,pace})})
           if(!response.ok)throw Error('Voice unavailable')
           const blob=await response.blob()
           if(blob.size<45)throw Error('No audio')
           return blob
         }catch(error){
           if(report!==r||attempt>0)throw error
           if(r.loading)status.textContent='Reconnecting to the local voice…'
           await reconnect(r.controller.signal)
         }finally{
           clearTimeout(timer)
           r.controller.signal.removeEventListener('abort',cancel)
         }
       }
     }
     async function advance(){
       if(report!==r)return
       if(r.index===lines.length){stopReport();return}
       r.loading=true
       status.textContent='Preparing local readout…'
       try{
         const blob=await (r.upcoming||render(lines[r.index]))
         if(report!==r)return
         if(!blob)throw Error('Voice unavailable')
         if(r.audio.src)URL.revokeObjectURL(r.audio.src)
         r.audio.src=URL.createObjectURL(blob)
         r.loading=false
         r.caption=(r.index+1)+' / '+lines.length+' · '+lines[r.index++]
         status.textContent=r.caption
         if(report===r&&r.index<lines.length)r.upcoming=render(lines[r.index]).catch(()=>null)
         if(!r.paused)await r.audio.play()
       }catch(error){failed(error)}
     }
     r.audio.onended=()=>{speechTimer=setTimeout(advance,pauseAfter(lines,r.index))}
     advance()
     return
   }
   function failed(error){
     if(report!==r)return
     if(error?.name==='AbortError'&&r.paused)return
     if(error?.name==='NotAllowedError'&&r.audio){
       r.paused=true
       play.textContent='▶ Resume'
       status.textContent='Audio ready. Press Resume to allow playback.'
       return
     }
     stopReport()
     status.textContent=!clip&&voice.value==='piper'?'Could not reach Fedcomp. Check the local app or choose a system voice.':clip?'Unable to play this recording. Try a WAV or MP3 file.':'Voice unavailable. Install an English system voice or try another browser.'
   }
   function next(){
     if(r!==report||r.paused)return
     if(r.index===r.lines.length){stopReport();return}
     const original=r.lines[r.index++]
     const phrase=new SpeechSynthesisUtterance(original.replace(/\bAntares\b/gi,'Ant-air-eez'))
     r.utterance=phrase
     phrase.lang=speaker?.lang||'en-US'
     if(speaker)phrase.voice=speaker
     phrase.rate=Number(rate.value);phrase.pitch=Number(pitch.value)
     status.textContent=r.index+' / '+r.lines.length+' · '+original
     phrase.onerror=failed
     phrase.onend=()=>{
       if(report!==r)return
       r.utterance=null
       if(!r.paused)speechTimer=setTimeout(next,pauseAfter(lines,r.index))
     }
     try{synth.speak(phrase)}catch{failed()}
   }
   next()
 }
 voices()
 return panel
}
window.addEventListener('pagehide',stopReport)
