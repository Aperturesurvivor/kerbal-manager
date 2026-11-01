/* In-app popups; native selects retain form/value behavior without native UI. */
(function(){
 'use strict';
 function choiceIndex(options,current,key,prefix=''){
  const enabled=options.map((option,index)=>option.disabled?-1:index).filter(index=>index>=0);
  if(!enabled.length)return -1;
  if(key==='Home')return enabled[0];if(key==='End')return enabled.at(-1);
  if(key==='type')return enabled.find(index=>String(options[index].label).toLocaleLowerCase().startsWith(prefix.toLocaleLowerCase()))??current;
  return enabled[(enabled.indexOf(current)+(key==='ArrowUp'?-1:1)+enabled.length)%enabled.length];
 }
 if(typeof module!=='undefined')module.exports={choiceIndex};
 if(typeof document==='undefined')return;
 const controls=new WeakMap();let open=null,serial=0;
 function close(restore=false){
  if(!open)return;const previous=open;open=null;previous.menu.remove();
  previous.button.setAttribute('aria-expanded','false');previous.button.removeAttribute('aria-controls');
  if(restore&&previous.button.isConnected)previous.button.focus({preventScroll:true});
 }
 function optionsFor(select){return [...select.options].map(option=>({label:option.label,description:option.dataset.description||'',disabled:option.disabled||option.parentElement?.disabled===true}));}
 function highlight(index){
  if(!open||index<0)return;open.index=index;
  for(const item of open.menu.querySelectorAll('button[data-index]'))item.classList.toggle('is-highlighted',Number(item.dataset.index)===index);
  const item=open.menu.querySelector(`[data-index="${index}"]`);item?.focus({preventScroll:true});item?.scrollIntoView({block:'nearest'});positionSelectionHighlight(open.menu);
 }
 function refresh(control){
  const {select,button,text,label}=control,value=select.selectedOptions[0]?.label||'Choose…';
  if(text.textContent!==value)text.textContent=value;
  if(button.disabled!==select.disabled)button.disabled=select.disabled;
  const name=label+': '+value;if(button.getAttribute('aria-label')!==name)button.setAttribute('aria-label',name);
 }
 function show(control){
  if(open?.button===control.button){close(true);return;}
  close();const {select,button,label}=control;if(select.disabled)return;
  const menu=document.createElement('div');menu.className='vector-options selection-track';menu.dataset.current='.is-highlighted';const pill=document.createElement('div');pill.className='selection-highlight';pill.setAttribute('aria-hidden','true');pill.hidden=true;menu.append(pill);menu.id='vector-options-'+(++serial);menu.setAttribute('role','listbox');menu.setAttribute('aria-label',label);
  const options=optionsFor(select);
  options.forEach((option,index)=>{
   const item=document.createElement('button');item.type='button';item.setAttribute('role','option');item.tabIndex=-1;item.dataset.index=String(index);item.disabled=option.disabled;item.setAttribute('aria-selected',String(index===select.selectedIndex));
   const text=document.createElement('span');text.textContent=option.label;
   if(option.description){const help=document.createElement('small');help.textContent=option.description;text.append(help);}
   const check=document.createElement('span');check.className='option-check';check.setAttribute('aria-hidden','true');check.textContent=index===select.selectedIndex?'✓':'';
   item.append(text,check);menu.append(item);item.addEventListener('pointerenter',()=>{if(!item.disabled)highlight(index);});
   item.addEventListener('click',()=>{select.selectedIndex=index;refresh(control);close(true);button.removeAttribute('aria-invalid');select.dispatchEvent(new Event('change',{bubbles:true}));});
  });
  document.body.append(menu);button.setAttribute('aria-expanded','true');button.setAttribute('aria-controls',menu.id);
  open={...control,menu,index:select.selectedIndex,query:'',typedAt:0};
  const rect=button.getBoundingClientRect(),width=Math.min(Math.max(rect.width,options.some(o=>o.description)?340:190),window.innerWidth-24);
  menu.style.width=width+'px';menu.style.left=Math.max(12,Math.min(rect.left,window.innerWidth-width-12))+'px';
  const below=window.innerHeight-rect.bottom-18,above=rect.top-18;
  menu.style.maxHeight=Math.max(80,Math.min(280,Math.max(below,above)))+'px';
  if(below>=Math.min(220,menu.scrollHeight)||below>=above)menu.style.top=(rect.bottom+6)+'px';
  else menu.style.bottom=(window.innerHeight-rect.top+6)+'px';
  highlight(select.selectedIndex>=0&&!options[select.selectedIndex]?.disabled?select.selectedIndex:choiceIndex(options,-1,'Home'));
 }
 function enhance(){
  if(open&&(!open.button.isConnected||open.select.disabled))close();
  for(const select of document.querySelectorAll('select:not([multiple])')){
   let control=controls.get(select);
   if(!control){
    const label=select.getAttribute('aria-label')||[...(select.labels?.[0]?.childNodes||[])].filter(node=>node.nodeType===3).map(node=>node.textContent.trim()).filter(Boolean).join(' ')||select.name||'Choose';
    const wrapper=document.createElement('span');wrapper.className='vector-select';
    const button=document.createElement('button');button.type='button';button.className='vector-select-button';button.id=(select.id||'select-'+(++serial))+'-control';button.setAttribute('role','combobox');button.setAttribute('aria-haspopup','listbox');button.setAttribute('aria-expanded','false');
    const text=document.createElement('span'),chevron=document.createElement('span');chevron.className='select-chevron';chevron.setAttribute('aria-hidden','true');button.append(text,chevron);
    select.before(wrapper);wrapper.append(select,button);select.hidden=true;select.tabIndex=-1;select.setAttribute('aria-hidden','true');
    control={select,button,text,label};controls.set(select,control);
    button.addEventListener('click',()=>show(control));
    button.addEventListener('keydown',event=>{if(!open&&['ArrowDown','ArrowUp','Home','End'].includes(event.key)){event.preventDefault();show(control);if(open)highlight(choiceIndex(optionsFor(select),select.selectedIndex,event.key));}});
    select.addEventListener('change',()=>refresh(control));select.addEventListener('vector-select-refresh',()=>refresh(control));
    select.addEventListener('invalid',event=>{event.preventDefault();button.focus();button.setAttribute('aria-invalid','true');},true);
   }
   refresh(control);
  }
 }
 document.addEventListener('keydown',event=>{
  if(!open)return;
  if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();close(true);return;}
  if(event.key==='Tab'){close(true);return;}
  if(['ArrowDown','ArrowUp','Home','End'].includes(event.key)){event.preventDefault();event.stopImmediatePropagation();highlight(choiceIndex(optionsFor(open.select),open.index,event.key));return;}
  if(event.key.length===1&&!event.metaKey&&!event.ctrlKey&&!event.altKey&&event.key!==' '){event.preventDefault();const time=Date.now();open.query=(time-open.typedAt<650?open.query:'')+event.key;open.typedAt=time;highlight(choiceIndex(optionsFor(open.select),open.index,'type',open.query));}
 },true);
 document.addEventListener('pointerdown',event=>{if(open&&!open.menu.contains(event.target)&&!open.button.contains(event.target))close();},true);
 document.addEventListener('scroll',event=>{if(open&&!open.menu.contains(event.target))close();},true);
 window.addEventListener('resize',()=>close());
 new MutationObserver(enhance).observe(document.documentElement,{childList:true,subtree:true,attributes:true,attributeFilter:['disabled','selected']});
 enhance();
})();
