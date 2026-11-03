'use strict';
// Policy and action state come from the host, never from model-authored text.
const profileActions={},profilePermissions={},actionPolls={},actionRevisions={},permissionSaving={},manualSubmissions={};
let manualRequests={};try{manualRequests=JSON.parse(localStorage.getItem('vector-mod-requests-v1'))||{};}catch{}
const ACTION_ACTIVE=['resolving','starting','applying','cancelling'];
function permissionFor(owner=state.active){return profilePermissions[owner]||{mode:'ask',revision:0};}
function actionsFor(owner=state.active){return profileActions[owner]||[];}
function hasActiveModActions(owner=state.active){return actionsFor(owner).some(a=>ACTION_ACTIVE.includes(a.status));}
function actionRevision(owner){return actionRevisions[owner]||0;}
function fenceActions(owner){actionRevisions[owner]=actionRevision(owner)+1;}
function acceptActionSnapshot(data,revision){
 const owner=data.profile;if(!owner||revision!==undefined&&revision!==actionRevision(owner))return false;
 profileActions[owner]=data.actions||[];
 if(data.permission&&!permissionSaving[owner])profilePermissions[owner]=data.permission;
 if(hasActiveModActions(owner))scheduleActionPoll(owner);else if(owner===state.active)scheduleActionPoll(owner,2500);
 return true;
}
function acceptModAction(action){
 const owner=action.profile;fenceActions(owner);
 const items=actionsFor(owner),index=items.findIndex(a=>a.id===action.id);
 profileActions[owner]=index<0?[...items,action]:items.map((a,i)=>i===index?action:a);
 if(ACTION_ACTIVE.includes(action.status))scheduleActionPoll(owner,150);
}
function scheduleActionPoll(owner,delay=700){clearTimeout(actionPolls[owner]);actionPolls[owner]=setTimeout(()=>pollModActions(owner).catch(handleError),delay);}
async function pollModActions(owner){
 const revision=actionRevision(owner),hadActive=hasActiveModActions(owner),before=JSON.stringify([actionsFor(owner),permissionFor(owner)]);
 try{
  const data=await api('mod-actions?'+new URLSearchParams({profile:owner}));
  if(!acceptActionSnapshot(data,revision))return;
  if(owner===state.active){
   const nextBusy=!!B?.activeJob||hasActiveModActions(owner),changed=before!==JSON.stringify([actionsFor(owner),permissionFor(owner)])||busy!==nextBusy;
   busy=nextBusy;if(changed||hadActive){renderChrome();refreshModActionSlots();}
  }
  if(!hasActiveModActions(owner)&&(hadActive||B?.activeJob)){
   await refreshActionInventory(state.active,profileGeneration);
  }
 }catch(error){if(hasActiveModActions(owner)||owner===state.active)scheduleActionPoll(owner,2500);else throw error;}
}
async function refreshActionInventory(owner,generation){
 const updated=await api(bootstrapPath(owner));
 if(owner!==state.active||generation!==profileGeneration)return;
 const scroll=$('#main').scrollTop,focused=document.activeElement?.id;
 syncState(updated);renderChrome();
 if(page==='installed'){renderInstalled();$('#main').scrollTop=scroll;if(focused)document.getElementById(focused)?.focus({preventScroll:true});}
 else refreshModActionSlots();
}
function syncPermissionPicker(){
 const select=$('#chat-permission'),holder=$('.chat-permission-picker');if(!select||!holder)return;
 const policy=permissionFor(),mode=policy.mode;
 holder.dataset.mode=mode;select.disabled=!profile()||!!permissionSaving[state.active];
 if(select.value!==mode){select.value=mode;select.dispatchEvent(new Event('vector-select-refresh'));}
 const send=$('#chat-form button[type="submit"]');if(send&&permissionSaving[state.active])send.disabled=true;
}
async function savePermissionMode(mode){
 const owner=state.active;if(!owner||permissionSaving[owner])return;
 permissionSaving[owner]=true;renderChrome();
 try{const permission=await api('assistant/permission',{profile:owner,mode});fenceActions(owner);profilePermissions[owner]=permission;}
 catch(error){handleError(error);}
 finally{delete permissionSaving[owner];if(owner===state.active)renderChrome();}
}
function actionTitle(action){
 const requests=action.requests||[],removal=requests[0]?.type==='remove',name=requests.length===1?(requests[0].name||requests[0].id):`${requests.length} mods`;
 return `${removal?'Remove':'Install'} ${name||'mods'}`;
}
function installProgress(progress,status,created){
 const fallback={resolving:'Checking dependencies',starting:'Preparing installation',applying:'Applying changes',cancelling:'Stopping safely'};
 const label=status==='cancelling'?'Stopping safely':progress?.label||fallback[status]||'Working';
 const raw=progress?.percent,percent=typeof raw==='number'&&Number.isFinite(raw)?Math.max(0,Math.min(100,raw)):null;
 const seconds=Math.max(0,Math.floor((Date.now()-Date.parse(created))/1000)),elapsed=Number.isFinite(seconds)?(seconds>=60?`${Math.floor(seconds/60)}m ${seconds%60}s`:`${seconds}s`):'';
 return `<div class="install-progress"><div class="install-progress-heading"><span>${esc(label)}</span><small>${percent===null?esc(elapsed):`CKAN ${Math.round(percent)}%${elapsed?' · '+esc(elapsed):''}`}</small></div><div class="install-progress-track ${percent===null?'is-indeterminate':''}" role="progressbar" aria-label="${esc(label)}" aria-valuemin="0" aria-valuemax="100" ${percent===null?'':`aria-valuenow="${percent}"`}><span style="width:${percent===null?30:percent}%"></span></div>${progress?.detail?`<small class="install-progress-detail">${esc(progress.detail)}</small>`:''}</div>`;
}
function permissionCard(action){
 const status=action.status,pending=status==='awaiting_approval',active=ACTION_ACTIVE.includes(status),done=status==='completed';
 const labels={resolving:'Checking dependencies',starting:'Starting',applying:'Applying changes',cancelling:'Stopping safely',awaiting_approval:'Needs permission',completed:action.verified?'Applied and verified':'Completed',declined:'Declined',cancelled:'Stopped',failed:'Could not complete',interrupted:'Interrupted'};
 const changes=action.changes||[],dependencies=changes.filter(c=>!c.requested).length;
 const details=changes.length?`<details class="permission-details"><summary>${changes.length} change${changes.length===1?'':'s'}${dependencies?` · ${dependencies} related`:''}${action.downloadBytes?` · ${bytes(action.downloadBytes)}`:''}</summary><ul>${changes.map(c=>`<li><span><strong>${esc(c.name||c.id)}</strong><small>${c.type==='remove'?'Remove':'Install'}${c.version?' · '+esc(displayVersion(c.version)):''} · ${c.requested?'Requested':c.type==='install'?'Required dependency':'Dependent removal'}</small></span></li>`).join('')}</ul></details>`:'';
 const decisions=pending?`<button class="button button-text" data-mod-decision="decline" data-mod-action="${esc(action.id)}" data-owner="${esc(action.profile)}">Decline</button><button class="button button-primary" data-mod-decision="allow" data-mod-action="${esc(action.id)}" data-owner="${esc(action.profile)}">${action.origin==='manual'?'Continue':'Allow once'}</button>`:active?`<button class="button button-text" data-mod-decision="cancel" data-mod-action="${esc(action.id)}" data-owner="${esc(action.profile)}" ${status==='cancelling'?'disabled':''}>Stop</button>`:!done&&action.job?`<button class="button button-text" data-job="${esc(action.job)}">View details</button>`:'';
 return `<section class="permission-card ${pending?'needs-permission':''}" aria-label="${esc(actionTitle(action))}" data-permission-card="${esc(action.id)}"><header><span class="permission-status">${icon(done?'check':pending?'shield':active?'pulse':'alert')}${labels[status]||esc(status)}</span>${action.origin==='mcp'?'<small>External agent</small>':action.automatic?'<small>Automatic</small>':''}</header><h3 tabindex="-1">${esc(actionTitle(action))}</h3>${active?installProgress(action.progress,status,action.created):!done&&action.message?`<p>${esc(action.message)}</p>`:''}${details}${decisions?`<footer>${decisions}</footer>`:''}</section>`;
}
function conversationActionCards(message){return actionsFor().filter(a=>a.origin==='chat'&&message.role==='assistant'&&message.id===a.run+'.assistant').map(permissionCard).join('');}
function orphanActionCards(messages){const ids=new Set(messages.map(m=>m.id));return actionsFor().filter(a=>['chat','mcp'].includes(a.origin)&&!ids.has(a.run+'.assistant')&&([...ACTION_ACTIVE,'awaiting_approval'].includes(a.status))).map(permissionCard).join('');}
function latestManualAction(mod){return [...actionsFor()].reverse().find(a=>a.origin==='manual'&&(a.requests||[]).some(r=>r.id===mod));}
function modActionMarkup(mod){
 const action=latestManualAction(mod);if(!action||['completed','declined'].includes(action.status))return '';
 if(ACTION_ACTIVE.includes(action.status))return `<div class="mod-inline-progress">${installProgress(action.progress,action.status,action.created)}<button class="button button-text" data-mod-decision="cancel" data-mod-action="${esc(action.id)}" data-owner="${esc(action.profile)}" ${action.status==='cancelling'?'disabled':''}>Stop</button></div>`;
 return permissionCard(action);
}
function refreshModActionSlots(){
 document.querySelectorAll('[data-mod-action-slot]').forEach(slot=>{const next=modActionMarkup(slot.dataset.modActionSlot);if(slot.innerHTML!==next)slot.innerHTML=next;});
 document.querySelectorAll('.catalog-card [data-install]').forEach(button=>{
  const action=latestManualAction(button.dataset.install),active=action&&[...ACTION_ACTIVE,'awaiting_approval'].includes(action.status),installed=B?.inventory.managed.some(m=>m.id===button.dataset.install);
  button.textContent=installed?'Installed':active?(action.status==='awaiting_approval'?'Waiting':'Installing…'):'Install';
  button.disabled=!!installed||!!active||busy||button.dataset.incompatible==='true';
 });
}
async function decideModAction(owner,id,decision){
 if(owner!==state.active)return;
 const action=await api('assistant/decision',{profile:owner,action:id,decision});acceptModAction(action);
 if(owner===state.active){busy=!!B?.activeJob||hasActiveModActions(owner);renderChrome();refreshModActionSlots();}
}
async function submitModAction(id,kind,version=null){
 const owner=state.active,generation=profileGeneration,p=profile();
 if(p.draft){await go('configuration');await configureProfile();return;}
 if(!p.managed){editProfile(owner,'duplicate');return;}
 const key=`${owner}:${kind}:${id}:${version||''}`;
 if(manualSubmissions[key])return;
 if(busy||hasActiveModActions())throw Error('Wait for the current operation to finish.');
 const requestId=manualRequests[key]||crypto.randomUUID();manualRequests[key]=requestId;
 try{localStorage.setItem('vector-mod-requests-v1',JSON.stringify(manualRequests));}catch{}
 manualSubmissions[key]=true;
 try{
  const action=await api('mod-action',{profile:owner,id,action:kind,version,requestId});acceptModAction(action);delete manualRequests[key];
  try{localStorage.setItem('vector-mod-requests-v1',JSON.stringify(manualRequests));}catch{}
  if(owner===state.active){busy=hasActiveModActions(owner);renderChrome();refreshModActionSlots();if(!ACTION_ACTIVE.includes(action.status)&&action.status!=='awaiting_approval')await refreshActionInventory(owner,generation);}
 }finally{delete manualSubmissions[key];}
}
