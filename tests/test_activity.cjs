const {test}=require('node:test');
const assert=require('node:assert/strict');
const Activity=require('../web/activity.js');

const start='2026-11-03T20:00:00Z';
const run={id:'first',status:'running',created:start,activity:'Waiting for Grok…',events:[{phase:'tool_complete',label:'Found 12 matching mods',at:'2026-11-03T20:00:05Z'},{phase:'reasoning',label:'private-reasoning-marker',at:start}]};

test('activity shows a real stage, elapsed time and completed work without reasoning',()=>{
 const html=Activity.render(run,Date.parse(start)+65000);
 assert.match(html,/Waiting for Grok/);assert.match(html,/1m 5s/);assert.match(html,/Found 12 matching mods/);
 assert.doesNotMatch(html,/private-reasoning-marker/);
});

test('completed elapsed time stops at the run end and labels remain text',()=>{
 const html=Activity.render({...run,status:'succeeded',ended:'2026-11-03T20:00:12Z',events:[{phase:'tool_complete',label:'<img src=x onerror=alert(1)>',at:start}]},Date.parse(start)+100000);
 assert.match(html,/12s/);assert.doesNotMatch(html,/<img/);assert.match(html,/&lt;img/);
 assert.doesNotMatch(html,/thinking-dots/);
});

test('poll updates preserve an expanded activity list and only replace changed entries',()=>{
 const nodes={};let writes=0;
 const list={};Object.defineProperty(list,'innerHTML',{set(value){writes++;this.value=value;},get(){return this.value;}});
 for(const key of ['[data-activity-label]','[data-activity-elapsed]','[data-activity-summary]'])nodes[key]={textContent:''};
 nodes['[data-activity-entries]']=list;nodes['.activity-history']={open:true,hidden:false};
 const root={dataset:{},querySelector:key=>nodes[key]};
 Activity.update(root,run,Date.parse(start)+6000);const first=writes;
 Activity.update(root,{...run,activity:'Reading mod details…'},Date.parse(start)+7000);
 assert.equal(writes,first);assert.equal(nodes['.activity-history'].open,true);
 assert.equal(nodes['[data-activity-label]'].textContent,'Reading mod details…');
 assert.equal(nodes['[data-activity-elapsed]'].textContent,'7s');
 Activity.update(root,{...run,events:[...run.events,{phase:'tool_complete',label:'Read Waterfall',at:start}]},Date.parse(start)+8000);
 assert.equal(writes,first+1);assert.equal(nodes['.activity-history'].open,true);
});


test('long runs show the total completed count while rendering only recent steps',()=>{
 const view=Activity.describe({...run,completedSteps:42,events:Array.from({length:20},(_,i)=>({phase:'tool_complete',label:'Step '+i,at:start}))});
 assert.match(view.summary,/42 steps/);assert.equal(view.events.length,12);
});
