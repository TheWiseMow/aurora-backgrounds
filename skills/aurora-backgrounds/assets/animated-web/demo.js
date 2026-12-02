/* Local-only interactions. Imported files are never uploaded. */
const $=selector=>document.querySelector(selector);
const canvas=$('#aurora'), aurora=new Aurora(canvas);window.demo=aurora;
const history=[];
const presets={ambient:{speed:1,amplitude:.55},flow:{speed:3.5,amplitude:.7},expressive:{speed:5,amplitude:.9}};
const notice=message=>$('#notice').textContent=message;
function remember(){history.push(aurora.recipe());if(history.length>30)history.shift();$('#undo').disabled=false;}
function update(){
  $('#state').textContent=!aurora.ready||aurora.lost?'Static fallback · live rendering unavailable':aurora.media.matches?'Reduced motion · still artwork':aurora.paused||aurora.options.speed===0?'Paused · export this exact frame':'Flow · seed '+aurora.options.seed;
  $('#pause').textContent=aurora.paused?'Resume motion':'Pause motion';$('#pause').setAttribute('aria-pressed',String(aurora.paused));$('#seed-label').textContent=aurora.options.seed;
  $('#png').disabled=!aurora.ready||aurora.lost;
}
function syncControls(){
  for(const name of ['palette','speed','amplitude','grain','quiet'])$('#'+name).value=aurora.options[name];
  $('#speed-value').textContent=aurora.options.speed+'×';
  $('#preset').value=Object.keys(presets).find(k=>presets[k].speed===aurora.options.speed&&presets[k].amplitude===aurora.options.amplitude)||'custom';update();
}
canvas.addEventListener('aurorastate',update);syncControls();
$('#palette').onchange=e=>{remember();aurora.set({palette:e.target.value,colors:undefined});syncControls();};
$('#preset').onchange=e=>{if(presets[e.target.value]){remember();aurora.set(presets[e.target.value]);syncControls();}};
for(const name of ['speed','amplitude','grain','quiet']){
  $('#'+name).addEventListener('pointerdown',remember);
  $('#'+name).addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(e.key))remember();});
  $('#'+name).oninput=e=>{aurora.set({[name]:+e.target.value});syncControls();};
}
$('#pause').onclick=()=>aurora.pause(!aurora.paused);
$('#seed').onclick=()=>{remember();aurora.set({seed:(aurora.options.seed+1)%65536});};
document.querySelectorAll('[data-refine]').forEach(button=>button.onclick=()=>{
  remember();const o=aurora.options;
  if(button.dataset.refine==='calmer')aurora.set({amplitude:Math.max(0,o.amplitude*.7),softness:Math.min(1.8,o.softness+.15)});
  if(button.dataset.refine==='right')aurora.set({offsetX:Math.min(.5,o.offsetX+.08)});
  if(button.dataset.refine==='grain')aurora.set({grain:o.grain*.65});
  if(button.dataset.refine==='warmer'){
    const warm=[255,164,110];const colors=aurora.colors().map((hex,index)=>index===0?hex:'#'+[1,3,5].map((at,i)=>Math.round(parseInt(hex.slice(at,at+2),16)*.88+warm[i]*.12).toString(16).padStart(2,'0')).join(''));aurora.set({colors});
  }
  syncControls();notice('Refined the same seed. Undo restores the previous settings.');
});
$('#undo').onclick=()=>{if(history.length){aurora.restore(history.pop());syncControls();$('#undo').disabled=!history.length;notice('Previous composition restored.');}};
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('#save').onclick=()=>download(new Blob([JSON.stringify(aurora.recipe(),null,2)],{type:'application/json'}),'aurora-settings.json');
$('#load').onclick=()=>$('#recipe-file').click();
$('#recipe-file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>65536)throw Error('Settings files must be smaller than 64 KB');const data=JSON.parse(await file.text());const previous=aurora.recipe();aurora.restore(data);history.push(previous);$('#undo').disabled=false;syncControls();notice('Settings restored, including the saved animation moment.');}
  catch(error){notice('Could not import: '+error.message);}finally{e.target.value='';}
};
$('#png').onclick=async()=>{try{download(await aurora.snapshot(),'aurora-frame.png');notice('Exported the background frame. Interface overlays are excluded.');}catch(error){notice(error.message);}};
$('#heading').oninput=e=>$('#preview-title').textContent=e.target.value;
$('#copy').onclick=async()=>{try{await navigator.clipboard.writeText($('#command').textContent);notice('Install command copied.');}catch{notice('Select and copy the install command above.');}};
let screenURL=null,uploadGeneration=0;
$('#upload-screen').onclick=()=>$('#screen-file').click();
function clearScreen(){uploadGeneration++;if(screenURL)URL.revokeObjectURL(screenURL);screenURL=null;$('#reference').hidden=true;$('.screen-overlay').hidden=true;$('.ui').hidden=false;$('#overlay').checked=false;$('#overlay').disabled=true;$('#overlay-opacity').disabled=true;$('#clear-screen').disabled=true;$('#reference img').removeAttribute('src');$('.screen-overlay').removeAttribute('src');}
$('#clear-screen').onclick=clearScreen;
$('#screen-file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;const generation=++uploadGeneration;let url;
  try{if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>12*1024*1024)throw Error('Choose a PNG, JPEG or WebP under 12 MB');url=URL.createObjectURL(file);const img=new Image();img.src=url;await img.decode();if(generation!==uploadGeneration){URL.revokeObjectURL(url);return;}if(img.width*img.height>20000000)throw Error('Choose an image under 20 megapixels');if(screenURL)URL.revokeObjectURL(screenURL);screenURL=url;$('#reference img').src=url;$('.screen-overlay').src=url;$('#reference').hidden=false;$('#overlay').disabled=false;$('#clear-screen').disabled=false;notice('Reference added locally. Transparent UI images can be used as overlays.');}
  catch(error){if(url)URL.revokeObjectURL(url);notice(error.message);}finally{e.target.value='';}
};
$('#overlay').onchange=e=>{$('.screen-overlay').hidden=!e.target.checked;$('.ui').hidden=e.target.checked;$('#overlay-opacity').disabled=!e.target.checked;};
$('#overlay-opacity').oninput=e=>$('.screen-overlay').style.opacity=e.target.value;
