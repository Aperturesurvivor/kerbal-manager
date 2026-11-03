(function(root){
 'use strict';
 const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 function duration(milliseconds){
  if(!Number.isFinite(milliseconds))return '';
  const seconds=Math.max(0,Math.floor(milliseconds/1000));
  return seconds>=60?`${Math.floor(seconds/60)}m ${seconds%60}s`:`${seconds}s`;
 }
 function describe(run,now=Date.now()){
  const active=!!run&&['queued','running','stopping'].includes(run.status);
  const elapsed=duration((run?.ended?Date.parse(run.ended):now)-Date.parse(run?.created));
  const events=(Array.isArray(run?.events)?run.events:[]).filter(e=>e&&e.phase==='tool_complete'&&typeof e.label==='string').slice(-12);
  const count=Number.isSafeInteger(run?.completedSteps)?Math.max(events.length,run.completedSteps):events.length;
  const label=run?.activity||'Starting request…';
  const summary=events.length?`${events.at(-1).label} · ${count} step${count===1?'':'s'}${!active&&elapsed?' · '+elapsed:''}`:'Activity';
  return {active,elapsed,events,label,summary};
 }
 function entries(events,created){return events.map(e=>`<li><span>${escape(e.label)}</span><time>${escape(duration(Date.parse(e.at)-Date.parse(created)))}</time></li>`).join('');}
 function render(run,now=Date.now()){
  const view=describe(run,now);if(!view.active&&!view.events.length)return '';
  return `<section class="assistant-activity ${view.active?'':'is-finished'}" data-run-id="${escape(run?.id||'')}">${view.active?`<div class="assistant-thinking"><span data-activity-label role="status" aria-live="polite">${escape(view.label)}</span><span class="thinking-dots" aria-hidden="true"><i></i><i></i><i></i></span><small data-activity-elapsed aria-live="off">${escape(view.elapsed)}</small></div>`:''}<details class="activity-history" aria-label="Assistant activity" ${view.events.length?'':'hidden'}><summary><span data-activity-summary>${escape(view.summary)}</span></summary><ol data-activity-entries>${entries(view.events,run?.created)}</ol></details></section>`;
 }
 function update(node,run,now=Date.now()){
  if(!node)return;
  const view=describe(run,now);
  for(const [selector,value] of [['[data-activity-label]',view.label],['[data-activity-elapsed]',view.elapsed],['[data-activity-summary]',view.summary]]){
   const target=node.querySelector(selector);if(target&&target.textContent!==value)target.textContent=value;
  }
  const details=node.querySelector('.activity-history');if(details)details.hidden=!view.events.length;
  const signature=JSON.stringify([run?.id,view.events]);
  if(node.dataset.activitySignature!==signature){
   const list=node.querySelector('[data-activity-entries]');if(list)list.innerHTML=entries(view.events,run?.created);
   node.dataset.activitySignature=signature;
  }
 }
 const api={describe,render,update};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.ChatActivity=api;
})(typeof globalThis!=='undefined'?globalThis:this);
