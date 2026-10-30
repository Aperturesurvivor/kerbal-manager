'use strict';
const ICONS={
 orbit:'<ellipse cx="12" cy="12" rx="11" ry="4.5" transform="rotate(-42 12 12)"/><circle cx="12" cy="12" r="6.8"/><path d="m19 3 2-2"/>',
 search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/>',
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
const ART='./assets/lunar-frontier.png';
const MODS=[
 {id:'scatterer',name:'Scatterer',author:'blackrack',version:'0.0878',category:'Visuals',description:'Atmospheres, oceans, and a new sense of scale.',detail:'Atmospheric scattering and ocean effects give Kerbin and its neighbors depth, from the launchpad to low orbit. In this prototype, every version, download size, and compatibility result is illustrative.',size:41,icon:'cloud',art:0,deps:['modulemanager']},
 {id:'waterfall',name:'Waterfall',author:'Nertea',version:'0.10.4',category:'Visuals',description:'Engine plumes worthy of your next launch.',detail:'A framework for detailed engine exhaust effects. Effect configurations are supplied separately by supported part packs. This demo shows the installation workflow with a sample dependency plan.',size:18,icon:'flame',art:1,deps:['modulemanager']},
 {id:'restock',name:'Restock',author:'Restock team',version:'1.5.0',category:'Parts',description:'Familiar parts. A fresh level of detail.',detail:'A cohesive visual overhaul of stock parts, with a consistent art direction across your entire vehicle. Explore dependencies and sample version information before queuing a change.',size:285,icon:'box',art:2,deps:['modulemanager']},
 {id:'parallax',name:'Parallax',author:'Gameslinx',version:'2.0.8',category:'Visuals',description:'Bring every world closer.',detail:'Terrain shading and surface detail transform the places you explore. Build a separate visual profile, review required components, and preserve a recovery point before trying a new setup. Terrain preview artwork here is illustrative, not an actual mod screenshot.',size:842,icon:'orbit',art:0,deps:['modulemanager','kopernicus']},
 {id:'eve',name:'Environmental Visual Enhancements',author:'Waz',version:'1.11.7.2',category:'Visuals',description:'Cloud layers that make planets feel alive.',detail:'A visual-effects framework for clouds and other environmental features. A compatible configuration pack is required for visible effects. The Diagnose demo includes a sample duplicate-configuration issue for this mod.',size:12,icon:'cloud',art:0,deps:['modulemanager']},
 {id:'ker',name:'Kerbal Engineer Redux',author:'cybutek',version:'1.1.9.0',category:'Utilities',description:'Know your craft before you leave the pad.',detail:'Flight and engineering information, including staging, thrust-to-weight ratio, and delta-v readouts. Sample metadata only; this prototype does not download or run any mod.',size:3,icon:'pulse',art:2,deps:[]},
 {id:'near-future',name:'Near Future Solar',author:'Nertea',version:'1.3.2',category:'Parts',description:'Power your most ambitious missions.',detail:'Additional solar-panel options for spacecraft of different sizes and power requirements. This sample demonstrates a parts-pack installation with automatic dependency expansion.',size:95,icon:'grid',art:2,deps:['modulemanager','tech-tree']},
 {id:'tech-tree',name:'Community Tech Tree',author:'Nertea',version:'3.4.5',category:'Gameplay',description:'More room for your space program to grow.',detail:'An extended technology tree shared by supporting mods. Required dependencies are brought into the same reviewable change plan.',size:1,icon:'layers',art:2,deps:['modulemanager']},
 {id:'trajectories',name:'Trajectories',author:'Trajectories team',version:'2.4.5',category:'Utilities',description:'Make your next landing a little less hopeful.',detail:'Atmospheric trajectory predictions and landing guidance information. Compatibility here is sample data; a real manager would distinguish metadata compatibility from runtime evidence.',size:2,icon:'orbit',art:0,deps:['modulemanager']},
 {id:'mechjeb',name:'MechJeb 2',author:'sarbian',version:'2.14.3.0',category:'Utilities',description:'Flight information and autopilot tools.',detail:'A collection of flight-information and autopilot modules. In this prototype we manage the installation only; no flight controls are connected.',size:8,icon:'wrench',art:1,deps:[]},
 {id:'kopernicus',name:'Kopernicus',author:'Kopernicus team',version:'1.12.1-214',category:'Utilities',description:'The foundation for custom planetary systems.',detail:'A planetary-system framework used by supporting planet and terrain mods. The demo prevents removing this dependency while a mod that requires it remains installed.',size:24,icon:'orbit',art:0,deps:['modulemanager']},
 {id:'modulemanager',name:'ModuleManager',author:'sarbian',version:'4.2.3',category:'Utilities',description:'A common foundation for configuration patches.',detail:'A configuration-patching tool used throughout the KSP mod ecosystem. Required dependencies are protected against removal while installed dependents still need them.',size:1,icon:'code',art:2,deps:[]}
];
const find=id=>MODS.find(m=>m.id===id);
const initialInstalled=['modulemanager','kopernicus','scatterer','eve','ker'];
const fresh=()=>({theme:'dark',chatEnabled:true,active:'exploration',profiles:[{id:'exploration',name:'Exploration',description:'A little further from home.',installed:[...initialInstalled],fixed:false},{id:'stock',name:'Stock +',description:'The essentials, thoughtfully chosen.',installed:['modulemanager','ker'],fixed:true},{id:'test',name:'Test range',description:'An isolated place to try things.',installed:['modulemanager'],fixed:true}],queues:{},snapshots:{}});
let saved;try{saved=JSON.parse(localStorage.getItem('kerbal-profile-sidebar-v1'))}catch{}
let state=saved?.profiles?.length&&saved.profiles.every(p=>p.installed?.every(id=>find(id)))?saved:fresh();
state.chatEnabled??=true;
let page='installed', category='All mods', query='', installedQuery='', scanned=false, scanning=false, messages=[], activeMod=null, detailTab='Overview', toastTimer, busy=false, focusReturn=null;
const profile=()=>state.profiles.find(p=>p.id===state.active)||state.profiles[0];
const queue=()=>state.queues[state.active]||(state.queues[state.active]=[]);
function save(){try{localStorage.setItem('kerbal-profile-sidebar-v1',JSON.stringify(state))}catch{}}
function hydrate(root=document){root.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));}
function toast(text){clearTimeout(toastTimer);$('#toast').textContent=text;$('#toast').hidden=false;toastTimer=setTimeout(()=>$('#toast').hidden=true,3200)}
function paintTheme(){document.documentElement.dataset.theme=state.theme;const light=state.theme==='light';$('.theme-toggle').setAttribute('aria-label',`Switch to ${light?'dark':'light'} mode`);$('.theme-toggle [data-icon]').innerHTML=icon(light?'moon':'sun');$('#theme-label').textContent=light?'Dark mode':'Light mode';}
function positionSelectionHighlight(track,animate=true){
 const highlight=track.querySelector('.selection-highlight'),selected=track.querySelector(track.dataset.current||'.active');
 if(!selected){highlight.hidden=true;return;}
 const frame=track.getBoundingClientRect(),row=selected.getBoundingClientRect();
 const px=value=>Math.round(value*1000)/1000;
 const width=`${px(row.width)}px`,height=`${px(row.height)}px`;
 const transform=`translate(${px(row.left-frame.left-track.clientLeft)}px, ${px(row.top-frame.top-track.clientTop)}px)`;
 // A layout notification for an unchanged target must not interrupt its animation.
 if(!highlight.hidden&&highlight.style.width===width&&highlight.style.height===height&&highlight.style.transform===transform)return;
 const immediate=!animate||highlight.dataset.ready!=='true';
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
 $('#profile-list').innerHTML=state.profiles.map(p=>`<div class="profile-item ${p.id===state.active?'current':''}" data-profile-row="${esc(p.id)}"><button class="setup-button ${p.id===state.active?'selected':''}" data-profile="${esc(p.id)}" aria-label="Open ${esc(p.name)}" aria-describedby="profile-help" aria-pressed="${p.id===state.active}"><span class="setup-dot">${icon('folder')}</span><span class="profile-name">${esc(p.name)}</span></button><button class="profile-options icon-button" data-profile-options="${esc(p.id)}" aria-label="Options for ${esc(p.name)}" aria-haspopup="menu" aria-expanded="false"><svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><circle cx="4" cy="10" r="1.3"/><circle cx="10" cy="10" r="1.3"/><circle cx="16" cy="10" r="1.3"/></svg></button></div>`).join('');
 positionSelectionHighlight($('.profile-rail'));
}
function renderChrome(){
 renderProfileList();
 $('#navigation').innerHTML=[['installed','Installed'],['discover','Browse'],['configuration','Configuration']].map(([id,label])=>`<button class="workspace-tab ${id===page||(id==='configuration'&&page==='diagnose')?'active':''}" data-page="${id}" ${id===page||(id==='configuration'&&page==='diagnose')?'aria-current="page"':''}>${label}</button>`).join('');
 $('#queue-status').innerHTML=`${queue().length?`Review ${queue().length} change${queue().length===1?'':'s'}`:'No pending changes'}${icon('arrowRight')}`;
 $('#queue-status').classList.toggle('has-changes',!!queue().length);
 $('#queue-status').hidden=!queue().length;
 paintTheme();positionSelections();
}
const profileViews={};
const chatThreads={[state.active]:messages},chatDrafts={};
let profileDrag=null,profileDropCleanup=null,ignoreProfileClickUntil=0,profileMenuReturn=null;
function moveProfile(id,index){
 const from=state.profiles.findIndex(p=>p.id===id);if(from<0)return;
 const to=Math.max(0,Math.min(state.profiles.length-1,index));if(from===to)return;
 const [moved]=state.profiles.splice(from,1);state.profiles.splice(to,0,moved);
 save();renderProfileList();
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
 menu.innerHTML=[['duplicate','Duplicate'],['rename','Rename'],['delete','Delete']].map(([action,label])=>`<button role="menuitem" data-profile-command="${action}" data-profile-id="${esc(id)}" ${action==='delete'&&state.profiles.length===1?'disabled title="Keep at least one profile"':''}>${label}</button>`).join('');
 menu.hidden=false;
 const rect=menu.getBoundingClientRect();
 menu.style.left=`${Math.max(8,Math.min(x,window.innerWidth-rect.width-8))}px`;
 menu.style.top=`${Math.max(8,Math.min(y,window.innerHeight-rect.height-8))}px`;
 trigger.closest('.profile-item')?.querySelector('[data-profile-options]')?.setAttribute('aria-expanded','true');
 menu.querySelector('button').focus();
}
function editProfile(id,action){
 const p=state.profiles.find(p=>p.id===id);if(!p)return;
 closeProfileMenu(true);
 if(action==='delete'){
  if(state.profiles.length===1)return;
  openDialog(`Delete ${esc(p.name)}?`,'This removes the profile from this preview.',`<p class="detail-description">Its sample mods, pending changes, and recovery points will be removed. Other profiles are unaffected.</p>`,`<button class="button button-outline" data-action="close">Cancel</button><button class="button profile-delete" data-confirm-delete="${esc(id)}">Delete profile</button>`);
  return;
 }
 openDialog(action==='rename'?'Rename profile':'Duplicate profile',action==='rename'?'Give this setup a new name.':'Copy this setup into a separate profile.',`<form id="edit-profile-form" data-id="${esc(id)}" data-mode="${action}"><label class="field">Profile name<input name="name" id="edit-profile-name" required maxlength="40" value="${esc(action==='rename'?p.name:(p.name+' copy').slice(0,40))}" autocomplete="off"></label>${action==='duplicate'?'<p class="info-note">Copies sample installed mods and configuration. Pending changes and recovery history start empty.</p>':''}</form>`,`<button class="button button-outline" data-action="close">Cancel</button><button class="button button-primary" type="submit" form="edit-profile-form">${action==='rename'?'Save name':'Duplicate profile'}</button>`);
 $('#edit-profile-name').focus();$('#edit-profile-name').select();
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
  if(changed){save();$('#profile-announcement').textContent=`${state.profiles.find(p=>p.id===drag.id).name} moved to position ${order.indexOf(drag.id)+1} of ${order.length}.`;}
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
function switchProfile(id){
 finishDrawerResize(false);
 if(!state.profiles.some(p=>p.id===id))return;
 profileViews[state.active]={page,query,category,installedQuery,scanned,scroll:$('#main').scrollTop};
 state.active=id;const view=profileViews[id]||{page:'installed',query:'',category:'All mods',installedQuery:'',scanned:false,scroll:0};
 ({page,query,category,installedQuery,scanned}=view);if(page==='chat')page='installed';messages=chatThreads[id]||(chatThreads[id]=[]);scanning=false;
 closeDialog();save();renderChrome();renderPage();$('#main').scrollTop=view.scroll;
 closeSidebar();
}
function closeSidebar(){$('#app').classList.remove('sidebar-open');$('#sidebar-toggle').setAttribute('aria-expanded','false');$('#sidebar-scrim').hidden=true;}
function go(next){page=next==='chat'?'installed':next;query='';category='All mods';installedQuery='';renderChrome();renderPage();$('#main').scrollTop=0;closeSidebar();}
function heading(title,subtitle,actions=''){return `<div class="page-heading"><div><h1>${title}</h1><p>${subtitle}</p></div>${actions?`<div class="heading-actions">${actions}</div>`:''}</div>`;}
function renderPage(){
 if(page==='discover')renderDiscover();if(page==='installed')renderInstalled();if(page==='profiles')renderProfiles();if(page==='configuration')renderConfiguration();if(page==='diagnose')renderDiagnose();
 renderChat();
}
function renderDiscover(){
 $('#page-content').innerHTML=heading('Browse mods','Find your next addition.')+`<label class="search-wrap">${icon('search')}<input id="mod-search" type="search" value="${esc(query)}" placeholder="Search mods, authors, or descriptions" aria-label="Search mods"><kbd>⌘ K</kbd></label><div class="filter-track selection-track"><div class="selection-highlight" aria-hidden="true" hidden></div><div class="filter-bar" aria-label="Mod categories">${['All mods','Visuals','Parts','Gameplay','Utilities'].map(c=>`<button class="filter-button ${category===c?'active':''}" data-category="${c}" aria-pressed="${category===c}">${c}</button>`).join('')}</div></div><div id="catalog"></div>`;renderCatalog();positionSelections();
}
function renderCatalog(){
 const mods=MODS.filter(m=>(category==='All mods'||m.category===category)&&`${m.name} ${m.author} ${m.description}`.toLowerCase().includes(query.toLowerCase()));
 const featured=false;
 $('#catalog').innerHTML=(featured?`<section class="featured" aria-label="Featured mod Parallax"><img class="featured-image" src="${ART}" alt="Illustrative monochrome lunar valley beneath a distant planet"><div class="featured-content"><span class="feature-label">${icon('orbit')} FEATURED MOD</span><h2>Parallax</h2><p>Bring every world closer.</p><button class="button" data-detail="parallax">View mod ${icon('arrowRight')}</button></div><span class="featured-art-note">ILLUSTRATIVE ARTWORK</span></section>`:'')+`<div class="section-header"><h2>${query?'Search results':category==='All mods'?'Explore the catalog':category}</h2><span>${mods.length} mods</span></div>`+(mods.length?`<div class="mod-grid">${mods.map(card).join('')}</div>`:`<div class="empty-state">${icon('search')}<h2>No mods found</h2><p>Try a different name, author, or category.</p><button class="button button-text" data-action="clear-search">Clear search</button></div>`);
}
function card(m){const installed=profile().installed.includes(m.id),queued=queue().some(q=>q.id===m.id&&q.type==='install');return `<article class="mod-card"><button class="mod-list-name" data-detail="${m.id}"><span class="mod-symbol">${icon(m.icon)}</span><span><strong>${esc(m.name)}</strong><small>${esc(m.description)}</small></span></button><span class="row-version">${esc(m.version)}</span><button class="button button-outline" data-${installed?'detail':'install'}="${m.id}">${installed?'Installed':queued?'Queued':'Add'}</button></article>`;}
function renderInstalled(){
 const count=profile().installed.length;
 if(!count){$('#page-content').innerHTML=heading('Installed mods','')+`<section class="setup-empty"><span class="empty-symbol">${icon('box')}</span><h2>No mods yet</h2><p>Find something for your next mission.</p><button class="button button-primary" data-page="discover">Browse mods</button></section>`;return;}
 const mods=profile().installed.map(find).filter(m=>`${m.name} ${m.author}`.toLowerCase().includes(installedQuery.toLowerCase()));
 $('#page-content').innerHTML=heading('Installed mods',`${count} mod${count===1?'':'s'} in this profile`)+`<label class="search-wrap">${icon('search')}<input id="installed-search" type="search" value="${esc(installedQuery)}" placeholder="Find an installed mod" aria-label="Search installed mods"></label><div class="data-list"><div id="installed-rows">${installedRows(mods)}</div></div>`;
}
function installedRows(mods){return mods.length?mods.map(m=>`<div class="data-row"><button class="row-name" data-detail="${m.id}"><span class="row-icon">${icon(m.icon)}</span><span><strong>${esc(m.name)}</strong><small>${esc(m.author)}</small></span></button><span class="row-version">${esc(m.version)}</span><button class="icon-button" data-remove="${m.id}" aria-label="Queue removal of ${esc(m.name)}">${icon('trash')}</button></div>`).join(''):'<div class="empty-state"><h2>No matching mods</h2><p>Try another name or author.</p></div>';}
function renderProfiles(){
 $('#page-content').innerHTML=heading('Your profiles','A different setup for every kind of mission.',`<button class="button button-primary" data-action="new-profile">${icon('plus')}New profile</button>`)+`<div class="profile-list">${state.profiles.map(p=>`<article class="profile-card ${p.id===state.active?'selected':''}"><div class="profile-info"><span class="row-icon">${icon(p.id==='stock'?'shield':p.id==='test'?'wrench':'orbit')}</span><div><h2>${esc(p.name)}</h2><p>KSP 1.12.5 <span class="status-separator">/</span> ${p.installed.length} mods</p><p style="font-family:var(--sans)">${esc(p.description)}</p></div></div><div class="profile-footer">${p.id===state.active?'<span class="active-label">ACTIVE PROFILE</span>':`<button class="button button-outline" data-profile="${esc(p.id)}">Switch profile ${icon('arrowRight')}</button>`}</div></article>`).join('')}</div><p class="info-note">Each demo profile has its own mods, pending changes, and recovery points. Your actual KSP folders remain untouched.</p>`;
}
function renderConfiguration(){
 $('#page-content').innerHTML=heading('Configuration','Manage this setup.')+`<div class="configuration-list"><div class="configuration-row"><div><h2>Game version</h2><p>KSP 1.12.5 · sample installation</p></div></div><div class="configuration-row"><div><h2>Diagnostics</h2><p>Check dependencies, configuration files, and startup errors.</p></div><button class="button button-outline" data-page="diagnose">Open diagnostics</button></div><div class="configuration-row"><div><h2>Recovery points</h2><p>Review earlier setups and restore sample mod changes.</p></div><button class="button button-outline" data-action="history">View recovery points</button></div></div>`;
}
function renderDiagnose(){
 const fixed=profile().fixed;
 $('#page-content').innerHTML=heading('Diagnostics','Understand what happened. Know what to do next.',`<button class="button button-outline" data-page="configuration">Back to configuration</button><button class="button button-primary" data-action="scan" ${scanning?'disabled':''}>${icon('pulse')}${scanning?'Scanning…':scanned?'Run again':'Run diagnosis'}</button>`)+`<section class="diagnostic-intro"><span class="row-icon">${icon(scanned?(fixed?'shield':'alert'):'pulse')}</span><div><h2>${scanning?'Reading the sample installation…':scanned?(fixed?'Your demo setup looks good.':'One issue needs a closer look.'):'A clearer picture of your setup.'}</h2><p>${scanning?'Checking mod records, dependencies, and a sample startup log.':scanned?'Results from simulated checks. No real game files were read.':'Check dependencies, conflicting files, and startup errors in one place.'}</p>${scanning?'<div class="scan-progress"><span></span></div>':''}</div></section>`+(scanned&&!scanning?`<div class="scan-complete">${icon('check')}Sample scan complete · ${profile().installed.length} mods checked</div>${[['Game version','KSP 1.12.5 · sample installation','Pass'],['Required dependencies','All installed dependencies are present.','Pass'],['Configuration files',fixed?'No duplicate configuration detected.':'Two EVE configurations target the same cloud layer.',fixed?'Pass':'Review'],['Startup log',fixed?'No matching configuration error remains.':'A sample configuration error was found.',fixed?'Pass':'Review']].map(([name,desc,result])=>`<div class="diagnostic-check"><div><strong>${name}</strong><p>${desc}</p></div><span class="check-label">${icon(result==='Pass'?'check':'alert')}${result}</span></div>`).join('')}${!fixed?`<section class="issue"><div class="issue-heading">${icon('alert')}Duplicate cloud configuration</div><p>Two sample configuration files define the same EVE cloud layer. Keep the profile configuration and remove the older duplicate. A recovery point would be created first.</p><pre>GameData/VisualPack/Clouds.cfg<br>GameData/VisualPack-Old/Clouds.cfg<br><br>[DEMO LOG] Duplicate CLOUD_LAYER: Kerbin-Main</pre><div class="issue-actions"><button class="button button-primary" data-action="repair">${icon('wrench')}Review repair</button></div></section>`:''}`:!scanning?`<div class="diagnostic-check"><div><strong>Dependencies & compatibility</strong><p>Find missing requirements and declared version conflicts.</p></div>${icon('layers')}</div><div class="diagnostic-check"><div><strong>File ownership & duplicates</strong><p>Understand which mod supplied a conflicting file.</p></div>${icon('folder')}</div><div class="diagnostic-check"><div><strong>Startup log</strong><p>Turn an error into a specific, reviewable next step.</p></div>${icon('code')}</div><p class="info-note">Try the diagnosis to explore a sample cloud-configuration conflict and its repair.</p>`:'');
}
function openDialog(title,subtitle,body,footer='',options={}){
 closeSidebar();focusReturn=document.activeElement;const overlay=$('#overlay');overlay.hidden=false;overlay.innerHTML=`<section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title">${options.image?`<img class="dialog-image" src="${ART}" alt="Illustrative lunar landscape">`:''}<div class="dialog-header"><div><h2 id="dialog-title">${title}</h2>${subtitle?`<p>${subtitle}</p>`:''}</div><button class="icon-button" data-action="close" aria-label="Close dialog">${icon('close')}</button></div><div class="dialog-body">${body}</div>${footer?`<div class="dialog-footer">${footer}</div>`:''}</section>`;overlay.querySelector('button,input,select,textarea')?.focus();
}
function closeDialog(){if(busy)return;$('#overlay').hidden=true;$('#overlay').innerHTML='';if(focusReturn?.isConnected)focusReturn.focus();}
function showDetail(id,tab='Overview'){
 const m=find(id);if(!m)return;
 const existing=activeMod===id?$('#detail-tabs-track'):null;
 activeMod=id;detailTab=tab;
 const installed=profile().installed.includes(id),queued=queue().some(q=>q.id===id&&q.type==='install');
 const tabs=`<div class="detail-track selection-track" id="detail-tabs-track"><div class="selection-highlight" aria-hidden="true" hidden></div><div class="detail-tabs">${['Overview','Dependencies','Versions'].map(t=>`<button data-detail-tab="${t}" class="${tab===t?'active':''}" aria-pressed="${tab===t}">${t}</button>`).join('')}</div></div>`;
 let body='';
 if(tab==='Overview')body=`<p class="detail-description">${m.detail}</p><dl class="detail-meta"><div><dt>AUTHOR</dt><dd>${m.author}</dd></div><div><dt>CATEGORY</dt><dd>${m.category}</dd></div><div><dt>GAME VERSION</dt><dd>KSP 1.12.5 · demo metadata</dd></div><div><dt>DOWNLOAD SIZE</dt><dd>${m.size} MB · sample</dd></div></dl>`;
 if(tab==='Dependencies')body=m.deps.length?m.deps.map(dep=>`<div class="dependency"><strong>${find(dep).name}</strong><span>${profile().installed.includes(dep)?'Installed':'Will be queued'}</span></div>`).join(''):'<p class="detail-description">This sample mod has no required dependencies.</p>';
 if(tab==='Versions')body=`<div class="dependency"><strong>Version ${m.version}</strong><span>KSP 1.12.5 · sample</span></div><p class="info-note">The prototype uses one example version per mod. A live catalog would provide release history and compatibility evidence.</p>`;
 const footer=`<span>Sample catalog · v${m.version}</span><div style="display:flex;gap:10px"><button class="button ${installed?'button-outline':'button-primary'}" data-${installed?'remove':'install'}="${id}">${icon(installed?'trash':queued?'check':'plus')}${installed?'Remove':queued?'Queued':'Queue install'}</button></div>`;
 if(existing){
  existing.querySelectorAll('[data-detail-tab]').forEach(button=>{const selected=button.dataset.detailTab===tab;button.classList.toggle('active',selected);button.setAttribute('aria-pressed',String(selected));});
  $('#mod-detail-body').innerHTML=body;$('#overlay .dialog-footer').innerHTML=footer;
  positionSelectionHighlight(existing);
 }else{
  openDialog(m.name,`by ${m.author} / ${m.category}`,tabs+`<div id="mod-detail-body">${body}</div>`,footer);
  positionSelectionHighlight($('#detail-tabs-track'),false);
 }
}
function addInstall(id,automatic=false){
 const m=find(id);if(!m)return;if(profile().installed.includes(id)){toast(`${m.name} is already installed.`);return;}
 const added=[];function add(modId){if(profile().installed.includes(modId)||queue().some(q=>q.id===modId&&q.type==='install'))return;const mod=find(modId);mod.deps.forEach(add);state.queues[state.active]=queue().filter(q=>!(q.id===modId&&q.type==='remove'));queue().push({type:'install',id:modId,required:modId!==id});added.push(modId)}add(id);save();renderChrome();if(page==='discover')renderCatalog();if(page==='chat')renderChat();
 if(!$('#overlay').hidden&&activeMod===id)showDetail(id,detailTab);if(!automatic)toast(added.length?`${m.name} queued${added.length>1?` with ${added.length-1} required ${added.length===2?'dependency':'dependencies'}`:''}. Review changes before applying.`:`${m.name} is already in the queue.`);
}
function addRemoval(id){
 const dependents=profile().installed.map(find).filter(m=>m.deps.includes(id)&&!queue().some(q=>q.id===m.id&&q.type==='remove'));
 if(dependents.length){toast(`${find(id).name} is required by ${dependents.map(m=>m.name).join(', ')}.`);return;}
 if(!queue().some(q=>q.id===id&&q.type==='remove'))queue().push({type:'remove',id});save();renderChrome();showQueue();
}
function showQueue(){
 const changes=queue();activeMod=null;
 const rows=changes.map((q,i)=>{const mod=find(q.id);return `<div class="queue-row"><div><span class="row-icon">${icon(q.type==='install'?'plus':q.type==='remove'?'trash':'wrench')}</span><div><strong>${q.type==='repair'?'Remove duplicate cloud configuration':mod.name}</strong><small>${q.type==='repair'?'REPAIR / VisualPack-Old/Clouds.cfg':`${q.type.toUpperCase()} / v${mod.version}${q.required?' / required dependency':''}`}</small></div></div><button class="icon-button" data-unqueue="${i}" aria-label="Remove ${esc(q.type==='repair'?'repair':mod.name)} from queue">${icon('close')}</button></div>`}).join('');
 const total=changes.filter(q=>q.type==='install').reduce((s,q)=>s+find(q.id).size,0);
 openDialog('Review changes',`${esc(profile().name)} / KSP 1.12.5`,changes.length?`<div class="queue-notice">${icon('shield')}<span>A recovery point is created before applying this plan. This preview only changes its own sample data.</span></div>${rows}<div class="queue-summary"><span>${changes.length} change${changes.length===1?'':'s'}</span><span>${total} MB estimated · sample</span></div>`:`<div class="empty-state">${icon('check')}<h2>All caught up.</h2><p>Queue a mod or a repair to review it here.</p></div>`,`<span>Simulation · no KSP files changed</span><button class="button ${changes.length?'button-primary':'button-outline'}" data-action="${changes.length?'apply':'close'}">${changes.length?'Apply demo changes':'Close'}${icon(changes.length?'arrowRight':'check')}</button>`);
}
function applyQueue(){
 const problems=[];const changes=queue();const finalInstalled=new Set(profile().installed);changes.filter(q=>q.type==='install').forEach(q=>finalInstalled.add(q.id));changes.filter(q=>q.type==='remove').forEach(q=>finalInstalled.delete(q.id));for(const id of finalInstalled){for(const dep of find(id).deps)if(!finalInstalled.has(dep))problems.push(`${find(id).name} requires ${find(dep).name}`)}
 if(problems.length){toast(problems[0]+'. Restore the dependency to this plan.');return;}
 const active=state.active;busy=true;openDialog('Applying demo changes','This is a simulated operation.',`<div class="queue-notice">${icon('shield')}<span>Creating a sample recovery point, then updating the demo profile.</span></div><div class="scan-progress"><span></span></div>`);
 setTimeout(()=>{
  const p=state.profiles.find(p=>p.id===active);(state.snapshots[active]||(state.snapshots[active]=[])).unshift({at:new Date().toISOString(),installed:[...p.installed],fixed:p.fixed});state.snapshots[active]=state.snapshots[active].slice(0,8);
  for(const q of state.queues[active]||[]){if(q.type==='install'&&!p.installed.includes(q.id))p.installed.push(q.id);if(q.type==='remove')p.installed=p.installed.filter(id=>id!==q.id);if(q.type==='repair')p.fixed=true;}
  state.queues[active]=[];busy=false;save();closeDialog();renderChrome();renderPage();toast('Demo changes applied. Recovery point saved.');
 },1000);
}
function scan(){if(scanning)return;scanning=true;scanned=false;go('diagnose');renderDiagnose();setTimeout(()=>{scanning=false;scanned=true;if(page==='diagnose')renderDiagnose();},1100)}
function repair(){if(!queue().some(q=>q.type==='repair'))queue().push({type:'repair',id:'cloud-repair'});save();renderChrome();showQueue();}
let renderedChatThread=null,renderedChatCount=0,renderedChatMode=null,chatFollowLatest=true;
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
 const dock=$('#assistant-dock');if(dock.hidden)return;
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
 if(event.button!==0||!event.isPrimary||event.target.closest('button')||!messages.length)return;
 event.preventDefault();
 drawerDrag={id:event.pointerId,target:event.currentTarget,y:event.clientY,height:$('#conversation-drawer').getBoundingClientRect().height,mode:chatModes[state.active]||'collapsed',size:chatSizes[state.active],moved:false};
 event.currentTarget.setPointerCapture(event.pointerId);
}
function chatMessage(message,extra=''){
 return `<article class="chat-message from-${message.role} ${extra}"><div>${message.html||esc(message.text).replace(/\n/g,'<br>')}</div></article>`;
}
function renderChat(){
 const dock=$('#assistant-dock'),log=$('#chat-messages');
 dock.hidden=!state.chatEnabled;
 const mode=messages.length?(chatModes[state.active]||'collapsed'):'collapsed',open=mode!=='collapsed';
 dock.dataset.mode=mode;
 dock.toggleAttribute('data-resized',chatSizes[state.active]!==undefined);
 if(chatSizes[state.active]!==undefined)dock.style.setProperty('--drawer-height',`${chatSizes[state.active]}px`);else dock.style.removeProperty('--drawer-height');
 $('#drawer-resize').hidden=!messages.length;
 const drawer=$('#conversation-drawer');drawer.inert=!open;drawer.setAttribute('aria-hidden',String(!open));
 $('#reopen-conversation').hidden=!messages.length||open;
 $('#reopen-conversation').setAttribute('aria-expanded',String(open));
 const expand=$('#expand-conversation'),expanded=mode==='expanded';
 expand.setAttribute('aria-label',expanded?'Show latest exchange':'Expand conversation');
 expand.title=expanded?'Show latest exchange':'Expand conversation';
 expand.innerHTML=icon(expanded?'contract':'expand');
 log.setAttribute('aria-label',`${expanded?'Full conversation':'Latest exchange'} for ${profile().name}`);
 const input=$('#chat-input');input.setAttribute('aria-label',`Message for ${profile().name}`);
 if(document.activeElement!==input)input.value=chatDrafts[state.active]||'';
 const first=expanded?0:Math.max(0,messages.length-2),sameThread=renderedChatThread===messages;
 if(!sameThread||renderedChatCount!==messages.length||renderedChatMode!==mode){
  log.innerHTML=messages.slice(first).map((m,i)=>chatMessage(m,sameThread&&first+i>=renderedChatCount?'is-new':'')).join('');
  chatFollowLatest=true;log.scrollTop=log.scrollHeight;
 }
 renderedChatThread=messages;renderedChatCount=messages.length;renderedChatMode=mode;
 updateDrawerBounds();
}
function showConversation(){
 delete chatSizes[state.active];
 chatModes[state.active]=chatModes[state.active]==='expanded'?'latest':'expanded';renderChat();$('#expand-conversation').focus({preventScroll:true});
}
function showChat(){if(!state.chatEnabled){toast('Enable Chat in Settings first.');return false;}return true;}
function ask(text){
 text=text.trim();if(!text||!showChat())return;
 if(chatModes[state.active]!=='expanded')chatModes[state.active]=chatSizes[state.active]!==undefined?'expanded':'latest';
 messages.push({role:'user',text});const t=text.toLowerCase();let reply;
 if(/visual|graphic|parallax|beautiful/.test(t)){
  go('discover');category='Visuals';renderDiscover();
  reply={role:'assistant',html:'<p>Showing visual mods for this profile. Open a mod to inspect it, or add it to your change plan.</p>'};
 }else if(/check|diagnos|error|crash|broken/.test(t)){
  go('diagnose');reply={role:'assistant',html:'<p>Diagnostics is open for this profile. Run a check to see the sample findings.</p>'};
 }else if(/setting|configur|game version/.test(t)){
  go('configuration');reply={role:'assistant',html:'<p>Configuration is open for this profile.</p>'};
 }else if(/compatib|version|depend/.test(t))reply={role:'assistant',html:'<p>Dependencies are other mods a mod needs to work. Required dependencies are included when you queue an installation.</p>'};
 else reply={role:'assistant',html:`<p>This is a sample conversation for ${esc(profile().name)}. Try asking for visual mods, a setup check, or an explanation of dependencies.</p>`};
 messages.push(reply);renderChat();
}
function showNewProfile(){openDialog('Create a profile','A separate setup for your next idea.',`<form id="profile-form"><label class="field">Profile name<input name="name" id="new-profile-name" required maxlength="40" placeholder="e.g. Deep space" autocomplete="off"></label><label class="field">Start with<select name="source"><option value="empty">Clean sample installation</option><option value="clone">Clone ${esc(profile().name)}</option></select></label><p class="info-note">Creates a demo profile inside this browser. No folders are copied.</p></form>`,`<span>KSP 1.12.5 · demo</span><button class="button button-primary" type="submit" form="profile-form">Create profile ${icon('plus')}</button>`);$('#new-profile-name').focus();}
function showHistory(){const history=state.snapshots[state.active]||[];openDialog('Recovery points',`${esc(profile().name)} / sample history`,history.length?history.map((snap,i)=>`<div class="history-item"><div><strong>${i===0?'Latest recovery point':'Recovery point'}</strong><div class="mono muted" style="margin-top:5px">${new Date(snap.at).toLocaleString()} / ${snap.installed.length} mods</div></div><button class="button button-outline" data-restore="${i}">Restore</button></div>`).join(''):'<p class="detail-description">No recovery points yet. Apply a sample change plan to create one.</p>',`<span>Restores demo state only</span><button class="button button-outline" data-action="close">Close</button>`);}
function restore(index){const snapshots=state.snapshots[state.active]||[],snap=snapshots[index];if(!snap)return;const previous={at:new Date().toISOString(),installed:[...profile().installed],fixed:profile().fixed};profile().installed=[...snap.installed];profile().fixed=snap.fixed;state.snapshots[state.active]=[previous,...snapshots].slice(0,8);state.queues[state.active]=[];save();closeDialog();renderChrome();renderPage();toast('Demo recovery point restored. Previous state saved.');}
function settings(){openDialog('Settings','',`<div class="setting-row"><div>Appearance<p>Light or dark mode</p></div><button class="button button-outline" data-action="theme">${state.theme==='dark'?'Switch to light':'Switch to dark'}</button></div><div class="setting-row"><div>Chat<p>Show the assistant on every page</p></div><button class="chat-setting-switch" role="switch" aria-label="Show Chat" aria-checked="${state.chatEnabled}" data-action="toggle-chat"><span></span></button></div><div class="setting-row"><div>AI connection<p>Simulated assistant · no provider connected</p></div><span class="mono muted">DEMO</span></div><div class="setting-row"><div>Application<p>Local-first, open-source product concept</p></div><span class="mono muted">PROTOTYPE</span></div><p class="info-note">This preview stores sample profiles and changes in your browser. Resetting clears this prototype’s sample data only.</p><button class="button button-outline" data-action="reset">Reset demo data</button>`);}
function showMcp(){openDialog('MCP connection','The same capabilities, available to your assistant.',`<p class="detail-description">The proposed MCP server would expose the same catalog, profiles, diagnostics, and reviewable change plans as this interface.</p><pre class="settings-code">mods.search\nmods.inspect\nprofiles.list\ndiagnostics.run\nchanges.plan\nchanges.apply\nrecovery.restore</pre><p class="info-note">Interface concept only. No MCP server is running or configured by this prototype.</p>`,`<span>Not connected</span><button class="button button-outline" data-action="close">Got it</button>`);}
document.addEventListener('click',e=>{
 const button=e.target.closest('button,[data-detail],a.brand');if(!button||busy)return;
 if(button.dataset.profileOptions){const rect=button.getBoundingClientRect();showProfileMenu(button.dataset.profileOptions,rect.right,rect.bottom,button);return;}
 if(button.dataset.profileCommand){editProfile(button.dataset.profileId,button.dataset.profileCommand);return;}
 if(button.dataset.confirmDelete){
  const id=button.dataset.confirmDelete,index=state.profiles.findIndex(p=>p.id===id);if(index<0||state.profiles.length===1)return;
  const name=state.profiles[index].name,wasActive=state.active===id;
  state.profiles.splice(index,1);delete state.queues[id];delete state.snapshots[id];
  closeDialog();
  if(wasActive)switchProfile(state.profiles[Math.min(index,state.profiles.length-1)].id);
  else{save();renderProfileList();}
  delete profileViews[id];delete chatThreads[id];delete chatDrafts[id];delete chatModes[id];delete chatSizes[id];toast(`${name} deleted.`);return;
 }
 if(button.matches('a.brand')){e.preventDefault();go('installed');return;}
 if(button.dataset.page){go(button.dataset.page);return;}
 if(button.dataset.category){category=button.dataset.category;document.querySelectorAll('[data-category]').forEach(el=>{el.classList.toggle('active',el.dataset.category===category);el.setAttribute('aria-pressed',String(el.dataset.category===category))});positionSelections();renderCatalog();return;}
 if(button.dataset.detail){showDetail(button.dataset.detail);return;}
 if(button.dataset.detailTab){showDetail(activeMod,button.dataset.detailTab);return;}
 if(button.dataset.install){addInstall(button.dataset.install);return;}
 if(button.dataset.remove){addRemoval(button.dataset.remove);return;}
 if(button.dataset.profile){switchProfile(button.dataset.profile);return;}
 if(button.dataset.prompt){ask(button.dataset.prompt);return;}
 if(button.dataset.askMod){const name=find(button.dataset.askMod).name;closeDialog();ask(`Tell me about ${name}`);return;}
 if(button.dataset.unqueue!==undefined){const index=Number(button.dataset.unqueue),removed=queue()[index];if(removed?.type==='install'){const dependents=queue().filter(q=>q.type==='install'&&find(q.id).deps.includes(removed.id));if(dependents.length){toast(`Required by ${dependents.map(q=>find(q.id).name).join(', ')}. Remove those first.`);return;}}queue().splice(index,1);save();renderChrome();showQueue();return;}
 if(button.dataset.restore!==undefined){restore(Number(button.dataset.restore));return;}
 switch(button.dataset.action){
 case 'toggle-chat':{const returnTo=focusReturn;state.chatEnabled=!state.chatEnabled;save();renderChat();settings();focusReturn=returnTo;$('#overlay [data-action="toggle-chat"]').focus();break;}
 case 'sidebar':{const opened=$('#app').classList.toggle('sidebar-open');$('#sidebar-toggle').setAttribute('aria-expanded',String(opened));$('#sidebar-scrim').hidden=!opened;break;}
 case 'theme':state.theme=state.theme==='dark'?'light':'dark';paintTheme();save();if(!$('#overlay').hidden&&$('#dialog-title')?.textContent==='Settings')settings();break;
 case 'chat':if(showChat())$('#chat-input').focus();break;
 case 'conversation':showConversation();break;
 case 'collapse-chat':chatModes[state.active]='collapsed';renderChat();$('#reopen-conversation').focus({preventScroll:true});break;
 case 'reopen-chat':chatModes[state.active]=chatSizes[state.active]!==undefined?'expanded':'latest';renderChat();$('#expand-conversation').focus({preventScroll:true});break;
 case 'profiles':go('profiles');break;
 case 'settings':settings();break;
 case 'mcp':showMcp();break;
 case 'queue':showQueue();break;
 case 'close':closeDialog();break;
 case 'apply':applyQueue();break;
 case 'scan':scan();break;
 case 'repair':repair();break;
 case 'explain-issue':ask('Explain the duplicate cloud configuration issue');break;
 case 'visual-plan':addInstall('parallax',true);addInstall('waterfall',true);toast('Visual upgrades added to your shared change queue.');break;
 case 'new-profile':showNewProfile();break;
 case 'history':showHistory();break;
 case 'clear-search':query='';category='All mods';renderDiscover();$('#mod-search').focus();break;
 case 'launch':openDialog('Ready for launch?',`${esc(profile().name)} / KSP 1.12.5`,`<p class="detail-description">A real installation would launch KSP with the active profile. This is a clickable interface prototype, so launching the game is simulated.</p><dl class="detail-meta"><div><dt>ACTIVE PROFILE</dt><dd>${esc(profile().name)}</dd></div><div><dt>INSTALLED MODS</dt><dd>${profile().installed.length}</dd></div></dl>`,`<span>No game will be started</span><button class="button button-primary" data-action="close">Return to workspace ${icon('arrowRight')}</button>`);break;
 case 'reset':Object.keys(profileViews).forEach(key=>delete profileViews[key]);state=fresh();messages=[];Object.keys(chatThreads).forEach(id=>delete chatThreads[id]);Object.keys(chatDrafts).forEach(id=>delete chatDrafts[id]);Object.keys(chatModes).forEach(id=>delete chatModes[id]);Object.keys(chatSizes).forEach(id=>delete chatSizes[id]);chatThreads[state.active]=messages;scanned=false;save();closeDialog();paintTheme();go('installed');renderChat();toast('Demo reset to its starting state.');break;
 }
});
document.addEventListener('input',e=>{if(e.target.id==='chat-input')chatDrafts[state.active]=e.target.value;if(e.target.id==='mod-search'){query=e.target.value;renderCatalog();}if(e.target.id==='installed-search'){installedQuery=e.target.value;const mods=profile().installed.map(find).filter(m=>`${m.name} ${m.author}`.toLowerCase().includes(installedQuery.toLowerCase()));$('#installed-rows').innerHTML=installedRows(mods);}});
document.addEventListener('submit',e=>{
 if(e.target.id==='edit-profile-form'){
  e.preventDefault();const p=state.profiles.find(p=>p.id===e.target.dataset.id),name=String(new FormData(e.target).get('name')).trim();
  if(!p||!name){$('#edit-profile-name').focus();return;}
  if(e.target.dataset.mode==='rename'){
   p.name=name;save();closeDialog();renderProfileList();toast('Profile renamed.');
  }else{
   const id='profile-'+Date.now().toString(36),copy={...p,id,name,installed:[...p.installed]};
   state.profiles.splice(state.profiles.indexOf(p)+1,0,copy);state.queues[id]=[];state.snapshots[id]=[];save();switchProfile(id);toast(`${name} created.`);
  }
  return;
 }
 if(e.target.id==='chat-form'){e.preventDefault();const input=$('#chat-input'),text=input.value;input.value='';chatDrafts[state.active]='';ask(text);input.focus({preventScroll:true});}
 if(e.target.id==='profile-form'){e.preventDefault();const form=new FormData(e.target),name=String(form.get('name')).trim();if(!name){$('#new-profile-name').focus();return;}const id='profile-'+Date.now().toString(36);state.profiles.push({id,name,description:'Your next mission starts here.',installed:form.get('source')==='clone'?[...profile().installed]:[],fixed:form.get('source')==='clone'?profile().fixed:true});save();switchProfile(id);toast(`${name} created.`);}
});
$('#overlay').addEventListener('click',e=>{if(e.target===$('#overlay'))closeDialog()});
document.addEventListener('keydown',e=>{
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
  if($('#overlay').hidden&&e.target.closest('#assistant-dock')&&chatModes[state.active]!=='collapsed'){
   e.preventDefault();chatModes[state.active]=chatModes[state.active]==='expanded'?'latest':'collapsed';renderChat();$('#chat-input').focus({preventScroll:true});return;
  }
  closeDialog();closeSidebar();return;
 }
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(page!=='discover')go('discover');$('#mod-search').focus();return;}
 if(e.key==='Enter'&&e.target.matches('[data-detail][role="button"]')){showDetail(e.target.dataset.detail);return;}
 if(e.target.id==='chat-input'&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#chat-form').requestSubmit();return;}
 if(e.key==='Tab'&&!$('#overlay').hidden){const items=[...$('#overlay').querySelectorAll('button,input,select,textarea,a[href]')].filter(el=>!el.disabled&&el.offsetParent!==null);if(!items.length)return;const first=items[0],last=items[items.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}
});
if(window.innerWidth<=900)$('#app').classList.remove('chat-open');
hydrate();renderChrome();renderPage();renderChat();

$('#sidebar-scrim').addEventListener('click',closeSidebar);
window.addEventListener('resize',()=>{finishProfileDrag();profileDropCleanup?.();closeProfileMenu();positionSelections(false);});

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
drawerLog.addEventListener('scroll',()=>{chatFollowLatest=drawerLog.scrollHeight-drawerLog.clientHeight-drawerLog.scrollTop<24;});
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
