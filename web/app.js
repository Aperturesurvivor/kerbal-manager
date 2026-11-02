'use strict';
// Conversations and runs live on the server; appearance and drafts stay local.
let preferences={};try{preferences=JSON.parse(localStorage.getItem('kerbal-manager-ui-v2'))||{};}catch{}
let state={theme:preferences.theme||'dark',sidebarCollapsed:preferences.sidebarCollapsed===true,chatEnabled:true,profiles:[],active:null};
let B=null,csrf='',page='chat',modsView='installed',category='All mods',collection='popular',query='',installedQuery='',offset=0,onlyCompatible=true,catalog=null;
let selectedCategories=[],filterOptions=null;
let messages=[],busy=false,focusReturn=null,toastTimer,searchTimer,searchSequence=0,detailSequence=0,selected=null,detailTab='Overview',modalKind='',lastDiagnosis=null,lastJob=null,pollTimer=null,chatPending=false;
const settingsEntry=typeof location!=='undefined'&&new URLSearchParams(location.search).get('settings')==='1';
let settingsActive=false,settingsReturnFocus=null,settingsSequence=0;
function openSettingsContent(title,subtitle,body,footer='',kind='settings'){
 if(!settingsActive){settingsReturnFocus=document.activeElement;closeSidebar();}
 settingsActive=true;modalKind=kind;settingsSequence++;
 $('#overlay').hidden=true;$('#overlay').innerHTML='';
 $('#settings-page').hidden=false;$('#app').dataset.view='settings';$('#navigation').innerHTML=navigationMarkup();
 document.body.classList.toggle('settings-open',true);
 const current=['game-settings','delete-version','locate-game'].includes(kind)?'game-settings':kind;
 document.querySelectorAll('[data-settings-section]').forEach(button=>{
  if(button.dataset.settingsSection===current)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
 });
 $('#settings-content').innerHTML=`<header class="settings-page-heading"><h1 tabindex="-1">${esc(title)}</h1>${subtitle?`<p>${esc(subtitle)}</p>`:''}</header><div class="settings-page-body">${body}</div>${footer?`<footer class="settings-page-footer">${footer}</footer>`:''}`;
 $('#settings-content').scrollTop=0;$('#settings-content h1').focus({preventScroll:true});
 if(typeof positionSelections==='function')positionSelections();
}
function closeSettings(restoreFocus=true){
 if(!settingsActive)return;
 settingsActive=false;modalKind='';settingsSequence++;$('#settings-page').hidden=true;$('#settings-content').innerHTML='';
 $('#app').dataset.view=navigationPage();$('#navigation').innerHTML=navigationMarkup();
 document.body.classList.toggle('settings-open',false);
 if(typeof positionSelections==='function')positionSelections();
 if(restoreFocus&&settingsReturnFocus?.isConnected)settingsReturnFocus.focus({preventScroll:true});
}
const profileViews={},chatThreads={},chatDrafts={},changeCards={};
const chatRuns={},chatSubmitting={},chatPolls={},chatLoaded={},chatLoadSequence={},chatOlderCounts={};
const chatRequests={};
try{const drafts=JSON.parse(localStorage.getItem('vector-chat-drafts-v1'));if(drafts&&typeof drafts==='object')for(const [id,text] of Object.entries(drafts))if(typeof text==='string')chatDrafts[id]=text.slice(0,4000);}catch{}
try{const requests=JSON.parse(localStorage.getItem('vector-chat-requests-v1'));if(requests&&typeof requests==='object')for(const [id,request] of Object.entries(requests))if(request&&typeof request.id==='string'&&typeof request.text==='string')chatRequests[id]=request;}catch{}
let profileGeneration=0,statusTimer=null,statusRefreshing=false,expandedMod=null,expandedPanelId=null,chatPendingProfile=null;
function activeChatRun(run){return !!run&&['queued','running','stopping'].includes(run.status);}
function thinkingInProfile(){return !!chatSubmitting[state.active]||activeChatRun(chatRuns[state.active]);}
function syncChatPending(){chatPendingProfile=Object.keys(chatRuns).find(id=>activeChatRun(chatRuns[id]))||Object.keys(chatSubmitting).find(id=>chatSubmitting[id])||null;chatPending=!!chatPendingProfile;}
function saveChatDraft(owner,text){chatDrafts[owner]=text.slice(0,4000);try{localStorage.setItem('vector-chat-drafts-v1',JSON.stringify(chatDrafts));}catch{}}
function saveChatRequests(){try{localStorage.setItem('vector-chat-requests-v1',JSON.stringify(chatRequests));}catch{}}
function fenceConversation(owner){return chatLoadSequence[owner]=(chatLoadSequence[owner]||0)+1;}
async function loadConversation(owner=state.active,schedule=true){
 if(!owner)return null;
 const sequence=fenceConversation(owner),actionsVersion=actionRevision(owner);
 const data=await api('assistant/thread?'+new URLSearchParams({profile:owner}));
 if(sequence!==chatLoadSequence[owner]||data.profile!==owner)return null;
 const incoming=data.messages||[];
 const thread=chatThreads[owner]||(chatThreads[owner]=[]);
 if(JSON.stringify(incoming)!==JSON.stringify(thread))thread.splice(0,thread.length,...incoming);
 acceptActionSnapshot({profile:owner,actions:data.actions,permission:data.permission},actionsVersion);
 chatOlderCounts[owner]=data.olderCount||0;chatRuns[owner]=data.run;chatLoaded[owner]=true;
 if(owner===state.active)messages=chatThreads[owner];
 syncChatPending();if(owner===state.active)renderChrome();
 if(schedule&&activeChatRun(data.run))scheduleChatPoll(owner,data.run.id);
 return data;
}
function scheduleChatPoll(owner,id,delay=600){
 clearTimeout(chatPolls[owner]);
 chatPolls[owner]=setTimeout(()=>pollChatRun(owner,id).catch(handleError),delay);
}
async function pollChatRun(owner,id){
 if(chatRuns[owner]?.id!==id)return;
 const generation=profileGeneration;
 try{
  const run=await api('assistant/runs/'+encodeURIComponent(id));
  if(chatRuns[owner]?.id!==id)return;
  fenceConversation(owner);
  chatRuns[owner]=run;syncChatPending();if(owner===state.active)renderChrome();
  if(activeChatRun(run))scheduleChatPoll(owner,id);
  else await finishChatRun(owner,run,generation);
 }catch(error){
  if(chatRuns[owner]?.id===id){
   chatRuns[owner].activity='Connection lost. Reconnecting…';if(owner===state.active)renderChrome();scheduleChatPoll(owner,id,3000);
  }else throw error;
 }
}
async function finishChatRun(owner,run,generation){
 await loadConversation(owner,false);
 const current=()=>owner===state.active&&generation===profileGeneration&&chatRuns[owner]?.id===run.id;
 if(!current())return;
 const data=await api(bootstrapPath(owner));if(!current()||data.active!==owner)return;
 syncState(data);
 // Completed runs may contain effects saved by older app versions. Never let
 // an assistant completion navigate, open review UI, or replace user filters.
 for(const effect of run.effects||[]){
  if(effect.type==='diagnose')lastDiagnosis=effect.result;
 }
 renderChrome();
}
async function stopChat(){
 const owner=state.active,run=chatRuns[owner];if(!activeChatRun(run))return;
 const stopped=await api('assistant/cancel',{run:run.id});
 if(chatRuns[owner]?.id!==run.id||!activeChatRun(chatRuns[owner]))return;
 fenceConversation(owner);chatRuns[owner]=stopped;syncChatPending();renderChrome();scheduleChatPoll(owner,run.id);
}
async function submitChat(){
 const owner=state.active,input=$('#chat-input'),text=input.value;
 if(await ask(text)){
  if(chatDrafts[owner]===text)saveChatDraft(owner,'');
  if(owner===state.active&&input.value===text)input.value='';
 }
 if(owner===state.active)input.focus({preventScroll:true});
}
const profile=()=>state.profiles.find(p=>p.id===state.active);
const queue=()=>B?.queue||[];
const displayVersion=value=>String(value??'').replace(/^\d+:/,'').replace(/^v/i,'');
const bytes=n=>!n?'0 B':n>=1024**3?(n/1024**3).toFixed(1)+' GiB':n>=1024**2?(n/1024**2).toFixed(1)+' MiB':(n/1024).toFixed(0)+' KiB';
function save(){localStorage.setItem('kerbal-manager-ui-v2',JSON.stringify({theme:state.theme,sidebarCollapsed:state.sidebarCollapsed}));}
async function api(path,data){
 const response=await fetch('./api/'+path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Kerbal-CSRF':csrf},body:JSON.stringify(data)});
 let value;try{value=await response.json();}catch{throw Error('The manager is not responding. Check the serving Mac.');}
 if(!response.ok)throw Error(value.error||'The request could not be completed.');return value;
}
function handleError(error){toast(error.message||String(error));}
function syncState(data){
 B=data;csrf=data.csrf||csrf;state.profiles=data.profiles;state.active=data.active;busy=!!data.activeJob;
 messages=chatThreads[state.active]||(chatThreads[state.active]=[]);
}
function bootstrapPath(owner=state.active){return owner?'bootstrap?'+new URLSearchParams({profile:owner}):'bootstrap';}
function scheduleStatusRefresh(){clearTimeout(statusTimer);if((profile()?.running||B?.catalog?.loading)&&!busy)statusTimer=setTimeout(refreshStatus,2000);}
async function refreshStatus(){
 if(statusRefreshing||busy)return;statusRefreshing=true;
 try{await boot(false);}catch{if(profile()?.running||B?.catalog?.loading)statusTimer=setTimeout(refreshStatus,5000);}
 finally{statusRefreshing=false;}
}
async function boot(render=true){
 const generation=profileGeneration,data=await api(bootstrapPath());
 if(generation!==profileGeneration)return false;
 if(state.active&&data.active!==state.active)profileGeneration++;
 syncState(data);renderChrome();if(render)await renderPage();
 if(state.active&&!chatLoaded[state.active])await loadConversation();
 if(B.activeJob&&!pollTimer)watch(await api('jobs/'+B.activeJob),false);
 scheduleStatusRefresh();return true;
}
async function persistProfileOrder(){
 try{await api('profile-order',{order:state.profiles.map(p=>p.id)});}catch(error){await boot(false);throw error;}
}
function navigationPage(){if(settingsActive)return 'settings';return page==='installed'||page==='discover'?'mods':page==='diagnose'?'configuration':page;}
function navigationMarkup(){return [['chat','Chat'],['mods','Mods'],['configuration','Config']].map(([id,label])=>`<button class="workspace-tab ${navigationPage()===id?'active':''}" data-page="${id}" ${navigationPage()===id?'aria-current="page"':''}>${label}</button>`).join('');}
function renderChrome(){
 renderProfileList();$('#app').dataset.view=navigationPage();
 $('#navigation').innerHTML=navigationMarkup();
 const modJob=hasActiveModActions()||B.recentJobs?.some(j=>j.id===B.activeJob&&j.chatAction);
 $('#queue-status').hidden=!busy||!!modJob;
 $('#queue-status').textContent='View operation';
 document.querySelector('[data-action="launch"]').disabled=!profile()||(!profile()?.available&&!profile()?.draft)||busy||profile()?.running||profile()?.needsRecovery;
 document.querySelector('[data-action="new-profile"]').disabled=busy;
 document.querySelectorAll('[data-profile-options]').forEach(button=>button.disabled=busy);
 paintTheme();positionSelections();renderChat();
 $('#chat-input').disabled=!profile()||thinkingInProfile();
 const send=$('#chat-form button[type="submit"]'),stop=$('#stop-chat'),running=activeChatRun(chatRuns[state.active]);
 send.disabled=!profile()||thinkingInProfile()||!!permissionSaving[state.active];send.hidden=running;
 stop.hidden=!running;syncPermissionPicker();stop.disabled=chatRuns[state.active]?.status==='stopping';
}
function syncSidebar(){
 const app=$('#app'),mobile=window.matchMedia('(max-width:700px)').matches;
 app.classList.toggle('sidebar-collapsed',state.sidebarCollapsed);
 const expanded=mobile?app.classList.contains('sidebar-open'):!state.sidebarCollapsed;
 $('#profile-sidebar').inert=!expanded;
 document.querySelectorAll('[data-action="sidebar"]').forEach(button=>{
  const label=mobile?(expanded?'Close profiles':'Open profiles'):(expanded?'Collapse sidebar':'Expand sidebar');
  button.setAttribute('aria-expanded',String(expanded));button.setAttribute('aria-label',label);button.title=label;
 });
}
function toggleSidebar(){
 finishProfileDrag();profileDropCleanup?.();closeProfileMenu();
 if(window.matchMedia('(max-width:700px)').matches){const open=$('#app').classList.toggle('sidebar-open');$('#sidebar-scrim').hidden=!open;}
 else{state.sidebarCollapsed=!state.sidebarCollapsed;save();}
 syncSidebar();positionSelections();
}
function closeSidebar(){$('#app').classList.remove('sidebar-open');$('#sidebar-scrim').hidden=true;syncSidebar();}
async function switchProfile(id){
 if(busy)throw Error('Wait for the operation to finish before switching profiles.');
 closeSettings(false);
 finishDrawerResize(false);const generation=++profileGeneration;++detailSequence;
 if(state.active)profileViews[state.active]={page,modsView,category,collection,query,installedQuery,offset,onlyCompatible,selectedCategories:[...selectedCategories],scroll:$('#main').scrollTop};
 const data=await api('active',{profile:id});if(generation!==profileGeneration)return;
 syncState(data);selected=null;expandedMod=null;lastDiagnosis=null;lastJob=null;
 const view=profileViews[id]||{page:'chat',modsView:'installed',category:'All mods',collection:'popular',query:'',installedQuery:'',offset:0,onlyCompatible:true,scroll:0};
 ({page,modsView,category,collection,query,installedQuery,offset,onlyCompatible}=view);selectedCategories=[...(view.selectedCategories||[])];
 closeDialog();renderChrome();await renderPage();$('#main').scrollTop=view.scroll;closeSidebar();await loadConversation(id);
}
async function go(next){closeSettings(false);++detailSequence;page=next==='mods'?modsView:next;if(page==='installed'||page==='discover')modsView=page;selected=null;expandedMod=null;closeSidebar();renderChrome();await renderPage();$('#main').scrollTop=0;}
function heading(title,subtitle,actions=''){return `<div class="page-heading"><div><h1>${esc(title)}</h1>${subtitle?`<p>${esc(subtitle)}</p>`:''}</div>${actions?`<div class="heading-actions">${actions}</div>`:''}</div>`;}
function setupNotice(){return `<section class="setup-empty"><h2>Choose a game version</h2><p>You can finish setting up this profile in Configuration.</p><button class="button button-primary" data-page="configuration">Configure profile</button></section>`;}
function unavailable(){const p=profile();$('#page-content').innerHTML=heading('Installation unavailable','The saved folder could not be read.')+`<section class="configuration-row"><div><h2>${esc(p.name)}</h2><p class="break-path">${esc(p.path)}</p><p>Your profile and pending changes are retained.</p></div><button class="button button-outline" data-page="configuration">Open Configuration</button></section>`;}
async function renderPage(){
 rememberSelectionPositions($('#page-content'));
 if(page==='chat'){$('#page-content').innerHTML='';renderChat();return;}
 if(!profile()){$('#page-content').innerHTML=heading('Create a profile','Choose a game version whenever you’re ready.')+`<button class="button button-primary" data-action="new-profile">${icon('plus')}New profile</button>`;return;}
 if(!profile().available&&!profile().draft&&page!=='configuration'){unavailable();return;}
 if(page==='installed')renderInstalled();
 if(page==='discover')await renderDiscover();
 if(page==='configuration')renderConfiguration();
 if(page==='diagnose')renderDiagnose();
 renderChat();
}
function renderInstalled(){
 if(profile().draft){$('#page-content').innerHTML=heading('Mods','This profile is ready to set up.',modsPicker())+setupNotice();return;}
 const managed=B.inventory.managed.filter(m=>!m.official).filter(m=>`${m.name} ${m.author}`.toLowerCase().includes(installedQuery.toLowerCase()));
 $('#page-content').innerHTML=heading('Mods',`${profile().modCount} managed mod${profile().modCount===1?'':'s'} in this profile`,modsPicker())+(!profile().managed?'<p class="info-note">This installation is view-only. Duplicate it to make changes independently.</p>':'')+(profile().modCount?`<label class="search-wrap">${icon('search')}<input id="installed-search" type="search" aria-label="Search installed mods" value="${esc(installedQuery)}" placeholder="Find an installed mod"></label>`:'')+`<div id="installed-rows">${installedRows(managed)}</div>`+(B.inventory.unmanaged.length?`<details class="unmanaged-list"><summary>${B.inventory.unmanaged.length} unmanaged entries · preserved</summary>${B.inventory.unmanaged.map(m=>`<div class="dependency"><strong>${esc(m.name)}</strong><span>${esc(m.path)}</span></div>`).join('')}<p class="info-note">These files are outside CKAN management. The manager preserves them.</p></details>`:'');
 restoreInlineDetail();positionSelections();
}
function modsPicker(){return `<div class="mods-picker selection-track" data-motion-key="mods-view"><div class="selection-highlight" aria-hidden="true" hidden></div><nav aria-label="Mod views">${[['installed','Installed'],['discover','Browse']].map(([id,label])=>`<button class="mods-view ${page===id?'active':''}" data-page="${id}" aria-pressed="${page===id}">${label}</button>`).join('')}</nav></div>`;}
function modEntry(m,row,panelId='mod-detail-'+m.id){
 return `<div class="mod-entry" data-mod-id="${esc(m.id)}" data-mod-version="${esc(m.version)}">${row}<div class="mod-action-slot" data-mod-action-slot="${esc(m.id)}">${modActionMarkup(m.id)}</div><div class="mod-expansion" id="${esc(panelId)}" aria-hidden="true" inert></div></div>`;
}
function detailAttributes(id,panelId='mod-detail-'+id){return `data-detail="${esc(id)}" data-detail-panel="${esc(panelId)}" aria-expanded="false" aria-controls="${esc(panelId)}"`;}
function detailChevron(){return icon('chevronDown').replace('<svg','<svg class="mod-chevron" aria-hidden="true"');}
function installedRows(items){return items.length?`<div class="data-list">${items.map(m=>modEntry(m,`<div class="data-row"><button class="row-name" ${detailAttributes(m.id)}><span class="row-icon">${icon('box')}</span><span><strong>${esc(m.name)}</strong><small>${esc(m.author)}</small></span>${detailChevron()}</button><span class="row-version">${esc(displayVersion(m.installedVersion||m.version))}</span><button class="icon-button" data-remove="${esc(m.id)}" aria-label="Remove ${esc(m.name)}" ${!profile().managed||busy?'disabled':''}>${icon('trash')}</button></div>`)).join('')}</div>`:`<div class="setup-empty"><p>${installedQuery?'No matching installed mods.':'No CKAN-managed mods installed yet.'}</p><button class="button button-outline" data-page="discover">Browse mods</button></div>`;}
function modInitials(m){
 const id=String(m.id||'');if(/^[A-Z0-9]{2,5}$/.test(id))return id;
 return (String(m.name||id).match(/[\p{L}\p{N}]+/gu)||[]).slice(0,2).map(word=>Array.from(word)[0]).join('').toUpperCase()||'?';
}
function catalogCard(m,scope=''){
 const panelId=scope?'chat-mod-detail-'+encodeURIComponent(scope)+'-'+encodeURIComponent(m.id):'mod-detail-'+m.id;
 const installed=B.inventory.managed.some(x=>x.id===m.id),action=latestManualAction(m.id),queued=action&&[...ACTION_ACTIVE,'awaiting_approval'].includes(action.status);
 const art=[m.media?.mainImage,...(m.media?.images||[])].find(image=>image&&typeof image.path==='string'&&/^\.\/api\/media\/[a-f0-9]{64}$/.test(image.path));
 const artwork=`<span class="catalog-card-art"><span class="catalog-art-fallback"><span class="mod-initials ${modInitials(m).length>3?'is-word':''}" aria-hidden="true" title="${esc(m.name)} · Publisher image unavailable">${esc(modInitials(m))}</span><small>No preview available</small></span>${art?`<img src="${esc(art.path)}" alt="${esc(art.alt||m.name)}" loading="lazy" decoding="async">`:''}</span>`;
 const credit=art&&typeof art.source==='string'&&art.source.startsWith('https://')?`<a class="catalog-image-credit" href="${esc(art.source)}" target="_blank" rel="noopener noreferrer" title="${esc(art.credit||'Publisher image')}">${art.source.startsWith('https://www.curseforge.com/')?'CurseForge':'Image source'} ${icon('arrowUpRight')}</a>`:'';
 return modEntry(m,`<article class="mod-card catalog-card"><button class="catalog-card-open" ${detailAttributes(m.id,panelId)} aria-label="View ${esc(m.name)}">${artwork}<span class="catalog-card-copy"><strong>${esc(m.name)}</strong><small>${esc(m.description)}</small></span></button><div class="catalog-card-footer"><span class="catalog-card-meta">${credit}</span><button class="button button-outline" data-install="${esc(m.id)}" data-release="${esc(m.version)}" data-incompatible="${m.compatible===false}" ${installed||queued||busy||(!profile()?.draft&&profile()?.managed&&m.compatible===false)?'disabled':''} title="${m.compatible===false?'Not compatible with this profile':'Install with required dependencies'}">${installed?'Installed':queued?(action.status==='awaiting_approval'?'Waiting':'Installing…'):'Install'}</button></div></article>`,panelId);
}
function browseFilterCount(){return selectedCategories.length+(onlyCompatible&&!profile()?.draft?1:0)+(collection==='popular'?1:0);}
function browseFilters(){
 const p=profile(),count=browseFilterCount();
 return `<aside class="browse-filters" aria-label="Mod filters"><button class="browse-filter-toggle button button-outline" data-action="toggle-filters" aria-expanded="false" aria-controls="browse-filter-body">${icon('filter')}Filters <span data-filter-count>${count||''}</span>${icon('chevronDown')}</button><div class="browse-filter-body" id="browse-filter-body"><div class="browse-filter-heading"><h2>Filters <span data-filter-count>${count||''}</span></h2><button class="filter-clear" data-action="clear-filters">Clear all</button></div><div class="browse-kind">Mods</div><details class="filter-section" open><summary>Categories ${icon('chevronDown')}</summary><div class="category-options">${(filterOptions?.categories||[]).map((c,i)=>`<label class="filter-check" ${i>=5?`data-extra-category ${selectedCategories.includes(c)?'':'hidden'}`:''}><input type="checkbox" data-filter-category="${esc(c)}" ${selectedCategories.includes(c)?'checked':''}><span>${esc(c)}</span></label>`).join('')}</div><button class="filter-more" data-action="more-categories" aria-expanded="false">Show all</button><p class="filter-note">Matched from CKAN tags and descriptions.</p></details><div class="catalog-options"><label class="compatibility-toggle"><span>Compatible only<small>${p.draft?'Choose a game version':'KSP '+esc(p.version)}</small></span><input id="compatible-only" type="checkbox" role="switch" aria-label="${p.draft?'Choose a game version for compatibility':'Compatible with KSP '+esc(p.version)}" ${onlyCompatible&&!p.draft?'checked':''} ${p.draft?'disabled':''}></label><label class="filter-field"><span>Collection</span><select id="catalog-collection" aria-label="Catalog collection"><option value="popular" ${collection==='popular'?'selected':''}>Popular 100</option><option value="all" ${collection==='all'?'selected':''}>All mods</option></select></label></div></div></aside>`;
}
function syncBrowseFilters(){
 const count=browseFilterCount();document.querySelectorAll('[data-filter-count]').forEach(el=>el.textContent=count||'');
 document.querySelectorAll('[data-filter-category]').forEach(el=>el.checked=selectedCategories.includes(el.dataset.filterCategory));
 const compatible=$('#compatible-only');if(compatible)compatible.checked=onlyCompatible&&!profile()?.draft;

}
async function renderDiscover(){
 const p=profile(),owner=state.active;
 if(!filterOptions){try{filterOptions=await api('catalog-filters?'+new URLSearchParams({profile:owner}));}catch(error){if(owner===state.active)handleError(error);}}
 if(owner!==state.active||page!=='discover')return;
 $('#page-content').innerHTML=heading('Mods',p.draft?'Choose a game version to check compatibility.':'',modsPicker())+`<section class="browse-workspace">${browseFilters()}<div class="browse-results"><div class="browse-search-sticky"><label class="search-wrap">${icon('search')}<input id="mod-search" type="search" value="${esc(query)}" placeholder="Search mods, authors, or descriptions" aria-label="Search mods"></label></div><div id="catalog"><p class="info-note">Reading catalog…</p></div></div></section>`;
 syncBrowseFilters();positionSelections();await loadCatalog();
}
async function loadCatalog(){
 collapseDetail();
 const seq=++searchSequence,id=state.active;
 try{
  const data=await api('catalog?'+new URLSearchParams({profile:id,q:query,category,categories:selectedCategories.join('|'),collection,compatible:onlyCompatible?'1':'0',offset:String(offset),limit:'36'}));
  if(seq!==searchSequence||page!=='discover'||state.active!==id)return;catalog=data;renderCatalog();
 }catch(error){if(seq===searchSequence&&$('#catalog'))$('#catalog').innerHTML=`<div class="empty-state"><p>${esc(error.message)}</p><button class="button button-outline" data-action="reload-catalog">Retry</button></div>`;}
}
function renderCatalog(){
 if(!$('#catalog')||!catalog)return;
 $('#main').scrollTop=0;
 $('#catalog').innerHTML=`<div class="section-header"><h2>${category==='All mods'?'Explore the catalog':esc(category)}</h2><span>${catalog.total.toLocaleString()} mods</span></div><div class="catalog-grid">${catalog.items.map(m=>catalogCard(m)).join('')}</div>`+(!catalog.items.length?'<p class="info-note">No matching mods. Try another search or switch to All mods.</p>':'')+`<div class="pagination"><button class="button button-outline" data-action="previous" ${offset===0?'disabled':''}>Previous</button><span>${catalog.total?offset+1:0}–${Math.min(offset+catalog.limit,catalog.total)} of ${catalog.total}</span><button class="button button-outline" data-action="next" ${offset+catalog.limit>=catalog.total?'disabled':''}>Next</button></div>`;
 restoreInlineDetail();
}
function renderConfiguration(){
 const p=profile();
 $('#page-content').innerHTML=heading('Configuration','Manage this setup.')+`<section class="configuration-row"><div><h2>Game version</h2><p>${p.draft?'Choose a version. Vector finds or downloads the game for you.':`KSP ${esc(p.version)} · ${p.managed?'Independent profile':'View-only installation'}`}</p>${p.path?`<p class="break-path">${esc(p.path)}</p>`:''}</div><button class="button button-outline" data-action="configure" ${busy?'disabled':''}>${p.draft?'Choose version':'Try another version'}</button></section>${!p.draft?`<section class="configuration-row"><div><h2>Diagnostics</h2><p>Inspect files, dependencies, and startup evidence.</p></div><button class="button button-outline" data-action="scan" ${!p.available?'disabled':''}>Run diagnostics</button></section><section class="configuration-row"><div><h2>Recovery points</h2><p>Restore mods and configuration. Saves stay in place.</p></div><button class="button button-outline" data-action="history" ${!p.available||!p.managed?'disabled':''}>View recovery points</button></section><section class="configuration-row"><div><h2>Catalog</h2><p>${B.catalog.available?`${B.catalog.total.toLocaleString()} cached packages`:'No cached catalog'}${!p.managed?' · Requires a managed profile to refresh':''}</p></div><button class="button button-outline" data-action="refresh" ${busy||!p.available||!p.managed?'disabled':''}>Refresh catalog</button></section>`:''}${recentOperations().length?`<section class="configuration-row"><div><h2>Recent operations</h2><p>Review completed, failed, or interrupted work.</p></div><button class="button button-outline" data-action="activity">View results</button></section>`:''}${p.needsRecovery?'<p class="info-note">This profile needs recovery before further changes or Play. Close its game and restore a recovery point.</p>':''}`;
}
function openDialog(title,subtitle,body,footer='',kind='generic'){
 if($('#overlay').hidden)focusReturn=document.activeElement;modalKind=kind;
 $('#overlay').innerHTML=`<section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><header class="dialog-header"><div><h2 id="dialog-title">${esc(title)}</h2>${subtitle?`<p>${esc(subtitle)}</p>`:''}</div><button class="icon-button" data-action="close" aria-label="Close dialog">${icon('close')}</button></header><div class="dialog-body">${body}</div>${footer?`<footer class="dialog-footer">${footer}</footer>`:''}</section>`;
 $('#overlay').hidden=false;$('#overlay [data-action="close"]').focus({preventScroll:true});
}
function closeDialog(){modalKind='';$('#overlay').hidden=true;$('#overlay').innerHTML='';if(focusReturn?.isConnected)focusReturn.focus({preventScroll:true});}
async function showDetail(id,version){
 const owner=state.active,seq=++detailSequence;
 const m=await api('mods/'+encodeURIComponent(id)+'?'+new URLSearchParams({profile:owner,...(version?{version}:{})}));
 if(owner!==state.active||seq!==detailSequence)return;selected=m;renderDetail();
}
function renderDetail(animate=true){
 const m=selected,p=profile(),panel=detailPanel(m?.id);if(!m||!p||!panel||expandedMod!==m.id)return;
 const installed=B.inventory.managed.find(x=>x.id===m.id),action=latestManualAction(m.id),queued=action&&[...ACTION_ACTIVE,'awaiting_approval'].includes(action.status);
 let body='';
 if(detailTab==='Overview'){
  const art=m.media?.images?.[0];
  body=(art?`<button class="publisher-cover" data-gallery-index="0" aria-label="Open publisher gallery"><img src="${esc(art.path)}" alt="${esc(art.alt||m.name)}"></button><p class="image-credit"><a href="${esc(art.source)}" target="_blank" rel="noopener noreferrer">${esc(art.credit)} ${icon('arrowUpRight')}</a></p>`:'')+`<p class="detail-description">${esc(m.detail)}</p><dl class="detail-meta"><div><dt>COMPATIBILITY</dt><dd>${p.draft?'Choose a game version':m.compatible?'Declared compatible with KSP '+esc(p.version):'Not declared compatible with KSP '+esc(p.version)}</dd></div><div><dt>DOWNLOAD</dt><dd>${bytes(m.size)}</dd></div><div><dt>LICENSE</dt><dd>${esc(Array.isArray(m.license)?m.license.join(', '):m.license)}</dd></div></dl><div class="detail-links">${['homepage','repository','manual','bugtracker'].filter(k=>m.resources[k]).map(k=>`<a href="${esc(m.resources[k])}" target="_blank" rel="noopener noreferrer">${({homepage:'Homepage',repository:'Source',manual:'Documentation',bugtracker:'Issues'})[k]} ${icon('arrowUpRight')}</a>`).join('')}</div>`;
 }
 if(detailTab==='Dependencies')body=m.depends.length?m.depends.map(d=>`<div class="dependency"><strong>${esc(d.name||(d.any_of||[]).map(x=>x.name).join(' or '))}</strong><span>Resolved by CKAN before Apply</span></div>`).join(''):'<p class="info-note">No required dependencies declared for this release.</p>';
 if(detailTab==='Versions')body=`<label class="field">Release<select id="release-select" aria-label="Mod version">${m.versions.map(v=>`<option value="${esc(v.version)}" ${v.version===m.version?'selected':''}>${esc(displayVersion(v.version))}${p.draft?'':v.compatible?' · compatible':' · different KSP version'}</option>`).join('')}</select></label><p class="info-note">Compatibility comes from publisher metadata. CKAN checks dependencies and conflicts when resolving your plan.</p>`;
 const tabs=`<div class="detail-track selection-track"><div class="selection-highlight" aria-hidden="true" hidden></div><div class="detail-tabs">${['Overview','Dependencies','Versions'].map(t=>`<button class="${detailTab===t?'active':''}" data-detail-tab="${t}" aria-pressed="${detailTab===t}">${t}</button>`).join('')}</div></div>`;
 const footer=`<span>${installed?'Installed '+esc(installed.installedVersion||installed.version):bytes(m.size)}</span><button class="button button-primary" data-${installed?'remove':'install'}="${esc(m.id)}" ${busy||queued||(!p.draft&&p.managed&&!m.compatible&&!installed)?'disabled':''}>${installed?'Remove':queued?'Waiting':'Install'}</button>`;
 const releaseFocused=document.activeElement?.id==='release-select';
 const existing=panel.querySelector('.inline-mod-detail');
 const update=()=>{
  if(existing){
   panel.querySelectorAll('[data-detail-tab]').forEach(button=>{button.classList.toggle('active',button.dataset.detailTab===detailTab);button.setAttribute('aria-pressed',String(button.dataset.detailTab===detailTab));});
   panel.querySelector('.inline-detail-body').innerHTML=body;panel.querySelector('.inline-detail-footer').innerHTML=footer;
   panel.querySelector('.inline-detail-author').textContent=`by ${m.author||'Unknown author'} · ${displayVersion(m.version)}`;
  }else panel.innerHTML=`<section class="inline-mod-detail" aria-label="${esc(m.name)} details"><p class="inline-detail-author">by ${esc(m.author||'Unknown author')} · ${esc(displayVersion(m.version))}</p>${tabs}<div class="inline-detail-body">${body}</div><footer class="inline-detail-footer">${footer}</footer></section>`;
 };
 resizeDetail(panel,true,update,animate);positionSelectionHighlight(panel.querySelector('.detail-track'),!!existing);
 if(releaseFocused)$('#release-select')?.focus({preventScroll:true});
}
function detailPanel(id){return id?document.getElementById(expandedMod===id&&expandedPanelId?expandedPanelId:'mod-detail-'+id):null;}
function resizeDetail(panel,open,update,animate=true){
 if(!panel)return;
 const before=panel.getBoundingClientRect().height;panel._detailAnimation?.cancel();panel.style.height=before+'px';
 update?.();panel.inert=!open;panel.setAttribute('aria-hidden',String(!open));
 const entry=panel.closest('.mod-entry');entry.classList.toggle('is-expanded',open);entry.querySelector('[data-detail]').setAttribute('aria-expanded',String(open));
 const content=panel.firstElementChild,style=content?getComputedStyle(content):null;
 const after=open&&content?content.getBoundingClientRect().height+parseFloat(style.marginTop)+parseFloat(style.marginBottom):0;
 panel.style.height=after+'px';
 if(animate&&Math.abs(before-after)>.5&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
  const motion=panel.animate([{height:before+'px'},{height:after+'px'}],{duration:280,easing:'cubic-bezier(.2,.8,.2,1)'});panel._detailAnimation=motion;
  motion.finished.then(()=>{if(panel._detailAnimation===motion){panel.style.height=open?'auto':'0px';panel._detailAnimation=null;}}).catch(()=>{});
 }else panel.style.height=open?'auto':'0px';
}

function collapseDetail(focus=false){
 if(!expandedMod)return;
 const panel=detailPanel(expandedMod);if(focus)panel?.closest('.mod-entry').querySelector('[data-detail]').focus({preventScroll:true});
 expandedMod=null;expandedPanelId=null;selected=null;++detailSequence;resizeDetail(panel,false);
}
async function toggleDetail(id,panelId){if(expandedMod===id&&(!panelId||expandedPanelId===panelId)){collapseDetail();return;}await revealDetail(id,panelId);}
async function revealDetail(id,panelId){
 const owner=state.active,generation=profileGeneration;
 if(!(panelId?document.getElementById(panelId):detailPanel(id))){
  query=id;category='All mods';selectedCategories=[];collection='all';onlyCompatible=false;offset=0;await go('discover');
  if(owner!==state.active||generation!==profileGeneration)return;
 }
 const panel=panelId?document.getElementById(panelId):detailPanel(id);if(!panel)return;
 collapseDetail();expandedMod=id;expandedPanelId=panel.id;selected=null;detailTab='Overview';
 resizeDetail(panel,true,()=>{panel.innerHTML='<div class="inline-detail-loading" role="status">Reading mod details…</div>';});
 const seq=detailSequence+1;
 try{await showDetail(id,panel.closest('.mod-entry')?.dataset.modVersion||undefined);}catch(error){
  if(owner===state.active&&expandedMod===id&&detailSequence===seq)resizeDetail(panel,true,()=>{panel.innerHTML=`<div class="inline-detail-loading"><p>${esc(error.message)}</p><button class="button button-outline" data-detail-retry="${esc(id)}">Retry</button></div>`;});
 }
}
function restoreInlineDetail(){if(expandedMod&&!detailPanel(expandedMod)){expandedMod=null;expandedPanelId=null;selected=null;++detailSequence;}else if(expandedMod&&selected?.id===expandedMod)renderDetail(false);}

function openGallery(index=0){
 const images=selected?.media?.images||[];if(!images.length)return;
 index=(index+images.length)%images.length;const art=images[index];
 openDialog(selected.name,`Publisher artwork · ${index+1} of ${images.length}`,`<figure class="gallery-view"><img src="${esc(art.path)}" alt="${esc(art.alt||selected.name)}"><figcaption>${esc(art.credit)} · Not release-specific <a href="${esc(art.source)}" target="_blank" rel="noopener noreferrer">View source</a></figcaption></figure>`,`<button class="button button-outline" data-action="back-detail">Back to mod</button><div class="gallery-arrows"><button class="button button-outline" data-gallery-index="${index-1}">Previous</button><button class="button button-outline" data-gallery-index="${index+1}">Next</button></div>`,'gallery');
}
async function addInstall(id,version){return submitModAction(id,'install',version||(selected?.id===id?selected.version:null));}
async function addRemoval(id){return submitModAction(id,'remove');}
function changeCard(title,subtitle,body,footer){
 return `<section class="change-card" aria-labelledby="change-card-title"><header class="change-card-header"><div><h3 id="change-card-title" tabindex="-1">${esc(title)}</h3><p>${esc(subtitle)}</p></div><button class="icon-button" data-action="hide-changes" aria-label="Hide change review">${icon('close')}</button></header><div class="change-card-body">${body}</div><footer class="change-card-footer">${footer}</footer></section>`;
}
function openChangeCard(card,owner=state.active){
 changeCards[owner]=card;if(owner!==state.active)return;
 closeDialog();page='chat';selected=null;expandedMod=null;++detailSequence;closeSidebar();renderChrome();chatModes[owner]='expanded';if(chatSizes[owner]!==undefined)chatSizes[owner]=Math.max(320,chatSizes[owner]);
 renderChat();document.getElementById('change-card-title')?.focus({preventScroll:true});
}
function showQueue(){
 if(busy||lastJob&&['failed','cancelled','interrupted'].includes(lastJob.status)){showJob(lastJob||B.recentJobs.find(j=>j.id===B.activeJob));return;}
 openChangeCard({kind:'queue'});
}
function showPlan(plan){if(state.profiles.some(p=>p.id===plan.profile))openChangeCard({kind:'plan',plan},plan.profile);}
function changeCardMarkup(){
 const card=changeCards[state.active];
 if(card?.kind==='queue')return queueCard();
 if(card?.kind==='plan')return planCard(card.plan)||'';
 if(card?.kind==='job')return changeJobCard(card.job);
 return '';
}
function queueCard(){
 const q=queue();return changeCard('Review changes',`${profile()?.name||'No profile'}${profile()?.version?' · KSP '+profile().version:''}`,q.length?`<p class="info-note">These are your requests. Resolve the plan to see required dependencies and cascading removals. No downloads are approved yet.</p>${q.map((m,j)=>`<div class="queue-row"><div><span class="row-icon">${icon(m.type==='install'?'plus':'trash')}</span><div><strong>${esc(m.name||m.id)}</strong><small>${m.type==='install'?'Install':'Remove'}${m.version?' · '+esc(displayVersion(m.version)):''}</small></div></div><button class="icon-button" data-unqueue="${j}" aria-label="Remove ${esc(m.name||m.id)} from queue">${icon('close')}</button></div>`).join('')}`:'<p class="info-note">No pending changes.</p>',`<span>${q.length} request${q.length===1?'':'s'}</span><button class="button ${q.length?'button-primary':'button-outline'}" data-action="${q.length?'resolve':'hide-changes'}">${q.length?'Resolve plan':'Close'}</button>`);
}
function planCard(plan){
 const p=state.profiles.find(x=>x.id===plan.profile);if(!p)return;
 const requested=new Set(plan.requests.map(q=>q.id));
 return changeCard('Review resolved plan',`${p.name} · KSP ${p.version}`,`${plan.used?'<p class="info-note">This plan has already been applied.</p>':plan.expired?'<p class="info-note">This plan is over 30 minutes old. Resolve a fresh plan before applying.</p>':''}<p class="info-note">Apply changes modifies this profile’s files. A recovery point is created first. Saves stay in place.</p>${plan.changes.map(m=>`<div class="queue-row"><div><span class="row-icon">${icon(m.type==='install'?'plus':'trash')}</span><div><strong>${esc(m.name)}</strong><small>${m.type==='install'?'Install':'Remove'} · ${esc(displayVersion(m.version))} · ${requested.has(m.id)?'Requested':m.type==='install'?'Required dependency':'Dependent removal'}</small></div></div><span class="mono muted">${m.type==='install'?bytes(m.size):''}</span></div>`).join('')}<div class="queue-summary"><span>Download ${bytes(plan.downloadBytes)}</span><span>${bytes(B.freeBytes)} free</span></div><details class="resolver-evidence"><summary>CKAN resolver output</summary><pre>${esc(plan.output)}</pre></details>`,`<button class="button button-outline" data-action="revise">Revise requests</button><button class="button button-primary" data-apply="${esc(plan.id)}" ${busy||plan.profile!==state.active||!p.available||!p.managed||plan.used||plan.expired?'disabled':''}>Apply changes</button>`);
}
function steamAuthMarkup(job){
 const auth=job.steamAuth;if(!auth)return '';
 if(auth.phase==='steam-client')return `<section class="steam-connect"><p class="info-note">Use Steam’s own sign-in and install controls. ${auth.version==='1.12.5'?'Install the game in Steam.':`Select KSP ${esc(auth.version)} in Steam’s Game Versions &amp; Betas, then let Steam finish installing.`} Vector detects the finished game and continues automatically.</p>${auth.version!=='1.12.5'?'<a class="button button-outline steam-client-link" href="steam://gameproperties/220200/betas">Choose version in Steam</a>':''}<a class="button button-primary steam-client-link" href="steam://install/220200">Install in Steam</a></section>`;
 if(auth.phase!=='method')return `<p class="info-note">${esc(auth.message||'Waiting for Steam…')}</p>`;
 return `<section class="steam-connect"><p class="info-note">Steam handles account verification and downloads. Vector never asks for your Steam password.</p><button class="button button-primary" data-steam-client="${esc(job.id)}" data-steam-input="${esc(auth.inputId)}">Continue in Steam</button></section>`;
}
function updateJobDetail(job){
 const detail=$('#job-detail');if(!detail)return;
 const signature=JSON.stringify([job.status,job.message,job.progress||null,job.steamAuth||null,job.log||'',job.snapshot||'']);
 if(detail.dataset.renderKey===signature)return;
 detail.dataset.renderKey=signature;detail.innerHTML=jobBody(job);
}
function jobBody(job){
 return `<div class="queue-notice">${icon(['failed','interrupted'].includes(job.status)?'alert':'pulse')}<span>${esc(job.message)}</span></div>${job.steamAuth?steamAuthMarkup(job):['queued','running'].includes(job.status)?installProgress(job.progress,job.status,job.created):''}${job.snapshot?'<p class="info-note">Recovery point saved before file changes. Saves are preserved.</p>':''}${job.log?`<details class="resolver-evidence"><summary>Operation output</summary><pre>${esc(job.log)}</pre></details>`:''}`;
}
function changeJobCard(job){
 const owner=state.profiles.find(p=>p.id===job.profile);
 return changeCard(job.label,`${job.targetName||owner?.name||'Profile operation'} · ${job.status}`,jobBody(job),`<span>${esc(job.status)}</span>${['queued','running'].includes(job.status)?`<button class="button button-outline" data-cancel="${esc(job.id)}">Cancel safely</button>`:`<button class="button button-outline" data-action="dismiss-job">Close</button>`}${job.gameVersion&&['failed','cancelled','interrupted'].includes(job.status)?`<button class="button button-primary" data-retry-game="${esc(job.id)}">Retry setup</button>`:''}${job.status==='succeeded'&&job.label==='Resolve change plan'&&job.result?.id?`<button class="button button-primary" data-review-plan="${esc(job.result.id)}">Review plan</button>`:''}`);
}
function updateChangeJob(job){
 const card=changeCards[job.profile];if(card?.kind!=='job'||card.job.id!==job.id)return;
 card.job=job;if(job.profile===state.active)renderChat();
}
function showJob(job){
 if(job?.chatAction){openDialog('Operation details',state.profiles.find(p=>p.id===job.profile)?.name||'Profile',jobBody(job),'<button class="button button-outline" data-action="close">Close</button>');return;}
 if(!job)return;lastJob=job;const owner=state.profiles.find(p=>p.id===job.profile);
 if(['Resolve change plan','Apply reviewed changes'].includes(job.label)&&job.profile===state.active){openChangeCard({kind:'job',job});return;}
 openDialog(job.label,`${job.targetName||owner?.name||'Profile operation'} · ${job.status}`,`<div id="job-detail">${jobBody(job)}</div>`,`<span id="job-state">${esc(job.status)}</span>${['queued','running'].includes(job.status)?`<button class="button button-outline" data-cancel="${esc(job.id)}">Cancel safely</button>`:`<button class="button button-outline" data-action="dismiss-job">Close</button>`}${job.gameVersion&&['failed','cancelled','interrupted'].includes(job.status)?`<button class="button button-primary" data-retry-game="${esc(job.id)}">Retry setup</button>`:''}${job.status==='succeeded'&&job.label==='Resolve change plan'&&job.result?.id?`<button class="button button-primary" data-review-plan="${esc(job.result.id)}">Review plan</button>`:''}`,'job');
}
function watch(job,open=true){
 if(!job)return;
 if(job.chatAction){scheduleActionPoll(job.profile,100);return;}lastJob=job;B.activeJob=job.id;busy=true;renderChrome();if(open)showJob(job);clearTimeout(pollTimer);
 let failures=0;
 async function poll(){
  try{
   const current=await api('jobs/'+job.id);failures=0;lastJob=current;updateChangeJob(current);
   if(modalKind==='job'){updateJobDetail(current);$('#job-state').textContent=current.status;}
   if(modalKind==='job'){const subtitle=$('#overlay .dialog-header p');if(subtitle)subtitle.textContent=`${current.targetName||state.profiles.find(p=>p.id===current.profile)?.name||'Profile operation'} · ${current.status}`;}
   if(['queued','running'].includes(current.status)){pollTimer=setTimeout(poll,700);return;}
   // Keep the timer sentinel set while bootstrap runs, so it cannot start another watcher.
   const owner=state.active,generation=profileGeneration;
   const selectCreated=current.status==='succeeded'&&current.label==='Create profile'&&current.result?.id&&current.profile===owner;
   const data=await api(selectCreated?'active':bootstrapPath(owner),selectCreated?{profile:current.result.id}:undefined);
   if(generation===profileGeneration)syncState(data);
   busy=false;lastDiagnosis=null;renderChrome();await renderPage();pollTimer=null;scheduleStatusRefresh();
   if(current.status==='succeeded'){
    if(modalKind==='job')closeDialog();
    if(current.result?.changes&&current.label==='Resolve change plan'&&current.result.profile===state.active)showPlan(current.result);
    else{lastJob=null;renderChrome();toast(current.label+' completed.');}
   }else showJob(current);
  }catch(error){
   failures++;updateChangeJob({...lastJob,message:'Connection interrupted. Reconnecting to this operation; it has not been restarted.'});if(modalKind==='job'&&$('#job-detail')){delete $('#job-detail').dataset.renderKey;$('#job-detail').innerHTML=`<p class="info-note">Connection interrupted. Reconnecting to this operation; it has not been restarted.</p>`;}
   pollTimer=setTimeout(poll,Math.min(5000,700*failures));
  }
 }
 pollTimer=setTimeout(poll,500);
}
function showNewProfile(){
 openDialog('New profile','Choose a game version whenever you’re ready.',`<form id="draft-form"><label class="field">Profile name<input id="new-profile-name" name="name" required maxlength="60" autocomplete="off" placeholder="e.g. Exploration"></label></form>`,`<button class="button button-primary" type="submit" form="draft-form">Create profile</button>`);$('#new-profile-name').focus();
}
async function configureProfile(){
 const p=profile(),owner=state.active,generation=profileGeneration;
 openDialog(p.draft?'Game version':'Try another game version',p.name,'<p class="info-note">Finding available game versions…</p>','','configure');
 const library=await api('game-versions');
 if(owner!==state.active||generation!==profileGeneration||modalKind!=='configure')return;
 const preferred=library.versions.find(v=>v.ready)||library.versions.find(v=>v.detected)||library.versions[0];
 openDialog(p.draft?'Game version':'Try another game version',p.name,`<form id="configure-form">${!p.draft?`<label class="field">New profile name<input name="name" required maxlength="60" value="${esc((p.name+' alternate').slice(0,60))}"></label>`:''}<label class="field">KSP version<select name="version" required aria-label="KSP version">${library.versions.map(v=>`<option value="${esc(v.version)}" ${v===preferred?'selected':''} ${!v.ready&&!v.detected&&!v.downloadable?'disabled':''}>${esc(v.version)} · ${v.ready?'Ready':v.detected?'Found on this Mac':v.downloadable?'Available from Steam':'Unavailable'}</option>`).join('')}</select></label><p class="info-note">Vector reuses game files already on this Mac. For a missing version, Steam handles sign-in and installation; Vector imports it automatically when ready. Each prepared version is reused by your profiles.</p>${!p.draft?'<p class="info-note">Creates a separate clean profile. Your current mods and saves stay in this profile.</p>':''}</form>`,`<button class="button button-outline" data-action="close">Cancel</button><button class="button button-primary" type="submit" form="configure-form" ${!library.versions.length?'disabled':''}>Use this version</button>`,'configure');
}
async function gameSettings(){
 openSettingsContent('Installed game versions','','<p class="info-note">Finding game files…</p>','','game-settings');
 const sequence=settingsSequence,library=await api('game-versions');if(modalKind!=='game-settings'||sequence!==settingsSequence)return;
 const cached=library.versions.filter(v=>v.cached||v.ready),sources=library.versions.filter(v=>v.detected);
 openSettingsContent('Installed game versions','',`<p class="info-note">Vector keeps one reusable game copy per version. Profiles have independent files and saves.</p>${cached.length?cached.map(v=>`<div class="setting-row"><div>KSP ${esc(v.version)}<p>${v.incomplete?'Incomplete cached copy · ':''}${bytes(v.logicalBytes)} of game files${v.dlc?' · Includes DLC':''}</p><p>${v.profiles?.length?'Profiles: '+v.profiles.map(p=>esc(p.name)+(p.archived?' (archived)':'')).join(', '):'No profiles use this version'}</p></div><button class="button button-outline" data-delete-version="${esc(v.version)}" ${busy?'disabled':''}>Delete</button></div>`).join(''):'<p class="empty-note">No game versions cached in Vector.</p>'}<p class="info-note">Files may share storage with profiles and recovery points, so deleting a cached copy can free less than its listed size. Existing profiles are kept. Choosing that version again prepares a new copy.</p>${sources.length?`<details class="game-advanced"><summary>Detected installations · ${sources.length}</summary>${sources.map(v=>`<div class="setting-row"><div>KSP ${esc(v.version)}<p>${esc(v.source||'Local game')} · Available locally</p></div></div>`).join('')}<p class="info-note">These sources are listed for detection only. Cached-copy deletion does not remove them.</p></details>`:''}<details class="game-advanced"><summary>Locate a game</summary><p class="info-note">Locate an existing game folder if Vector cannot find it automatically.</p><button class="button button-outline" data-action="add-installation">Locate game folder</button></details>`,`<button class="button button-outline" data-action="settings">Back</button>`,'game-settings');
}
function confirmDeleteVersion(version){
 openSettingsContent('Delete KSP '+version+'?', '', '<p class="detail-description">This deletes Vector’s cached game copy. Your profiles, mods, saves, recovery points and Steam installation are kept. Shared files may remain on disk. Vector will prepare this version again if you select it later.</p>',`<button class="button button-outline" data-action="game-settings">Cancel</button><button class="button button-primary" data-confirm-delete-version="${esc(version)}">Delete cached version</button>`,'delete-version');
}
async function deleteGameVersion(version,button){
 button.disabled=true;button.textContent='Deleting…';
 try{await api('game-version-delete',{version,requestId:button.dataset.requestId||=(crypto.randomUUID())});if(modalKind==='delete-version')await gameSettings();toast('Cached KSP '+version+' deleted. Profiles kept.');}
 catch(error){button.disabled=false;button.textContent='Delete cached version';throw error;}
}
function addInstallation(){
 if(window.webkit?.messageHandlers?.kerbal){window.webkit.messageHandlers.kerbal.postMessage({command:'chooseInstallation'});return;}
 const show=settingsActive?openSettingsContent:openDialog;
 show('Locate a game','Use the path on the Mac running Vector.',`<form id="register-form"><label class="field">KSP folder<input name="path" required placeholder="Full path to the folder containing GameData"></label><p class="info-note">The existing installation remains view-only. Game version is detected from its files.</p></form>`,`<button class="button button-primary" type="submit" form="register-form">Add installation</button>`,'locate-game');
}
function editProfile(id,action){
 const p=state.profiles.find(q=>q.id===id);if(!p)return;closeProfileMenu(true);
 if(action==='delete'){
  openDialog('Archive '+p.name+'?','Files will be retained.',`<p class="detail-description">This profile is moved out of the sidebar. Its game files, saves, pending requests and recovery points stay on this Mac. Restore it from Settings.</p>`,`<button class="button button-outline" data-action="close">Cancel</button><button class="button profile-delete" data-archive="${esc(id)}">Archive profile</button>`);return;
 }
 openDialog(action==='rename'?'Rename profile':'Duplicate profile',p.name,`<form id="edit-profile-form" data-id="${esc(id)}" data-mode="${action}"><label class="field">Profile name<input id="edit-profile-name" name="name" maxlength="60" required value="${esc(action==='rename'?p.name:(p.name+' copy').slice(0,60))}"></label>${action==='duplicate'&&!p.draft?'<label class="checkbox-field"><input name="saves" type="checkbox">Copy saves</label><p class="info-note">Copies the game, mods and configuration independently. The source must be closed. Pending requests and recovery history start empty.</p>':''}</form>`,`<button class="button button-primary" type="submit" form="edit-profile-form">${action==='rename'?'Save name':'Duplicate profile'}</button>`);$('#edit-profile-name').focus();
}
async function scan(){const owner=state.active;await go('diagnose');$('#page-content').innerHTML=heading('Diagnostics','Reading this profile…')+'<div class="scan-progress"><span></span></div>';const result=await api('diagnose?profile='+owner);if(owner!==state.active)return;lastDiagnosis=result;renderDiagnose();}
function renderDiagnose(){
 const checks=lastDiagnosis?.checks||[];
 $('#page-content').innerHTML=heading('Diagnostics',profile()?.name||'Your profile',`<button class="button button-outline" data-action="scan">Run again</button>`)+(checks.length?checks.map(c=>`<section class="diagnostic-check"><div><strong>${esc(c.name)}</strong><p>${esc(c.description)}</p>${c.evidence?.length?`<details class="resolver-evidence"><summary>Evidence</summary><pre>${esc(c.evidence.join('\n'))}</pre></details>`:''}</div><span class="check-label">${esc(c.status)}</span></section>`).join(''):'<button class="button button-primary" data-action="scan">Run diagnostics</button>')+'<p class="info-note">Diagnostics reads files and startup evidence. Findings do not prove gameplay compatibility or a crash’s cause.</p>';
}
async function showHistory(){
 const owner=state.active,list=await api('snapshots?profile='+owner);if(owner!==state.active)return;
 openDialog('Recovery points',profile().name,list.length?list.map(s=>`<div class="history-item"><div><strong>${esc(s.reason)}</strong><small>${new Date(s.created).toLocaleString()} · ${s.mods} mods</small></div><button class="button button-outline" data-restore-review="${esc(s.id)}">Restore</button></div>`).join(''):'<p class="info-note">A recovery point is created before applied changes. None exist for this profile yet.</p>',`<span>Mods and configuration · saves preserved</span><button class="button button-outline" data-action="close">Close</button>`);
}
function recentOperations(){return (B?.recentJobs||[]).filter(job=>job.profile===state.active||job.result?.id===state.active);}
function showActivity(){
 const jobs=recentOperations();
 openDialog('Recent operations',profile()?.name||'Your workspace',jobs.length?jobs.map(job=>`<div class="history-item"><div><strong>${esc(job.label)}</strong><small>${esc(job.status)} · ${new Date(job.ended||job.created).toLocaleString()}</small></div><button class="button button-outline" data-job="${esc(job.id)}">View result</button></div>`).join(''):'<p class="info-note">No operations for this profile yet.</p>',`<button class="button button-outline" data-action="close">Close</button>`);
}
function settings(){
 openSettingsContent('Settings','',`<div class="setting-row"><div>Appearance<p>Light or dark mode</p></div><button class="button button-outline" data-action="theme">${state.theme==='dark'?'Switch to light':'Switch to dark'}</button></div><div class="setting-row"><div>AI connection<p>${B.assistant?.configured?esc(B.assistant.provider)+' · '+esc(B.assistant.model):'Choose an AI provider'}</p></div><button class="button button-outline" data-action="ai-connection">${B.assistant?.configured?'Manage':'Set up'}</button></div><div class="setting-row"><div>Installed game versions<p>Manage cached game copies and storage</p></div><button class="button button-outline" data-action="game-settings">Manage</button></div>${queue().length?`<div class="setting-row"><div>Previous pending requests<p>Retained from the earlier queue workflow.</p></div><button class="button button-outline" data-action="clear-legacy-queue">Clear requests</button></div>`:''}<div class="setting-row"><div>CKAN client<p>${B.ckan.available?'Available':'Not found'}</p></div><span>${bytes(B.freeBytes)} free</span></div>${B.archivedProfiles?.length?`<h3>Archived profiles</h3>${B.archivedProfiles.map(p=>`<div class="setting-row"><div>${esc(p.name)}<p>${p.draft?'Profile setup retained':p.managed?'Game files, mods and saves retained':'External installation left in place'}${p.version?' · KSP '+esc(p.version):''}</p></div><div class="archive-actions"><button class="button button-outline" data-profile-restore="${esc(p.id)}" ${busy?'disabled':''}>Restore</button><button class="button button-text" data-profile-purge="${esc(p.id)}" ${busy?'disabled':''}>${p.managed?'Delete permanently':'Forget'}</button></div></div>`).join('')}`:''}`,'','settings');
}
function confirmProfilePurge(identifier){
 const p=B.archivedProfiles?.find(p=>p.id===identifier);if(!p)return;
 const message=p.managed?'Permanently delete this profile’s game files, installed mods, saves, ships, chat history and recovery points? This cannot be undone. Shared game versions, downloaded mod archives and other profiles are kept.':'Forget this archived entry and its Vector history? The external game installation and its saves will stay on this computer.';
 openDialog(p.managed?'Delete profile permanently?':'Forget archived profile?',p.name,`<p class="info-note">${esc(message)}</p>`,`<button class="button button-outline" data-action="close">Cancel</button><button class="button button-primary" data-profile-purge-confirm="${esc(identifier)}" data-request-id="${crypto.randomUUID()}">${p.managed?'Delete permanently':'Forget profile'}</button>`);
}
function connectionSettings(saved=false){
 const a=B.assistant||{},provider=a.configured?(a.providerId||'openai'):'openrouter',model=a.configured?a.model:'openai/gpt-6-luna',providers=a.providers||[{id:'openrouter',name:'OpenRouter'},{id:'openai',name:'OpenAI'}];
 openSettingsContent('AI connection','Applies to all profiles',`<form id="connection-form" method="post" autocomplete="off"><label class="field">Provider<select name="provider" id="ai-provider" aria-label="Provider">${providers.map(p=>`<option value="${esc(p.id)}" ${provider===p.id?'selected':''}>${esc(p.name)}</option>`).join('')}</select></label><label class="field" id="ai-base-field" ${provider==='custom'?'':'hidden'}>API base URL<input name="baseUrl" id="ai-base-url" value="${esc(a.connections?.custom?.baseUrl||'')}" placeholder="https://your-provider.example/v1" spellcheck="false" autocomplete="off"><small>HTTPS for hosted providers; HTTP is allowed for localhost.</small></label><label class="field">Model<input name="model" id="ai-model" placeholder="Exact model ID from your provider" value="${esc(model)}" required maxlength="120" spellcheck="false" autocapitalize="none" autocomplete="off"></label><section id="grok-connection" hidden></section><label class="field" id="ai-key-field">API key<input type="password" name="key" id="ai-key" autocomplete="off" spellcheck="false" autocapitalize="none" maxlength="4096" aria-describedby="ai-key-note"></label><p id="ai-key-note" class="info-note">Keys are stored privately on the serving Mac, separately for each provider. Saved keys are never sent back to the browser.</p><p id="ai-save-status" class="connection-status" role="status">${saved?'Saved. Send a chat message to try the connection.':a.configured?(a.keySource==='environment'?'A key is available from the server environment.':'A key is saved. Leave the key field blank to keep it.')+' Saving does not test provider access. Choose a model that supports tool calling.':'Add your key and save to enable chat.'}</p><p class="info-note">Chat sends your messages, profile name, game version and mod summaries to the selected provider. Paths, saves and raw logs stay on this Mac. Chat changes follow the permission setting in the composer.</p></form>`,`${a.saved||a.keySource==='saved'?'<button class="button button-plain" data-action="remove-ai-key">Remove saved connections</button>':'<span></span>'}<div class="connection-actions"><button class="button button-outline" data-action="settings">Back</button><button class="button button-primary" type="submit" form="connection-form">Save connection</button></div>`,'ai-connection');
 updateConnectionProvider(false);
}
function updateConnectionProvider(resetModel=true){
 const provider=$('#ai-provider').value,a=B.assistant||{},saved=a.connections?.[provider]||(a.providerId===provider?a:{}),input=$('#ai-key'),base=$('#ai-base-url');
 if(resetModel){$('#ai-model').value=saved.model||a.providers?.find(p=>p.id===provider)?.defaultModel||'';input.value='';if(base)base.value=saved.baseUrl||'';$('#ai-save-status').textContent='Provider changed. Save to use these settings.';}
 $('#ai-base-field').hidden=provider!=='custom';
 const subscription=provider==='grok-subscription';
 if($('#ai-key-field'))$('#ai-key-field').hidden=subscription;
 if($('#ai-key-note'))$('#ai-key-note').hidden=subscription;
 input.disabled=subscription;
 const panel=$('#grok-connection');if(panel){panel.hidden=!subscription;if(subscription){paintGrokConnection(a.grok||{});pollGrokConnection();}}
 if(subscription){input.required=false;$('#ai-save-status').textContent=a.configured&&a.providerId===provider?'Grok is selected for chat.':a.grok?.status==='connected'?'Connected. Save to use Grok for chat.':'Sign in, then save to use Grok for chat.';return;}
 let local=false;try{const host=new URL(base?.value||'').hostname;local=host==='localhost'||host==='[::1]'||/^127\./.test(host);}catch{}
 const keep=saved.keySource&&saved.keySource!=='none'&&(provider!=='custom'||base?.value.replace(/\/$/,'')===saved.baseUrl);
 input.required=!keep&&!(provider==='custom'&&local);input.placeholder=keep?'Leave blank to keep this provider’s key':provider==='custom'&&local?'Optional for a local server':'Paste your API key';
}

let grokPollTimer=null,grokPollSequence=0,grokConnectRequest=null;
function paintGrokConnection(status){
 const panel=$('#grok-connection');if(!panel||$('#ai-provider')?.value!=='grok-subscription')return;
 const expired=status.status==='expired'||(['starting','waiting'].includes(status.status)&&Number.isFinite(status.expiresAt)&&Date.now()>=status.expiresAt*1000);
 const pending=!expired&&['starting','waiting'].includes(status.status),connected=status.status==='connected';
 const deadline=Number.isFinite(status.expiresAt)?new Date(status.expiresAt*1000).toLocaleTimeString([],{hour:'numeric',minute:'2-digit'}):'';
 const validUrl=(()=>{try{const u=new URL(status.authUrl);return u.protocol==='https:'&&['auth.x.ai','accounts.x.ai','grok.com'].includes(u.hostname)&&!u.username&&!u.password;}catch{return false;}})();
 panel.innerHTML=`<p class="connection-status" role="status">${connected?`Connected${status.email?' as '+esc(status.email):''}.`:expired?'This sign-in expired. Close the old browser page and connect again.':pending?'Waiting for Grok sign-in…':esc(status.message||'Connect using your Grok subscription.')}</p><p class="info-note">Sign in on xAI’s website in your browser. Vector uses the official Grok Build client and its account permissions. Your password is never entered in Vector. Sign-in must finish on this computer; subscription eligibility and limits are set by xAI.</p>${pending&&deadline?`<p class="info-note">Finish sign-in before ${esc(deadline)}. If it expires, start a new connection here.</p>`:''}<div class="connection-actions">${pending?`${validUrl?`<a class="button button-primary" href="${esc(status.authUrl)}" target="_blank" rel="noopener noreferrer">Open Grok sign-in</a>`:''}<button type="button" class="button button-outline" data-action="grok-cancel">Cancel</button>`:`<button type="button" class="button button-outline" data-action="grok-connect" ${status.available===false?'disabled':''}>${connected?'Reconnect':'Connect Grok'}</button>${connected?'<button type="button" class="button button-text" data-action="grok-disconnect">Disconnect</button>':''}`}</div>${status.available===false?'<p class="info-note">Grok Build is not installed on the serving computer. <a href="https://grok.com/build" target="_blank" rel="noopener noreferrer">Get Grok Build from xAI</a>. Vector does not install it automatically.</p>':''}${status.models?.length?`<p class="info-note">Available models: ${status.models.map(esc).join(', ')}</p>`:''}`;
}
async function pollGrokConnection(){
 clearTimeout(grokPollTimer);const sequence=++grokPollSequence;
 if(modalKind!=='ai-connection'||$('#ai-provider')?.value!=='grok-subscription')return;
 try{
  const status=await api('assistant/grok');
  if(sequence!==grokPollSequence||modalKind!=='ai-connection'||$('#ai-provider')?.value!=='grok-subscription')return;
  B.assistant.grok=status;paintGrokConnection(status);
  if(['starting','waiting'].includes(status.status))grokPollTimer=setTimeout(pollGrokConnection,1000);
  else {grokConnectRequest=null;B.assistant=await api('assistant/configuration');if(sequence===grokPollSequence)renderChat();}
 }catch(error){if(sequence===grokPollSequence&&$('#grok-connection')&&$('#ai-provider')?.value==='grok-subscription')$('#grok-connection').textContent=error.message;}
}
async function grokConnectionAction(action){
 const panel=$('#grok-connection');if(!panel)return;
 panel.querySelectorAll('button').forEach(button=>button.disabled=true);
 try{
  let payload={};
  if(action==='connect'){grokConnectRequest ||= crypto.randomUUID();payload={requestId:grokConnectRequest};}
  if(action==='cancel')payload={requestId:B.assistant.grok?.requestId};
  const status=await api('assistant/grok/'+action,payload);B.assistant.grok=status;
  if(action!=='connect'||!['starting','waiting'].includes(status.status))grokConnectRequest=null;
  paintGrokConnection(status);await pollGrokConnection();
 }catch(error){toast(error.message);paintGrokConnection(B.assistant.grok||{});}
}

async function saveConnection(form){
 const data=new FormData(form),input=$('#ai-key'),submit=document.querySelector('button[form="connection-form"][type="submit"]');
 const payload={provider:data.get('provider'),model:String(data.get('model')).trim(),key:data.get('provider')==='grok-subscription'?'':String(data.get('key')).trim()};
 if(payload.provider==='custom')payload.baseUrl=String(data.get('baseUrl')).trim();
 input.value='';submit.disabled=true;$('#ai-save-status').textContent='Saving…';
 try{
  B.assistant=await api('assistant/configuration',payload);renderChat();
  if(form.isConnected&&modalKind==='ai-connection')connectionSettings(true);
 }catch(error){if(form.isConnected){updateConnectionProvider(false);$('#ai-save-status').textContent=error.message;}else handleError(error);}
 finally{if(submit.isConnected)submit.disabled=false;}
}
async function ask(text){
 text=text.trim();if(!text||!profile()||thinkingInProfile()||permissionSaving[state.active])return false;
 if(!B.assistant?.configured){settings();toast('Complete the secure AI connection first.');return false;}
 const owner=state.active,generation=profileGeneration;
 let accepted=false;
 const request=chatRequests[owner]?.text===text?chatRequests[owner]:{id:crypto.randomUUID(),text};chatRequests[owner]=request;saveChatRequests();
 chatSubmitting[owner]=true;renderChrome();
 try{
  const run=await api('assistant/runs',{profile:owner,text,requestId:request.id});
  accepted=true;
  fenceConversation(owner);
  chatRuns[owner]=run;delete chatRequests[owner];saveChatRequests();
  const thread=chatThreads[owner]||(chatThreads[owner]=[]);
  if(!thread.some(m=>m.id===run.id+'.user'))thread.push({id:run.id+'.user',role:'user',text});
  if(owner===state.active)messages=thread;
  if(activeChatRun(run))scheduleChatPoll(owner,run.id);
  else await finishChatRun(owner,run,generation);
  return true;
 }catch(error){
  if(accepted){toast('Your message was saved. Reconnecting to its result…');scheduleChatPoll(owner,chatRuns[owner].id,3000);return true;}
  try{
   await loadConversation(owner);
   if(chatThreads[owner]?.some(m=>m.id===request.id+'.user')){delete chatRequests[owner];saveChatRequests();return true;}
  }catch{}
  toast(error.message+' Your draft is retained.');return false;
 }finally{chatSubmitting[owner]=false;syncChatPending();renderChrome();}
}
async function dispatch(button){
 const d=button.dataset;
 if(d.modDecision){await decideModAction(d.owner,d.modAction,d.modDecision);return;}
 if(button.matches('a.brand')){await go('chat');return;}
 if(d.page){await go(d.page);return;}
 if(d.prompt){await ask(d.prompt);return;}
 if(d.profile){await switchProfile(d.profile);return;}
 if(d.profileOptions){const rect=button.getBoundingClientRect();showProfileMenu(d.profileOptions,rect.right,rect.bottom,button);return;}
 if(d.profileCommand){editProfile(d.profileId,d.profileCommand);return;}
 if(d.category){category=d.category;selectedCategories=[];offset=0;await renderDiscover();return;}
 if(d.detail){await toggleDetail(d.detail,d.detailPanel);return;}
 if(d.detailRetry){await revealDetail(d.detailRetry,expandedPanelId);return;}
 if(d.detailTab){detailTab=d.detailTab;renderDetail();return;}
 if(d.galleryIndex!==undefined){openGallery(Number(d.galleryIndex));return;}
 if(d.install){await addInstall(d.install,d.release);return;}
 if(d.remove){await addRemoval(d.remove);return;}
 if(d.unqueue!==undefined){const owner=state.active,updated=await api('queue',{profile:owner,expected:queue(),items:queue().filter((_,i)=>i!==Number(d.unqueue))});if(owner!==state.active)return;B.queue=updated;renderChrome();showQueue();return;}
 if(d.job){showJob(await api('jobs/'+d.job));return;}
 if(d.reviewPlan){showPlan(await api('plans/'+d.reviewPlan));return;}
 if(d.apply){watch(await api('apply',{plan:d.apply}));return;}
 if(d.cancel){await api('cancel',{job:d.cancel});toast('Cancellation requested. Waiting for the operation’s final result.');return;}
 if(d.archive){await api('profile-archive',{profile:d.archive});closeDialog();selected=null;await boot();return;}
 if(d.steamQr){await api('steam-auth',{job:d.steamQr,inputId:d.steamInput,method:'qr'});return;}
 if(d.steamClient){await api('steam-auth',{job:d.steamClient,inputId:d.steamInput,method:'steam'});return;}
 if(d.retryGame){const previous=await api('jobs/'+d.retryGame);const job=await api('game-profile',{profile:previous.profile,version:previous.gameVersion,name:previous.targetName,requestId:button.dataset.requestId||=(crypto.randomUUID())});watch(job);return;}
 if(d.deleteVersion){confirmDeleteVersion(d.deleteVersion);return;}
 if(d.confirmDeleteVersion){await deleteGameVersion(d.confirmDeleteVersion,button);return;}
 if(d.profilePurge){confirmProfilePurge(d.profilePurge);return;}
 if(d.profilePurgeConfirm){button.disabled=true;button.textContent='Deleting…';try{await api('profile-delete',{profile:d.profilePurgeConfirm,requestId:d.requestId});closeDialog();await boot(false);settings();}finally{if(button.isConnected){button.disabled=false;button.textContent='Retry deletion';}}return;}
 if(d.profileRestore){await api('profile-restore',{profile:d.profileRestore});await boot(false);settings();return;}
 if(d.restoreReview){openDialog('Restore this recovery point?',profile().name,`<p class="detail-description">Mods and configuration will be restored. Saves remain in place. The current setup is preserved in a new recovery point first. This profile’s pending requests will be cleared.</p>`,`<button class="button button-outline" data-action="history">Back</button><button class="button button-primary" data-restore="${esc(d.restoreReview)}">Restore profile</button>`);return;}
 if(d.restore){watch(await api('restore',{profile:state.active,snapshot:d.restore}));return;}
 switch(d.action){
  case 'stop-chat':await stopChat();break;
  case 'clear-filters':category='All mods';selectedCategories=[];onlyCompatible=false;collection='all';offset=0;$('#catalog-collection').value='all';$('#catalog-collection').dispatchEvent(new Event('change',{bubbles:true}));syncBrowseFilters();break;
  case 'more-categories':{const open=button.getAttribute('aria-expanded')!=='true';button.setAttribute('aria-expanded',String(open));button.textContent=open?'Show less':'Show all';document.querySelectorAll('[data-extra-category]').forEach(el=>el.hidden=!open&&!selectedCategories.includes(el.querySelector('input').dataset.filterCategory));break;}
  case 'toggle-filters':{const panel=button.closest('.browse-filters'),open=panel.classList.toggle('is-open');button.setAttribute('aria-expanded',String(open));positionSelections();break;}
  case 'close':closeDialog();break;
  case 'dismiss-job':lastJob=null;delete changeCards[state.active];closeDialog();renderChrome();break;
  case 'hide-changes':delete changeCards[state.active];renderChat();break;
  case 'sidebar':toggleSidebar();break;
  case 'theme':state.theme=state.theme==='dark'?'light':'dark';save();paintTheme();if(modalKind==='settings')settings();break;
  case 'settings':settings();break;
  case 'settings-close':closeSettings();break;
  case 'ai-connection':connectionSettings();break;
  case 'grok-connect':await grokConnectionAction('connect');break;
  case 'grok-cancel':await grokConnectionAction('cancel');break;
  case 'grok-disconnect':await grokConnectionAction('disconnect');break;
  case 'remove-ai-key':B.assistant=await api('assistant/configuration',{remove:true});renderChat();connectionSettings();toast('Saved key removed.');break;
  case 'activity':showActivity();break;
  case 'new-profile':showNewProfile();break;
  case 'configure':await configureProfile();break;
  case 'game-settings':await gameSettings();break;
  case 'add-installation':addInstallation();break;
  case 'back-detail':closeDialog();break;
  case 'clear-legacy-queue':{const owner=state.active,updated=await api('queue',{profile:owner,expected:queue(),items:[]});if(owner===state.active){B.queue=updated;settings();}break;}
  case 'queue':showQueue();break;
  case 'revise':showQueue();break;
  case 'resolve':watch(await api('plan',{profile:state.active}));break;
  case 'scan':await scan();break;
  case 'history':await showHistory();break;
  case 'refresh':watch(await api('refresh',{profile:state.active}));break;
  case 'reload-catalog':await loadCatalog();break;
  case 'next':offset+=36;await loadCatalog();$('#main').scrollTop=0;break;
  case 'previous':offset=Math.max(0,offset-36);await loadCatalog();$('#main').scrollTop=0;break;
  case 'conversation':showConversation();break;
  case 'collapse-chat':chatModes[state.active]='collapsed';renderChat();$('#reopen-conversation').focus({preventScroll:true});break;
  case 'reopen-chat':chatModes[state.active]=chatSizes[state.active]!==undefined?'expanded':'latest';renderChat();$('#expand-conversation').focus({preventScroll:true});break;
  case 'launch':if(profile()?.draft){await configureProfile();break;}openDialog('Play KSP',profile().name,`<p class="detail-description">Start KSP ${esc(profile().version)} with this profile’s mods and saves on the serving Mac.</p>${queue().length?'<p class="info-note">Pending changes have not been applied. Play will use the current installed setup.</p>':''}`,`<button class="button button-outline" data-action="close">Cancel</button><button class="button button-primary" data-action="confirm-launch">Play</button>`);break;
  case 'confirm-launch':{const result=await api('launch',{profile:state.active});closeDialog();await boot(false);toast(result.message);break;}
  case 'reconnect':await boot();break;
 }
}
function showConnectionError(error){$('#app').dataset.view='connection-error';$('#assistant-dock').hidden=true;document.querySelector('[data-action="launch"]').disabled=true;$('#page-content').innerHTML=heading('Manager unavailable',error.message)+`<button class="button button-outline" data-action="reconnect">Reconnect</button>`;}
document.addEventListener('click',event=>{const button=event.target.closest('button,a.brand');if(button&&!button.disabled)dispatch(button).catch(handleError);});
document.addEventListener('input',event=>{
 if(event.target.id==='ai-base-url')updateConnectionProvider(false);
 if(event.target.id==='chat-input')saveChatDraft(state.active,event.target.value);
 if(event.target.id==='mod-search'){query=event.target.value;offset=0;clearTimeout(searchTimer);searchTimer=setTimeout(loadCatalog,180);}
 if(event.target.id==='installed-search'){collapseDetail();installedQuery=event.target.value;const items=B.inventory.managed.filter(m=>!m.official&&`${m.name} ${m.author}`.toLowerCase().includes(installedQuery.toLowerCase()));$('#installed-rows').innerHTML=installedRows(items);}
});
document.addEventListener('change',event=>{
 if(event.target.id==='chat-permission')savePermissionMode(event.target.value);
 if(event.target.id==='ai-provider')updateConnectionProvider();
 if(event.target.id==='ai-base-url')updateConnectionProvider(false);
 if(event.target.id==='catalog-collection'){collection=event.target.value;offset=0;syncBrowseFilters();loadCatalog();}
 if(event.target.dataset.filterCategory){const value=event.target.dataset.filterCategory;selectedCategories=event.target.checked?[...selectedCategories,value]:selectedCategories.filter(c=>c!==value);category='All mods';offset=0;syncBrowseFilters();loadCatalog();}
 if(event.target.id==='compatible-only'){onlyCompatible=event.target.checked;offset=0;syncBrowseFilters();loadCatalog();}
 if(event.target.id==='release-select')showDetail(selected.id,event.target.value).catch(handleError);
});
document.addEventListener('submit',async event=>{
 const form=event.target;if(!['draft-form','configure-form','register-form','edit-profile-form','chat-form','connection-form'].includes(form.id))return;event.preventDefault();
 if(form.id==='connection-form'){await saveConnection(form);return;}
 if(form.id==='chat-form'){await submitChat();return;}
 const data=new FormData(form),submit=document.querySelector('button[form="'+form.id+'"][type="submit"]');if(submit)submit.disabled=true;
 try{
  if(form.id==='draft-form'){const created=await api('profile-drafts',{name:String(data.get('name')).trim()});closeDialog();await switchProfile(created.id);}
  if(form.id==='register-form'){await api('game-sources',{path:String(data.get('path')).trim()});if(settingsActive){await boot(false);await gameSettings();}else{closeDialog();await boot(false);await go('configuration');}}
  if(form.id==='configure-form'){const job=await api('game-profile',{profile:state.active,name:String(data.get('name')||profile().name).trim(),version:data.get('version'),requestId:form.dataset.requestId||=(crypto.randomUUID())});watch(job);}
  if(form.id==='edit-profile-form'){
   const source=state.profiles.find(p=>p.id===form.dataset.id),name=String(data.get('name')).trim();
   if(form.dataset.mode==='rename'){await api('profile-rename',{profile:source.id,name});closeDialog();await boot(false);}
   else if(source.draft){const created=await api('profile-drafts',{name});closeDialog();await switchProfile(created.id);}
   else watch(await api('profiles',{name,source:source.id,mode:'clone',includeSaves:data.has('saves')}));
  }
 }catch(error){handleError(error);if(submit?.isConnected)submit.disabled=false;}
});
window.addEventListener('kerbal-installation-selected',async event=>{try{await api('game-sources',{path:event.detail});await boot(false);if(settingsActive)await gameSettings();else await go('configuration');}catch(error){handleError(error);}});
document.addEventListener('error',event=>{if(event.target.matches?.('.catalog-card-art img'))event.target.remove();},true);
window.addEventListener('storage',event=>{if(event.key==='kerbal-manager-ui-v2'){try{const saved=JSON.parse(event.newValue)||{};if(['dark','light'].includes(saved.theme)){state.theme=saved.theme;paintTheme();if(settingsActive&&modalKind==='settings')settings();}}catch{}}});
window.addEventListener('focus',()=>refreshStatus());
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')refreshStatus();});

window.matchMedia('(max-width:700px)').addEventListener('change',()=>closeSidebar());
hydrate();syncSidebar();paintTheme();boot().then(()=>{if(settingsEntry)settings();}).catch(showConnectionError);
