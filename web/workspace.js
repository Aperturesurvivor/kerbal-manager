'use strict';
const ICONS={
 sidebar:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>',
 orbit:'<ellipse cx="12" cy="12" rx="11" ry="4.5" transform="rotate(-42 12 12)"/><circle cx="12" cy="12" r="6.8"/><path d="m19 3 2-2"/>',
 search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/>',
 filter:'<path d="M4 5h16l-6 7v6l-4 2v-8L4 5Z"/>',
 grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 box:'<path d="m12 3 9 4.5v9L12 21l-9-4.5v-9L12 3Z"/><path d="m3 7.5 9 4.5 9-4.5M12 12v9M7.5 5.25l9 4.5"/>',
 layers:'<path d="m12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 16l10 5 10-5"/>',
 pulse:'<path d="M2 12h5l3-9 4 18 3-9h5"/>',
 settings:'<path d="m9 3-.7 3-2.6 1-2.7-.7-1.5 2.6L3.5 11v3L2 16.1l1.5 2.6 2.7-.7 2.6 1 .7 3h3l.7-3 2.6-1 2.7.7 1.5-2.6-1.5-2.1v-3l1.5-2.1-1.5-2.6-2.7.7-2.6-1L12.5 3Z"/><circle cx="10.5" cy="12.5" r="3"/>',
 sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
 moon:'<path d="M20.5 14A8.5 8.5 0 0 1 10 3.5 8.5 8.5 0 1 0 20.5 14Z"/>',
 arrowUpRight:'<path d="M6 18 18 6M6 6h12v12"/>',
 arrowRight:'<path d="M4 12h16m-6-6 6 6-6 6"/>',
 rocket:'<path d="M9 15 6 12c1.2-3.4 4.7-8.6 14-9 .4 9.3-4.8 12.8-8 14l-3-2Z"/><circle cx="15.5" cy="7.5" r="2"/><path d="m6 12-3 1v-3l5-4m4 11-1 3h3l4-5M7 16c-3 0-4 5-4 5s5-1 5-4"/>',
 arrowUp:'<path d="M12 20V4m-6 6 6-6 6 6"/>',
 chevronUp:'<path d="m6 15 6-6 6 6"/>',
 chevronDown:'<path d="m6 9 6 6 6-6"/>',
 expand:'<path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/>',
 contract:'<path d="M3 8h5V3m8 0v5h5M8 21v-5H3m13 5v-5h5"/>',
 chevronRight:'<path d="m9 5 7 7-7 7"/>',
 chevrons:'<path d="m8 8 4-4 4 4m-8 8 4 4 4-4"/>',
 play:'<path d="m8 4 12 8-12 8V4Z"/>',
 chat:'<path d="M21 11.5a8.5 8.5 0 0 1-9 8.5c-1.4 0-2.8-.3-4-.9L3 21l1.6-4.8A8 8 0 0 1 3 11.5 8.5 8.5 0 0 1 12 3a8.5 8.5 0 0 1 9 8.5Z"/>',
 spark:'<path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2Z"/>',
 panelRight:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16m-6-11 3 3-3 3"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',
 check:'<path d="m5 12 4 4L20 5"/>',
 close:'<path d="m6 6 12 12M6 18 18 6"/>',
 shield:'<path d="m12 2 8 4v7c0 5-8 9-8 9s-8-4-8-9V6l8-4Z"/><path d="m8 12 3 3 5-6"/>',
 alert:'<path d="m12 3 10 18H2L12 3Z"/><path d="M12 9v5m0 3v.5"/>',
 trash:'<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
 cloud:'<path d="M6 19a5 5 0 1 1 .5-10A6 6 0 0 1 18 8a5.5 5.5 0 0 1 0 11H6Z"/>',
 flame:'<path d="M12 2c3 5-1 7 2 10 1-2 2-3 3-4 5 6 4 14-5 14S1 14 7 8c-1 5 3 7 3 3 0-3-1-5 2-9Z"/>',
 wrench:'<path d="M21 3a6 6 0 0 1-7 8L6 20a2 2 0 0 1-3-3l9-8a6 6 0 0 1 8-7l-4 4 2 2 3-5Z"/>',
 code:'<path d="m8 6-6 6 6 6m8-12 6 6-6 6M14 3l-4 18"/>',
 history:'<path d="M3 11a9 9 0 1 1 3 8M3 4v7h7m2-5v6l4 2"/>',
 folder:'<path d="M3 20V4h6l2 3h10v13H3Z"/>',
 link:'<path d="m10 14 4-4m-6 6-2 2a4 4 0 0 1-6-6l5-5a4 4 0 0 1 6 0m2 0 2-2a4 4 0 0 1 6 6l-5 5a4 4 0 0 1-6 0"/>',
 download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>'
};
const icon=n=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n]||ICONS.box}</svg>`;
const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const $=s=>document.querySelector(s);
function hydrate(root=document){root.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));}
function toast(text){clearTimeout(toastTimer);$('#toast').textContent=text;$('#toast').hidden=false;toastTimer=setTimeout(()=>$('#toast').hidden=true,3200)}
function paintTheme(){document.documentElement.dataset.theme=state.theme;}
const selectionMemory=new Map();
function selectionIdentity(selected){return selected?.dataset.page||selected?.dataset.detailTab||selected?.dataset.index||selected?.textContent||'';}
function rememberSelectionPositions(root){
 root.querySelectorAll('[data-motion-key]').forEach(track=>{
  const pill=track.querySelector('.selection-highlight'),selected=track.querySelector(track.dataset.current||'.active');
  if(!pill||pill.hidden||!selected)return;
  const frame=track.getBoundingClientRect(),rect=pill.getBoundingClientRect();
  if(!frame.width||!rect.width)return;
  selectionMemory.set(track.dataset.motionKey,{x:rect.left-frame.left-track.clientLeft+(track.scrollLeft||0),y:rect.top-frame.top-track.clientTop+(track.scrollTop||0),width:rect.width,height:rect.height,frameWidth:frame.width,selection:selectionIdentity(selected)});
 });
}
function positionSelectionHighlight(track,animate=true){
 const highlight=track.querySelector('.selection-highlight'),selected=track.querySelector(track.dataset.current||'.active');
 if(!highlight)return;
 if(!selected){highlight.hidden=true;return;}
 const frame=track.getBoundingClientRect(),row=selected.getBoundingClientRect();
 const px=value=>Math.round(value*1000)/1000;
 const width=`${px(row.width)}px`,height=`${px(row.height)}px`;
 const transform=`translate(${px(row.left-frame.left-track.clientLeft+(track.scrollLeft||0))}px, ${px(row.top-frame.top-track.clientTop+(track.scrollTop||0))}px)`;
 // A layout notification for an unchanged target must not interrupt its animation.
 if(!highlight.hidden&&highlight.style.width===width&&highlight.style.height===height&&highlight.style.transform===transform)return;
 const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 const previous=selectionMemory.get(track.dataset.motionKey);
 if(animate&&!reduced&&highlight.dataset.ready!=='true'&&previous&&previous.selection!==selectionIdentity(selected)&&Math.abs(previous.frameWidth-frame.width)<1){
  highlight.classList.add('positioning');highlight.hidden=false;
  highlight.style.width=`${px(previous.width)}px`;highlight.style.height=`${px(previous.height)}px`;
  highlight.style.transform=`translate(${px(previous.x)}px, ${px(previous.y)}px)`;
  void highlight.offsetHeight;highlight.classList.remove('positioning');void highlight.offsetHeight;
  highlight.dataset.ready='true';
 }
 const immediate=!animate||reduced||highlight.dataset.ready!=='true';
 if(immediate)highlight.classList.add('positioning');
 highlight.hidden=false;
 highlight.style.width=width;
 highlight.style.height=height;
 highlight.style.transform=transform;
 if(immediate){void highlight.offsetHeight;highlight.classList.remove('positioning');}
 highlight.dataset.ready='true';
}
function positionSelections(animate=true){document.querySelectorAll('.selection-track').forEach(track=>positionSelectionHighlight(track,animate));}
function renderProfileList(){
 profileDropCleanup?.();
 $('#profile-list').innerHTML=state.profiles.map(p=>`<div class="profile-item ${p.id===state.active?'current':''}" data-profile-row="${esc(p.id)}"><button class="setup-button ${p.id===state.active?'selected':''}" data-profile="${esc(p.id)}" aria-label="Open ${esc(p.name)}" title="${esc(p.name)}" aria-describedby="profile-help" aria-pressed="${p.id===state.active}"><span class="setup-dot">${icon('folder')}</span><span class="profile-name">${esc(p.name)}</span></button><button class="profile-options icon-button" data-profile-options="${esc(p.id)}" aria-label="Options for ${esc(p.name)}" aria-haspopup="menu" aria-expanded="false"><svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><circle cx="4" cy="10" r="1.3"/><circle cx="10" cy="10" r="1.3"/><circle cx="16" cy="10" r="1.3"/></svg></button></div>`).join('');
 positionSelectionHighlight($('.profile-rail'));
}
let profileDrag=null,profileDropCleanup=null,ignoreProfileClickUntil=0,profileMenuReturn=null;
function moveProfile(id,index){
 const from=state.profiles.findIndex(p=>p.id===id);if(from<0)return;
 const to=Math.max(0,Math.min(state.profiles.length-1,index));if(from===to)return;
 const [moved]=state.profiles.splice(from,1);state.profiles.splice(to,0,moved);
 persistProfileOrder().catch(handleError);renderProfileList();
 $('#profile-announcement').textContent=`${moved.name} moved to position ${to+1} of ${state.profiles.length}.`;
}
function closeProfileMenu(restoreFocus=false){
 $('#profile-context-menu').hidden=true;
 document.querySelectorAll('[data-profile-options]').forEach(b=>b.setAttribute('aria-expanded','false'));
 if(restoreFocus&&profileMenuReturn?.isConnected)profileMenuReturn.focus();
}
function showProfileMenu(id,x,y,trigger){
 if(busy||profileDrag)return;
 const p=state.profiles.find(p=>p.id===id);if(!p)return;
 closeProfileMenu();profileMenuReturn=trigger;
 const menu=$('#profile-context-menu');menu.setAttribute('aria-label',`Options for ${p.name}`);
 menu.innerHTML=[['duplicate','Duplicate'],['rename','Rename'],['delete','Archive']].map(([action,label])=>`<button role="menuitem" data-profile-command="${action}" data-profile-id="${esc(id)}" ${action==='delete'&&state.profiles.length===1?'disabled title="Keep at least one profile"':''}>${label}</button>`).join('');
 menu.hidden=false;
 const rect=menu.getBoundingClientRect();
 menu.style.left=`${Math.max(8,Math.min(x,window.innerWidth-rect.width-8))}px`;
 menu.style.top=`${Math.max(8,Math.min(y,window.innerHeight-rect.height-8))}px`;
 trigger.closest('.profile-item')?.querySelector('[data-profile-options]')?.setAttribute('aria-expanded','true');
 menu.querySelector('button').focus();
}
function previewProfileOrder(drag,order){
 drag.preview=order;
 drag.items.forEach(item=>{const slot=drag.slots[order.indexOf(item.id)];item.el.style.transform=`translateY(${slot.top-item.rect.top}px)`;});
 const selected=drag.items.find(item=>item.id===state.active),slot=drag.slots[order.indexOf(state.active)];
 if(selected&&slot){
  const rail=$('.profile-rail'),frame=rail.getBoundingClientRect();
  $('#profile-highlight').style.transform=`translate(${selected.rect.left-frame.left-rail.clientLeft}px,${slot.top-frame.top-rail.clientTop}px)`;
 }
}
function finishProfileDrag(commit=false){
 const drag=profileDrag;if(!drag)return;
 profileDrag=null;
 if(drag.row.hasPointerCapture(drag.pointerId))drag.row.releasePointerCapture(drag.pointerId);
 document.body.classList.remove('reordering-profiles');
 if(!drag.started)return;
 ignoreProfileClickUntil=performance.now()+350;
 const order=commit&&drag.valid?drag.preview:drag.original;
 if(commit&&drag.valid){
  const changed=order.some((id,index)=>id!==drag.original[index]);
  state.profiles=order.map(id=>state.profiles.find(p=>p.id===id));
  if(changed){persistProfileOrder().catch(handleError);$('#profile-announcement').textContent=`${state.profiles.find(p=>p.id===drag.id).name} moved to position ${order.indexOf(drag.id)+1} of ${order.length}.`;}
  // Commit the already-previewed positions without animating them a second time.
  drag.items.forEach(item=>{item.el.style.transition='none';item.el.style.transform='';});
  $('#profile-list').append(...order.map(id=>drag.items.find(item=>item.id===id).el));
  void $('#profile-list').offsetHeight;
  drag.items.forEach(item=>item.el.style.removeProperty('transition'));
 }else previewProfileOrder(drag,order);
 const slot=drag.slots[order.indexOf(drag.id)],reduced=window.matchMedia('(prefers-reduced-motion:reduce)').matches;
 drag.ghost.classList.add('settling');
 drag.ghost.style.transform=`translate(0px,${slot.top-drag.rect.top}px)`;
 const cleanup=()=>{
  clearTimeout(timer);drag.ghost.remove();drag.row.closest('.profile-item')?.classList.remove('drag-source');
  drag.items.forEach(item=>{item.el.style.transition='none';item.el.style.transform='';});
  void $('#profile-list').offsetHeight;
  drag.items.forEach(item=>item.el.style.removeProperty('transition'));
  $('.profile-rail').classList.remove('sorting');profileDropCleanup=null;
 };
 const timer=setTimeout(cleanup,reduced?0:280);profileDropCleanup=cleanup;
}
$('#profile-list').addEventListener('pointerdown',e=>{
 const row=e.target.closest('.setup-button');
 if(!row||busy||!e.isPrimary||e.button!==0||state.profiles.length<2)return;
 profileDropCleanup?.();
 closeProfileMenu();
 profileDrag={row,id:row.dataset.profile,pointerId:e.pointerId,startX:e.clientX,startY:e.clientY,rect:row.getBoundingClientRect(),started:false,valid:false};
});
document.addEventListener('pointermove',e=>{
 const drag=profileDrag;if(!drag||drag.pointerId!==e.pointerId)return;
 if(!drag.started){
  if(Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)<6)return;
  drag.started=true;drag.row.setPointerCapture(e.pointerId);
  drag.items=[...$('#profile-list').querySelectorAll('.profile-item')].map(el=>({el,id:el.dataset.profileRow,rect:el.getBoundingClientRect()}));
  drag.slots=drag.items.map(item=>item.rect);drag.original=drag.items.map(item=>item.id);drag.preview=[...drag.original];
  drag.ghost=drag.row.cloneNode(true);drag.ghost.removeAttribute('data-profile');drag.ghost.setAttribute('aria-hidden','true');drag.ghost.tabIndex=-1;drag.ghost.className='setup-button profile-drag-ghost';
  Object.assign(drag.ghost.style,{left:`${drag.rect.left}px`,top:`${drag.rect.top}px`,width:`${drag.rect.width}px`,height:`${drag.rect.height}px`});
  document.body.append(drag.ghost);drag.row.closest('.profile-item').classList.add('drag-source');$('.profile-rail').classList.add('sorting');document.body.classList.add('reordering-profiles');
 }
 e.preventDefault();
 drag.ghost.style.transform=`translate(6px,${e.clientY-drag.startY}px)`;
 const rail=$('.profile-rail'),rect=rail.getBoundingClientRect();
 drag.valid=e.clientX>=rect.left-12&&e.clientX<=rect.right+12&&e.clientY>=rect.top-24&&e.clientY<=rect.bottom+24;
 if(drag.valid){
  const center=drag.rect.top+drag.rect.height/2+e.clientY-drag.startY;
  const index=drag.slots.findIndex((slot,i)=>i===drag.slots.length-1||center<(slot.top+slot.height/2+drag.slots[i+1].top+drag.slots[i+1].height/2)/2);
  const order=drag.original.filter(id=>id!==drag.id);order.splice(index,0,drag.id);
  if(order.some((id,i)=>id!==drag.preview[i]))previewProfileOrder(drag,order);
 }
},{passive:false});
document.addEventListener('pointerup',e=>{if(profileDrag?.pointerId===e.pointerId)finishProfileDrag(true);});
document.addEventListener('pointercancel',()=>finishProfileDrag());
window.addEventListener('blur',()=>{finishProfileDrag();closeProfileMenu();});
$('#profile-list').addEventListener('dragstart',e=>e.preventDefault());
document.addEventListener('click',e=>{if(e.detail&&performance.now()<ignoreProfileClickUntil&&e.target.closest('[data-profile]')){e.preventDefault();e.stopImmediatePropagation();}},true);
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#profile-context-menu,[data-profile-options]'))closeProfileMenu();});
$('#profile-list').addEventListener('contextmenu',e=>{
 const row=e.target.closest('.profile-item');if(!row)return;
 e.preventDefault();showProfileMenu(row.dataset.profileRow,e.clientX,e.clientY,row.querySelector('.setup-button'));
});
let renderedChatThread=null,renderedChatCount=0,renderedChatMode=null,renderedChatThinking=false,renderedChangeCard='',renderedChatEnabled=true,renderedChatSignature='',chatFollowLatest=true;
const chatModes={};
const chatSizes={};
let drawerDrag=null;
function drawerBounds(){
 const dock=$('#assistant-dock'),drawer=$('#conversation-drawer');
 const chrome=dock.getBoundingClientRect().height-drawer.getBoundingClientRect().height;
 const max=Math.max(0,Math.floor($('.workspace').clientHeight-$('.toolbar').offsetHeight-chrome-120));
 return {min:Math.min(120,max),max};
}
function updateDrawerBounds(){
 const dock=$('#assistant-dock');if(dock.hidden||page==='chat')return;
 const {max}=drawerBounds();dock.style.setProperty('--drawer-limit',`${max}px`);
 const handle=$('#drawer-resize'),height=Math.round($('#conversation-drawer').getBoundingClientRect().height);
 handle.setAttribute('aria-valuemax',String(max));handle.setAttribute('aria-valuenow',String(Math.min(height,max)));
 handle.setAttribute('aria-valuetext',height?`${height} pixels high`:'Collapsed');
}
function setDrawerHeight(height){
 const {max}=drawerBounds();chatSizes[state.active]=Math.max(0,Math.min(height,max));
 const dock=$('#assistant-dock');dock.setAttribute('data-resized','');dock.style.setProperty('--drawer-height',`${chatSizes[state.active]}px`);
 updateDrawerBounds();
}
function finishDrawerResize(commit=true){
 if(!drawerDrag)return;
 const drag=drawerDrag;drawerDrag=null;
 if(drag.target.hasPointerCapture(drag.id))drag.target.releasePointerCapture(drag.id);
 if(drag.moved){
  if(!commit){chatModes[state.active]=drag.mode;if(drag.size===undefined)delete chatSizes[state.active];else chatSizes[state.active]=drag.size;}
  else if(chatSizes[state.active]<60){chatModes[state.active]='collapsed';delete chatSizes[state.active];}
  else setDrawerHeight(Math.max(drawerBounds().min,chatSizes[state.active]));
  renderChat();
 }
 $('#assistant-dock').classList.remove('resizing-drawer');
}
function startDrawerResize(event){
 if(event.button!==0||!event.isPrimary||event.target.closest('button')||(!messages.length&&!changeCardMarkup()))return;
 event.preventDefault();
 drawerDrag={id:event.pointerId,target:event.currentTarget,y:event.clientY,height:$('#conversation-drawer').getBoundingClientRect().height,mode:chatModes[state.active]||'collapsed',size:chatSizes[state.active],moved:false};
 event.currentTarget.setPointerCapture(event.pointerId);
}
function chatMessage(message,extra='',index=0){
 const assistant=message.role==='assistant';
 return `<article class="chat-message from-${assistant?'assistant':'user'} ${extra}"><div${assistant?' class="markdown-body"':''}>${assistant?ChatMarkdown.render(message.text):esc(message.text).replace(/\n/g,'<br>')}</div>${assistant?chatModCards(message,index):''}</article>`;
}
function chatModCards(message,index){
 const mods=Array.isArray(message.mods)?message.mods.filter(m=>m&&typeof m.id==='string'&&typeof m.name==='string').slice(0,6):[];
 return mods.length?`<div class="chat-mods catalog-grid" aria-label="Referenced mods">${mods.map(m=>catalogCard(m,`${state.active}:${message.id||index}`)).join('')}</div>`:'';
}
function chatWelcome(){
 if(!profile())return '<div class="chat-start"><h1>Create a profile to get started</h1><button class="button button-primary" data-action="new-profile">New profile</button></div>';
 return `<div class="chat-start"><h1>Ask about this profile</h1><p>Find mods, inspect your setup, or plan changes.</p><div class="chat-prompts">${['Find visual mods','Check this setup','Explain my installed mods'].map(text=>`<button class="button button-outline" data-prompt="${esc(text)}">${text}</button>`).join('')}</div></div>`;
}
function renderChat(){
 const dock=$('#assistant-dock'),log=$('#chat-messages');
 dock.hidden=page!=='chat';if(dock.hidden)return;
 const thinking=state.chatEnabled&&thinkingInProfile(),card=changeCardMarkup(),orphaned=orphanActionCards(messages),hasContent=!!messages.length||!!card||!!orphaned;
 syncPermissionPicker();
 $('#chat-form').setAttribute('aria-busy',String(thinking));
 $('.composer-content').hidden=!state.chatEnabled;$('.chat-note').hidden=!state.chatEnabled;
 const mode='expanded',open=true;
 dock.hidden=!state.chatEnabled&&(!card||!open);
 $('.drawer-header>span').textContent=state.chatEnabled?'Conversation':'Changes';
 dock.dataset.mode=mode;dock.toggleAttribute('data-has-card',!!card);
 dock.toggleAttribute('data-resized',chatSizes[state.active]!==undefined);
 if(chatSizes[state.active]!==undefined)dock.style.setProperty('--drawer-height',`${chatSizes[state.active]}px`);else dock.style.removeProperty('--drawer-height');
 $('#drawer-resize').hidden=true;
 const drawer=$('#conversation-drawer');drawer.inert=!open;drawer.setAttribute('aria-hidden',String(!open));
 $('#reopen-conversation').hidden=true;
 $('#reopen-conversation').setAttribute('aria-expanded',String(open));
 const expand=$('#expand-conversation'),expanded=mode==='expanded';
 expand.setAttribute('aria-label',expanded?'Show latest exchange':'Expand conversation');
 expand.title=expanded?'Show latest exchange':'Expand conversation';
 expand.innerHTML=icon(expanded?'contract':'expand');
 log.setAttribute('aria-label',`${state.chatEnabled?(expanded?'Full conversation':'Latest exchange'):'Changes'} for ${(profile()?.name||'Your workspace')}`);
 const input=$('#chat-input');input.setAttribute('aria-label',`Message for ${(profile()?.name||'Your workspace')}`);
 if(document.activeElement!==input)input.value=chatDrafts[state.active]||'';
 const activityRun=chatRuns[state.active]||(thinking?{status:'queued'}:null);
 $('.chat-note').textContent=thinking?'Stop prevents further actions; an active provider request may take a moment to return.':B?.assistant?.configured?'AI uses recent messages and live profile tools · History is saved on this Mac':'AI connection is not set up · Open Settings';
 const first=expanded?0:Math.max(0,messages.length-(thinking?1:2)),sameThread=renderedChatThread===messages;
 const signature=JSON.stringify([messages[0]?.id,messages.at(-1)?.id,messages.at(-1)?.text,messages.map(m=>m.mods),B?.inventory?.managed?.map(m=>[m.id,m.installedVersion||m.version]),busy,actionsFor(),activityRun?.id,activityRun?.status,activityRun?.ended]);
 if(!sameThread||renderedChatCount!==messages.length||renderedChatMode!==mode||renderedChatThinking!==thinking||renderedChangeCard!==card||renderedChatEnabled!==state.chatEnabled||renderedChatSignature!==signature){
  const active=document.activeElement,inCard=!!active?.closest('.change-card,.permission-card'),focusAttributes=inCard?['data-action','data-cancel','data-unqueue','data-apply','data-review-plan','data-mod-decision','data-mod-action','data-owner','aria-label'].map(key=>[key,active.getAttribute(key)]):null;
  const follow=chatFollowLatest||!sameThread||renderedChatMode!==mode||(!renderedChangeCard&&!!card),scroll=log.scrollTop;
  const previousActivity=log.querySelector('.assistant-activity'),activityOpen=previousActivity?.dataset.runId===activityRun?.id&&previousActivity?.querySelector('.activity-history')?.open;
  log.innerHTML=(!hasContent?chatWelcome():'')+(chatOlderCounts[state.active]?'<p class="info-note">Showing the 200 most recent messages. Earlier history is retained locally.</p>':'')+(state.chatEnabled?messages.slice(first).map((m,i)=>chatMessage(m,sameThread&&first+i>=renderedChatCount?'is-new':'',first+i)+conversationActionCards(m)).join(''):'')+orphaned+card+(state.chatEnabled?ChatActivity.render(activityRun):'');
  if(activityOpen){const details=log.querySelector('.activity-history');if(details)details.open=true;}
  if(follow){chatFollowLatest=true;log.scrollTop=log.scrollHeight;}else log.scrollTop=scroll;
  if(typeof restoreInlineDetail==='function')restoreInlineDetail();
  if(inCard){const target=active.id==='change-card-title'?null:[...log.querySelectorAll('.change-card button,.permission-card button')].find(button=>focusAttributes.every(([key,value])=>button.getAttribute(key)===value));(target||log.querySelector('.permission-card h3,#change-card-title'))?.focus({preventScroll:true});}
 }
 ChatActivity.update(log.querySelector('.assistant-activity'),activityRun);
 renderedChatThread=messages;renderedChatCount=messages.length;renderedChatMode=mode;renderedChatThinking=thinking;renderedChangeCard=card;renderedChatEnabled=state.chatEnabled;
 renderedChatSignature=signature;
 log.toggleAttribute('data-scrolled',log.scrollTop>0);
 if(card){const height=log.querySelector('.change-card').getBoundingClientRect().height+$('.drawer-header').offsetHeight+20+(state.chatEnabled&&messages.length?70:0);dock.style.setProperty('--review-height',Math.ceil(height)+'px');}
 updateDrawerBounds();
}
function showConversation(){
 delete chatSizes[state.active];
 chatModes[state.active]=chatModes[state.active]==='expanded'?'latest':'expanded';renderChat();$('#expand-conversation').focus({preventScroll:true});
}
$('#overlay').addEventListener('click',e=>{if(e.target===$('#overlay'))closeDialog()});
document.addEventListener('keydown',e=>{
 if(typeof settingsActive!=='undefined'&&settingsActive&&$('#overlay').hidden){if(e.key==='Escape'&&!document.querySelector('.vector-options')){e.preventDefault();closeSettings();}return;}
 if(e.key==='Escape'&&drawerDrag){e.preventDefault();finishDrawerResize(false);return;}
 if(e.key==='Escape'&&profileDrag){e.preventDefault();finishProfileDrag();return;}
 if(!$('#profile-context-menu').hidden){
  if(e.key==='Escape'){e.preventDefault();closeProfileMenu(true);return;}
  if(['ArrowUp','ArrowDown','Home','End'].includes(e.key)){
   e.preventDefault();const items=[...$('#profile-context-menu').querySelectorAll('button:not(:disabled)')],current=items.indexOf(document.activeElement);
   const index=e.key==='Home'?0:e.key==='End'?items.length-1:(current+(e.key==='ArrowDown'?1:-1)+items.length)%items.length;items[index].focus();return;
  }
  if(e.key==='Tab')closeProfileMenu(true);
 }
 const row=e.target.closest('#profile-list .setup-button');
 if(row&&e.altKey&&['ArrowUp','ArrowDown'].includes(e.key)){
  e.preventDefault();const id=row.dataset.profile,index=state.profiles.findIndex(p=>p.id===id);moveProfile(id,index+(e.key==='ArrowUp'?-1:1));
  [...$('#profile-list').querySelectorAll('[data-profile]')].find(b=>b.dataset.profile===id)?.focus();return;
 }
 if(row&&(e.key==='ContextMenu'||(e.shiftKey&&e.key==='F10'))){const rect=row.getBoundingClientRect();e.preventDefault();showProfileMenu(row.dataset.profile,rect.right,rect.bottom,row);return;}
 if(e.key==='Escape'){
  if($('#overlay').hidden&&expandedMod){e.preventDefault();collapseDetail(true);return;}
  closeDialog();closeSidebar();return;
 }
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();go('discover').then(()=>$('#mod-search')?.focus()).catch(handleError);return;}
 if(e.key==='Enter'&&e.target.matches('[data-detail][role="button"]')){toggleDetail(e.target.dataset.detail).catch(handleError);return;}
 if(e.target.id==='chat-input'&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#chat-form').requestSubmit();return;}
 if(e.key==='Tab'&&!$('#overlay').hidden){const items=[...$('#overlay').querySelectorAll('button,input,select,textarea,a[href]')].filter(el=>!el.disabled&&el.offsetParent!==null);if(!items.length)return;const first=items[0],last=items[items.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}
});
$('#sidebar-scrim').addEventListener('click',()=>closeSidebar());
window.addEventListener('resize',()=>{finishProfileDrag();profileDropCleanup?.();closeProfileMenu();positionSelections(false);if(typeof changeCardMarkup==='function'&&changeCardMarkup())renderChat();});

// Initial Safari layout, fonts, and newly rendered controls can settle without a resize.
let selectionLayoutFrame=0;
function queueSelectionLayout(){
 if(selectionLayoutFrame)return;
 selectionLayoutFrame=requestAnimationFrame(()=>{
  selectionLayoutFrame=0;
  if(!profileDrag&&!profileDropCleanup)positionSelections(false);
 });
}
const selectionResizeObserver=new ResizeObserver(queueSelectionLayout),observedSelections=new Set();
function observeSelectionLayout(){
 const current=new Set(document.querySelectorAll('.selection-track,.selection-track button'));
 for(const element of observedSelections)if(!current.has(element)){selectionResizeObserver.unobserve(element);observedSelections.delete(element);}
 for(const element of current)if(!observedSelections.has(element)){selectionResizeObserver.observe(element);observedSelections.add(element);}
 queueSelectionLayout();
}
new MutationObserver(observeSelectionLayout).observe($('#app'),{childList:true,subtree:true});
new MutationObserver(observeSelectionLayout).observe($('#overlay'),{childList:true,subtree:true});
window.addEventListener('load',queueSelectionLayout);
document.fonts.ready.then(queueSelectionLayout);
observeSelectionLayout();

// Conversation and page have separate, visibly bounded scroll areas.
const drawerLog=$('#chat-messages');
drawerLog.addEventListener('scroll',()=>{drawerLog.toggleAttribute('data-scrolled',drawerLog.scrollTop>0);chatFollowLatest=drawerLog.scrollHeight-drawerLog.clientHeight-drawerLog.scrollTop<24;});
new ResizeObserver(()=>{if(chatFollowLatest)drawerLog.scrollTop=drawerLog.scrollHeight;}).observe(drawerLog);

for(const target of [$('#drawer-resize'),$('.drawer-header')])target.addEventListener('pointerdown',startDrawerResize);
document.addEventListener('pointermove',event=>{
 if(!drawerDrag||event.pointerId!==drawerDrag.id)return;
 const delta=drawerDrag.y-event.clientY;
 if(!drawerDrag.moved&&Math.abs(delta)<3)return;
 event.preventDefault();
 if(!drawerDrag.moved){
  drawerDrag.moved=true;$('#assistant-dock').classList.add('resizing-drawer');
  setDrawerHeight(drawerDrag.height);chatModes[state.active]='expanded';renderChat();
 }
 setDrawerHeight(drawerDrag.height+delta);
},{passive:false});
document.addEventListener('pointerup',event=>{if(drawerDrag?.id===event.pointerId)finishDrawerResize();});
document.addEventListener('pointercancel',event=>{if(drawerDrag?.id===event.pointerId)finishDrawerResize(false);});
window.addEventListener('blur',()=>finishDrawerResize(false));
$('#drawer-resize').addEventListener('lostpointercapture',()=>finishDrawerResize(false));
$('.drawer-header').addEventListener('lostpointercapture',()=>finishDrawerResize(false));
$('#drawer-resize').addEventListener('keydown',event=>{
 if(!['ArrowUp','ArrowDown','Home','End'].includes(event.key))return;
 event.preventDefault();
 const {min,max}=drawerBounds(),current=chatModes[state.active]==='collapsed'?0:(chatSizes[state.active]??$('#conversation-drawer').getBoundingClientRect().height);
 let height=event.key==='Home'?0:event.key==='End'?max:current+(event.key==='ArrowUp'?32:-32);
 if(event.key==='ArrowDown'&&current<=min+1)height=0;
 if(height>0)height=Math.max(min,height);
 setDrawerHeight(height);chatModes[state.active]=height<=0?'collapsed':'expanded';if(height<=0)delete chatSizes[state.active];renderChat();
});
const drawerBoundsObserver=new ResizeObserver(updateDrawerBounds);
for(const element of [$('.workspace'),$('.toolbar'),$('.composer-content'),$('#conversation-drawer')])drawerBoundsObserver.observe(element);
