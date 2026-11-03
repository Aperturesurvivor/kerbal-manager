const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
function renderer(preferences=null,storage={}){
 const main={innerHTML:'',dataset:{}};
 const context=vm.createContext({crypto:require('node:crypto').webcrypto,chatModes:{},chatSizes:{},profileGeneration:0,URLSearchParams,setTimeout:()=>0,clearTimeout:()=>{},localStorage:{getItem:key=>storage[key]??(key==='kerbal-manager-ui-v2'?JSON.stringify(preferences):null),setItem:(key,value)=>{storage[key]=value;}},document:{querySelector:()=>main,querySelectorAll:()=>[],getElementById:()=>null},$:()=>main,icon:()=>'',esc:v=>String(v??''),renderChat:()=>{},rememberSelectionPositions:()=>{}});
 const motion=readFileSync(new URL('../web/workspace.js',`file://${__filename}`),'utf8');vm.runInContext(motion.slice(motion.indexOf('const esc='),motion.indexOf('const $=')),context);
 vm.runInContext(readFileSync(new URL('../web/actions.js',`file://${__filename}`),'utf8'),context);
 const source=readFileSync(new URL('../web/app.js',`file://${__filename}`),'utf8');
 vm.runInContext(source.split("document.addEventListener('click'")[0],context);
 vm.runInContext('renderChrome=()=>{};closeSidebar=()=>{};toast=()=>{};',context);
 return {context,main};
}
test('conversation reload observes a saved run without resubmitting it',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];requests=[];api=async path=>{requests.push(path);return {profile:'one',messages:[{id:'saved.user',role:'user',text:'Saved question'}],run:{id:'saved',profile:'one',status:'running',activity:'Searching the catalog…'}}}`,context);
 await vm.runInContext('loadConversation()',context);
 assert.equal(vm.runInContext('messages[0].text',context),'Saved question');
 assert.equal(vm.runInContext('thinkingInProfile()',context),true);
 assert.equal(vm.runInContext('chatRuns.one.activity',context),'Searching the catalog…');
 assert.deepEqual(Array.from(vm.runInContext('requests',context)),['assistant/thread?profile=one']);
});
test('drafts survive a new page context and unconfigured submission',async()=>{
 const storage={},first=renderer(null,storage);
 vm.runInContext(`state.active='one';saveChatDraft('one','Keep my draft')`,first.context);
 const {context}=renderer(null,storage);
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];B={assistant:{configured:false}};settings=()=>{};toast=()=>{};input={value:'Keep my draft',focus(){}};$=()=>input`,context);
 await vm.runInContext('submitChat()',context);
 assert.equal(vm.runInContext('input.value',context),'Keep my draft');
 assert.equal(vm.runInContext('chatDrafts.one',context),'Keep my draft');
});
test('a late conversation load cannot replace the current profile messages',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';messages=[{role:'user',text:'One'}];api=()=>new Promise(resolve=>{finishChatLoad=resolve});pending=loadConversation();state.active='two';profileGeneration++;messages=[{role:'user',text:'Two'}];finishChatLoad({profile:'one',messages:[{role:'assistant',text:'Old'}],run:null})`,context);
 await vm.runInContext('pending',context);
 assert.equal(vm.runInContext('messages[0].text',context),'Two');
});
test('a lost submission response reuses its identifier and preserves the draft',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];B={assistant:{configured:true}};messages=[];toast=()=>{};requestIds=[];api=async(path,data)=>{if(path==='assistant/runs')requestIds.push(data.requestId);throw Error('Offline')}`,context);
 await vm.runInContext(`ask('Hello')`,context);await vm.runInContext(`ask('Hello')`,context);
 assert.equal(vm.runInContext('requestIds.length',context),2);
 assert.equal(vm.runInContext('requestIds[0]===requestIds[1]',context),true);
 assert.equal(vm.runInContext('messages.length',context),0);
});
test('Stop targets the saved run in the selected profile',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';chatRuns.one={id:'run-one',profile:'one',status:'running'};chatRuns.two={id:'run-two',profile:'two',status:'running'};api=async(path,data)=>{stopped=data.run;return {...chatRuns.one,status:'stopping'}}`,context);
 await vm.runInContext('stopChat()',context);
 assert.equal(vm.runInContext('stopped',context),'run-one');assert.equal(vm.runInContext('chatRuns.two.status',context),'running');
});
test('an accepted submission stays accepted when the following history refresh fails',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];B={assistant:{configured:true}};messages=[];api=async(path,data)=>{if(path==='assistant/runs')return {id:data.requestId,profile:'one',status:'succeeded',effects:[]};throw Error('Refresh offline')}`,context);
 const accepted=await vm.runInContext(`ask('Hello')`,context);
 assert.equal(accepted,true);
 assert.equal(vm.runInContext('messages[0].text',context),'Hello');
});
test('a stale history GET cannot discard a newly accepted run or its message',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];B={assistant:{configured:true}};messages=[];api=(path,data)=>path==='assistant/runs'?Promise.resolve({id:data.requestId,profile:'one',status:'running'}):new Promise(resolve=>{oldHistory=resolve});historyLoad=loadConversation()`,context);
 await vm.runInContext(`ask('New request')`,context);
 vm.runInContext(`oldHistory({profile:'one',messages:[],run:null})`,context);await vm.runInContext('historyLoad',context);
 assert.equal(vm.runInContext('chatRuns.one.status',context),'running');
 assert.equal(vm.runInContext('messages[0].text',context),'New request');
});
test('a delayed Stop response cannot replace a newer run',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';chatRuns.one={id:'old-run',profile:'one',status:'running'};api=()=>new Promise(resolve=>{finishStop=resolve});pending=stopChat();chatRuns.one={id:'new-run',profile:'one',status:'running'};finishStop({id:'old-run',profile:'one',status:'stopping'})`,context);
 await vm.runInContext('pending',context);assert.equal(vm.runInContext('chatRuns.one.id',context),'new-run');
});
test('catalog cards use local publisher artwork, credit and existing queue actions',()=>{
 const {context}=renderer();
 vm.runInContext(`B={inventory:{managed:[]},queue:[]};cardMod={id:'Waterfall',name:'Waterfall',description:'Engine plumes',category:'Visuals',version:'0.11',media:{images:[{path:'./api/media/'+ 'a'.repeat(64),alt:'Engine plume preview',credit:'Publisher',source:'https://example.com/mod'}]}}`,context);
 const card=vm.runInContext('catalogCard(cardMod)',context);
 assert.match(card,/catalog-card-art/);assert.match(card,/<img[^>]*src="\.\/api\/media\/[a-f0-9]{64}"/);
 assert.match(card,/Publisher/);assert.match(card,/data-install="Waterfall"/);assert.match(card,/data-detail="Waterfall"/);
 vm.runInContext(`profileActions[state.active]=[{id:'pending',profile:state.active,origin:'manual',status:'resolving',requests:[{id:'Waterfall',type:'install'}]}]`,context);
 assert.match(vm.runInContext('catalogCard(cardMod)',context),/disabled[^>]*>Installing…/);
 vm.runInContext(`B.queue=[];B.inventory.managed=[{id:'Waterfall'}]`,context);
 assert.match(vm.runInContext('catalogCard(cardMod)',context),/disabled[^>]*>Installed/);
});
test('catalog cards without artwork have a fallback and reject external image paths',()=>{
 const {context}=renderer();
 vm.runInContext(`B={inventory:{managed:[]},queue:[]};cardMod={id:'Unknown',name:'Unknown',description:'Mod description',category:'Parts',version:'1'}`,context);
 let card=vm.runInContext('catalogCard(cardMod)',context);
 assert.match(card,/No preview available/);assert.doesNotMatch(card,/<img/);
 vm.runInContext(`cardMod.media={images:[{path:'https://example.com/tracker.png'}]}`,context);
 assert.doesNotMatch(vm.runInContext('catalogCard(cardMod)',context),/<img/);
});
test('catalog cards prefer a verified main image while retaining gallery metadata',()=>{
 const {context}=renderer();
 vm.runInContext(`B={inventory:{managed:[]},queue:[]};cardMod={id:'One',name:'One',version:'1',media:{mainImage:{path:'./api/media/'+'b'.repeat(64),source:'https://www.curseforge.com/kerbal/ksp-mods/one',credit:'CF publisher'},images:[{path:'./api/media/'+'a'.repeat(64),source:'https://example.com/gallery',credit:'Gallery publisher'}]}}`,context);
 const card=vm.runInContext('catalogCard(cardMod)',context);
 assert.match(card,new RegExp('src="\\./api/media/'+'b'.repeat(64)+'"'));
 assert.match(card,/CF publisher/);assert.doesNotMatch(card,/Gallery publisher/);
});
test('Browse renders cards and its search omits the shortcut hint',async()=>{
 const {context,main}=renderer();
 vm.runInContext(`page='discover';state.active='one';state.profiles=[{id:'one',name:'One',version:'1.12.5'}];filterOptions={categories:['Parts Pack','Science']};syncBrowseFilters=()=>{};loadCatalog=async()=>{};positionSelections=()=>{}`,context);
 await vm.runInContext('renderDiscover()',context);
 assert.match(main.innerHTML,/id="mod-search"/);assert.doesNotMatch(main.innerHTML,/<kbd>|⌘/);
 assert.match(main.innerHTML,/<aside class="browse-filters"/);assert.match(main.innerHTML,/data-filter-category="Science"/);assert.doesNotMatch(main.innerHTML,/version-search|data-filter-version/);assert.match(main.innerHTML,/clear-filters/);assert.match(main.innerHTML,/id="compatible-only"[^>]*role="switch"/);
 main.scrollTop=100;
 vm.runInContext(`B={inventory:{managed:[]},queue:[]};catalog={items:[{id:'One',name:'One',description:'First',version:'1'}],total:1,limit:36};restoreInlineDetail=()=>{};renderCatalog()`,context);
 assert.match(main.innerHTML,/catalog-grid/);assert.match(main.innerHTML,/catalog-card-art/);
 assert.equal(main.scrollTop,0);
});
test('unavailable setup offers Configuration without losing the selected record',async()=>{
 const {context,main}=renderer();
 vm.runInContext(`state.profiles=[{id:'missing',name:'Old installation',path:'/old/KSP',available:false}];state.active='missing';discover=()=>{throw Error('Unavailable catalog loaded')};`,context);
 for(const p of ['installed','discover','diagnose']){
  await vm.runInContext(`page='${p}';renderPage()`,context);
  assert.match(main.innerHTML,/Installation unavailable/);assert.match(main.innerHTML,/data-page="configuration"/);
 }
});
test('a newly named profile can exist without a game version',async()=>{
 const {context,main}=renderer();
 vm.runInContext(`state.profiles=[{id:'draft',name:'Later',draft:true,available:false}];state.active='draft';page='installed';`,context);
 await vm.runInContext(`renderPage()`,context);
 assert.match(main.innerHTML,/Choose a game version/);assert.match(main.innerHTML,/Configure profile/);
});
test('version selection prepares the game without asking for an installation folder',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='draft';state.profiles=[{id:'draft',name:'Later',draft:true}];openDialog=(title,subtitle,body,footer,kind)=>{modalKind=kind;dialogBody=body;dialogFooter=footer};api=async()=>({helperAvailable:true,versions:[{version:'1.12.5',downloadable:true},{version:'1.11.2',detected:true}]});`,context);
 await vm.runInContext('configureProfile()',context);
 const body=vm.runInContext('dialogBody',context);
 assert.match(body,/name="version"/);assert.match(body,/value="1.11.2" selected/);
 assert.doesNotMatch(body,/name="source"|name="path"|Add installation/);
 assert.match(vm.runInContext('dialogFooter',context),/Use this version/);
});
test('a late version list cannot reopen a picker after changing profile',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One',draft:true}];openDialog=(title,subtitle,body,footer,kind)=>{modalKind=kind;dialogCount=(typeof dialogCount==='number'?dialogCount:0)+1};api=()=>new Promise(resolve=>{finishVersions=resolve});pending=configureProfile();state.active='two';profileGeneration++;finishVersions({versions:[]});`,context);
 await vm.runInContext('pending',context);assert.equal(vm.runInContext('dialogCount',context),1);
});
test('Steam connection directs users to the first-party client without credential fields',()=>{
 const {context}=renderer();
 const method=vm.runInContext("steamAuthMarkup({id:'job',steamAuth:{phase:'method',inputId:'prompt'}})",context);
 assert.match(method,/Continue in Steam/);assert.doesNotMatch(method,/Approve with Steam mobile|data-steam-qr/);
 assert.doesNotMatch(method,/<input|<form/);
 const client=vm.runInContext("steamAuthMarkup({id:'job',steamAuth:{phase:'steam-client',version:'1.11.2',steamUrl:'steam:\/\/gameproperties\/220200\/betas'}})",context);
 assert.match(client,/Install in Steam/);assert.match(client,/1.11.2/);assert.doesNotMatch(client,/<input|<form/);
});
test('unchanged operation polling preserves the mounted Steam controls',()=>{
 const {context,main}=renderer();let writes=0,html='';
 Object.defineProperty(main,'innerHTML',{get:()=>html,set:value=>{html=value;writes++;}});
 vm.runInContext(`job={status:'running',message:'Connect Steam',steamAuth:{phase:'method',inputId:'current'}};updateJobDetail(job);updateJobDetail(JSON.parse(JSON.stringify(job)))`,context);
 assert.equal(writes,1);
 vm.runInContext(`job.steamAuth={phase:'steam-client',version:'1.11.2'};updateJobDetail(job)`,context);
 assert.equal(writes,2);assert.match(html,/Install in Steam/);
});
test('a failed game operation exposes retry without losing its target',()=>{
 const {context}=renderer();
 vm.runInContext(`state.profiles=[{id:'one',name:'Original'}];openDialog=(title,subtitle,body,footer)=>{resultSubtitle=subtitle;resultFooter=footer};showJob({id:'failed-game',profile:'one',targetName:'Alternate',gameVersion:'1.11.2',status:'failed',label:'Create profile',message:'Try again'})`,context);
 assert.match(vm.runInContext('resultSubtitle',context),/Alternate/);
 assert.match(vm.runInContext('resultFooter',context),/data-retry-game="failed-game"/);
});
test('resolved review labels dependencies and keeps Apply explicit and profile-scoped',()=>{
 const {context}=renderer();
 vm.runInContext(`state.profiles=[{id:'one',name:'Exploration',version:'1.12.5',available:true,managed:true}];state.active='one';B={freeBytes:12*1024**3};openDialog=()=>{throw Error('Review opened an overlay')};
 showPlan({id:'plan-one',profile:'one',requests:[{id:'Waterfall'}],changes:[{id:'Waterfall',name:'Waterfall',version:'1',type:'install',size:1},{id:'ModuleManager',name:'ModuleManager',version:'4',type:'install',size:1}],downloadBytes:2,output:'fixture'});`,context);
 const card=vm.runInContext('changeCardMarkup()',context);
 assert.match(card,/Exploration/);assert.match(card,/Requested/);assert.match(card,/Required dependency/);assert.match(card,/data-apply="plan-one"/);assert.match(card,/Revise requests/);assert.doesNotMatch(card,/data-apply="plan-one" disabled/);
});
test('a queue response cannot replace another profile’s queue after switching',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.profiles=[{id:'one',name:'One',managed:true},{id:'two',name:'Two',managed:true}];state.active='one';B={queue:[]};selected={id:'Waterfall',name:'Waterfall',version:'1'};api=()=>new Promise(resolve=>{finishQueue=resolve});pending=addInstall('Waterfall');state.active='two';B={queue:[{id:'Other',type:'install'}]};finishQueue({id:'operation',profile:'one',origin:'manual',status:'resolving',requests:[{id:'Waterfall',type:'install'}]});`,context);
 await vm.runInContext('pending',context);
 assert.equal(vm.runInContext('B.queue[0].id',context),'Other');
});
test('late release detail responses do not replace a newer selection',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';api=path=>new Promise(resolve=>{if(path.includes('version=A'))firstDetail=resolve;else secondDetail=resolve});renderDetail=()=>{};first=showDetail('mod','A');second=showDetail('mod','B');secondDetail({id:'mod',version:'B'});`,context);
 await vm.runInContext('second',context);
 vm.runInContext(`firstDetail({id:'mod',version:'A'})`,context);await vm.runInContext('first',context);
 assert.equal(vm.runInContext('selected.version',context),'B');
});
test('switching during assistant refresh cannot apply old-profile effects',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.profiles=[{id:'one',name:'One',managed:true},{id:'two',name:'Two',managed:true}];state.active='one';B={assistant:{configured:true},queue:[]};messages=[];chatThreads.one=messages;renderChrome=()=>{};api=path=>path==='assistant/runs'?Promise.resolve({id:'saved-run',profile:'one',status:'succeeded',text:'Checked',effects:[{type:'diagnose',result:{profile:'one',checks:[]}}]}):path.startsWith('assistant/thread')?Promise.resolve({profile:'one',messages:[],run:{id:'saved-run',profile:'one',status:'succeeded'}}):new Promise(resolve=>{finishBootstrap=resolve});pending=ask('Check this setup');`,context);
 for(let i=0;i<10&&vm.runInContext('typeof finishBootstrap',context)==='undefined';i++)await Promise.resolve();
 vm.runInContext(`state.active='two';profileGeneration++;B={assistant:{configured:true},queue:[]};finishBootstrap({active:'one',profiles:state.profiles,queue:[],activeJob:null,assistant:{configured:true}})`,context);
 await vm.runInContext('pending',context);
 assert.equal(vm.runInContext('state.active',context),'two');assert.equal(vm.runInContext('lastDiagnosis',context),null);
});
test('Configuration exposes completed operations after a reload',()=>{
 const {context,main}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One',version:'1.12.5',available:true,managed:true}];B={catalog:{available:true,total:2},recentJobs:[{id:'failed',profile:'one',label:'Apply reviewed changes',status:'failed'}]};renderConfiguration()`,context);
 assert.match(main.innerHTML,/Recent operations/);assert.match(main.innerHTML,/data-action="activity"/);
});
test('idle status refresh re-enables Play after the game exits',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One',running:true}];B={activeJob:null};renderChrome=()=>{runningShown=profile().running};api=async()=>({active:'one',profiles:[{id:'one',name:'One',running:false}],activeJob:null,recentJobs:[],queue:[]});`,context);
 await vm.runInContext('refreshStatus()',context);
 assert.equal(vm.runInContext('runningShown',context),false);
});
test('assistant completion never changes tabs, filters, details, or Settings, including legacy effects',async()=>{
 for(const view of ['chat','installed','discover','configuration','settings']){
  const {context}=renderer();
  vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];page=${JSON.stringify(view==='settings'?'chat':view)};settingsActive=${view==='settings'};query='My search';category='Parts';selectedCategories=['Parts Pack'];expandedMod='My mod';chatRuns.one={id:'saved-run'};
   loadConversation=async()=>{};api=async()=>({active:'one',profiles:state.profiles,assistant:{configured:true},queue:[]});
   go=revealDetail=showQueue=()=>{throw Error('Assistant changed the workspace')};
   completed={id:'saved-run',effects:[{type:'browse',query:'Waterfall'},{type:'configuration'},{type:'installed'},{type:'diagnose',result:{profile:'one',checks:[]}},{type:'detail',id:'Waterfall'},{type:'action'},{type:'queue'}]};`,context);
  await vm.runInContext('finishChatRun("one",completed,profileGeneration)',context);
  assert.equal(vm.runInContext('page',context),view==='settings'?'chat':view);
  assert.equal(vm.runInContext('settingsActive',context),view==='settings');
  assert.equal(vm.runInContext('query',context),'My search');
  assert.equal(vm.runInContext('category',context),'Parts');
  assert.equal(vm.runInContext('expandedMod',context),'My mod');
  assert.equal(vm.runInContext('lastDiagnosis.profile',context),'one');
 }
});
test('completed resolver output can reopen its persisted review',()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];openDialog=()=>{throw Error('Change progress opened an overlay')};showJob({id:'job',profile:'one',label:'Resolve change plan',status:'succeeded',result:{id:'resolved-plan'},message:'Completed'})`,context);
 assert.match(vm.runInContext('changeCardMarkup()',context),/data-review-plan="resolved-plan"/);
});
test('collapsing a mod ignores its pending detail response',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';expandedMod='mod';detailPanel=()=>({});resizeDetail=()=>{};api=()=>new Promise(resolve=>{finish=resolve});renderDetail=()=>{rendered=true};rendered=false;pending=showDetail('mod');collapseDetail();finish({id:'mod',version:'1'});`,context);
 await vm.runInContext('pending',context);
 assert.equal(vm.runInContext('expandedMod',context),null);assert.equal(vm.runInContext('selected',context),null);assert.equal(vm.runInContext('rendered',context),false);
});
test('opening another mod closes the previous one and ignores its late response',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';panels=new Set();detailPanel=id=>({id,closest:()=>({dataset:{}})});resizeDetail=(panel,open)=>{if(open)panels.add(panel.id);else panels.delete(panel.id)};api=path=>new Promise(resolve=>{if(path.includes('first?'))finishFirst=resolve;else finishSecond=resolve});renderDetail=()=>{};first=revealDetail('first');second=revealDetail('second');finishSecond({id:'second',version:'1'});`,context);
 await vm.runInContext('second',context);
 vm.runInContext(`finishFirst({id:'first',version:'1'})`,context);await vm.runInContext('first',context);
 assert.deepEqual(Array.from(vm.runInContext('panels',context)),['second']);assert.equal(vm.runInContext('selected.id',context),'second');
 await vm.runInContext(`toggleDetail('second')`,context);assert.equal(vm.runInContext('expandedMod',context),null);
});

test('thinking belongs to the requesting profile and clears after a failed response',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'},{id:'two',name:'Two'}];B={assistant:{configured:true}};messages=[];renderChrome=()=>{};api=path=>path==='assistant/runs'?new Promise((resolve,reject)=>{failRequest=reject}):Promise.reject(Error('Fixture failure'));pending=ask('Hello');`,context);
 assert.equal(vm.runInContext('thinkingInProfile()',context),true);
 vm.runInContext(`state.active='two'`,context);assert.equal(vm.runInContext('thinkingInProfile()',context),false);
 vm.runInContext(`failRequest(Error('Fixture failure'))`,context);await vm.runInContext('pending',context);
 assert.equal(vm.runInContext('chatPending',context),false);assert.equal(vm.runInContext('chatPendingProfile',context),null);
});
test('review cards remain profile-scoped and use the current request list',()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'},{id:'two',name:'Two'}];B={queue:[{id:'Waterfall',type:'install'}]};openDialog=()=>{throw Error('Queue opened an overlay')};showQueue()`,context);
 assert.match(vm.runInContext('changeCardMarkup()',context),/Waterfall/);
 vm.runInContext(`B.queue=[]`,context);assert.match(vm.runInContext('changeCardMarkup()',context),/No pending changes/);
 vm.runInContext(`state.active='two'`,context);assert.equal(vm.runInContext('changeCardMarkup()',context),'');
});

test('used and expired plan cards cannot enable Apply',()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One',managed:true,available:true,version:'1.12.5'}];B={freeBytes:1};basePlan={id:'review',profile:'one',requests:[],changes:[],output:'',downloadBytes:0}`,context);
 for(const flag of ['used','expired']){
  vm.runInContext(`showPlan({...basePlan,${flag}:true})`,context);
  assert.match(vm.runInContext('changeCardMarkup()',context),/data-apply="review" disabled/);
 }
});

test('Chat is the default page and the top picker contains only Chat, Mods, Config',()=>{
 const {context}=renderer();assert.equal(vm.runInContext('page',context),'chat');
 const html=vm.runInContext('navigationMarkup()',context);
 assert.deepEqual([...html.matchAll(/data-page="(.*?)"/g)].map(m=>m[1]),['chat','mods','configuration']);
 for(const view of ['installed','discover']){vm.runInContext(`page='${view}'`,context);assert.equal(vm.runInContext('navigationPage()',context),'mods');}
});
test('an unavailable installation can still use its Chat page',async()=>{
 const {context}=renderer();vm.runInContext(`state.active='missing';state.profiles=[{id:'missing',name:'Missing',available:false}];renderChat=()=>{chatRendered=true};unavailable=()=>{throw Error('Chat was replaced with unavailable screen')}`,context);
 await vm.runInContext('renderPage()',context);assert.equal(vm.runInContext('chatRendered',context),true);
});
test('opening manual review moves to Chat without changing the selected profile',()=>{
 const {context}=renderer();vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];B={queue:[]};page='installed';showQueue()`,context);
 assert.equal(vm.runInContext('page',context),'chat');assert.equal(vm.runInContext('state.active',context),'one');
});

test('an old hidden-chat preference cannot hide the new primary Chat page',()=>{
 const {context}=renderer({chatEnabled:false});assert.equal(vm.runInContext('state.chatEnabled',context),true);assert.equal(vm.runInContext('page',context),'chat');
});
test('Mods returns to its last Installed or Browse view',async()=>{
 const {context}=renderer();vm.runInContext(`renderPage=async()=>{};modsView='discover'`,context);
 await vm.runInContext(`go('mods')`,context);assert.equal(vm.runInContext('page',context),'discover');
 await vm.runInContext(`(async()=>{await go('installed');await go('chat');await go('mods')})()`,context);assert.equal(vm.runInContext('page',context),'installed');
});

test('a failed initial connection shows recovery instead of a hidden Chat page',()=>{
 const {context,main}=renderer();vm.runInContext(`showConnectionError(Error('Fixture unavailable'))`,context);
 assert.equal(main.dataset.view,'connection-error');assert.match(main.innerHTML,/Manager unavailable/);assert.match(main.innerHTML,/Reconnect/);
});

test('hidden sidebar preference persists independently of the mobile overlay',()=>{
 const {context}=renderer({theme:'light',sidebarCollapsed:true});
 vm.runInContext(`
  mobile=false;classes=new Set();attributes={};
  app={classList:{toggle(name,force){const next=force===undefined?!classes.has(name):force;if(next)classes.add(name);else classes.delete(name);return next;},contains:name=>classes.has(name),remove:name=>classes.delete(name)}};
  scrim={hidden:true};sidebar={inert:false};button={setAttribute:(name,value)=>{attributes[name]=value}};
  $=selector=>selector==='#app'?app:selector==='#profile-sidebar'?sidebar:scrim;
  document.querySelectorAll=()=>[button];window={matchMedia:()=>({matches:mobile})};
  localStorage.setItem=(key,value)=>{saved=JSON.parse(value)};
  finishProfileDrag=()=>{};profileDropCleanup=null;closeProfileMenu=()=>{};positionSelections=()=>{};
  syncSidebar();
 `,context);
 assert.equal(vm.runInContext('classes.has("sidebar-collapsed")',context),true);
 assert.equal(vm.runInContext('sidebar.inert',context),true);
 assert.equal(vm.runInContext('attributes["aria-expanded"]',context),'false');
 assert.equal(vm.runInContext('attributes["aria-label"]',context),'Expand sidebar');
 vm.runInContext('toggleSidebar()',context);
 assert.equal(vm.runInContext('state.sidebarCollapsed',context),false);
 assert.equal(vm.runInContext('sidebar.inert',context),false);
 assert.equal(vm.runInContext('saved.sidebarCollapsed',context),false);
 assert.equal(vm.runInContext('saved.theme',context),'light');
 vm.runInContext('mobile=true;toggleSidebar()',context);
 assert.equal(vm.runInContext('classes.has("sidebar-open")',context),true);
 assert.equal(vm.runInContext('state.sidebarCollapsed',context),false);
 assert.equal(vm.runInContext('scrim.hidden',context),false);
 vm.runInContext('toggleSidebar()',context);
 assert.equal(vm.runInContext('classes.has("sidebar-open")',context),false);
 assert.equal(vm.runInContext('scrim.hidden',context),true);
 assert.equal(vm.runInContext('sidebar.inert',context),true);
});

test('permission cards show a concrete single approval instead of the old resolve/apply steps',()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];actionFixture={id:'run-one',profile:'one',origin:'chat',status:'awaiting_approval',requests:[{id:'Waterfall',name:'Waterfall',type:'install'}],changes:[{id:'Waterfall',name:'<Waterfall>',type:'install',version:'1',requested:true},{id:'ModuleManager',name:'ModuleManager',type:'install',version:'4',requested:false}],downloadBytes:2048}`,context);
 const html=vm.runInContext('permissionCard(actionFixture)',context);
 assert.match(html,/Allow once/);assert.match(html,/Decline/);assert.match(html,/Required dependency/);assert.match(html,/&lt;Waterfall&gt;/);
 assert.doesNotMatch(html,/Resolve plan|Apply changes|<Waterfall>/);
 vm.runInContext(`actionFixture.status='completed';actionFixture.verified=true`,context);
 const done=vm.runInContext('permissionCard(actionFixture)',context);assert.match(done,/verified/i);assert.doesNotMatch(done,/data-mod-decision="allow"/);
});
test('manual and chat installs show real progress without claiming a total ETA',()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';fixture={id:'progress',profile:'one',origin:'manual',status:'applying',created:new Date().toISOString(),requests:[{id:'Waterfall',name:'Waterfall',type:'install'}],progress:{phase:'download',label:'Downloading mods',percent:42,detail:'20 MiB/sec - 500 MiB left'}};profileActions.one=[fixture]`,context);
 const manual=vm.runInContext(`modActionMarkup('Waterfall')`,context);
 assert.match(manual,/aria-valuenow="42"/);assert.match(manual,/CKAN 42%/);assert.match(manual,/500 MiB left/);assert.match(manual,/>Stop</);
 assert.match(vm.runInContext('permissionCard(fixture)',context),/aria-valuenow="42"/);
 vm.runInContext(`fixture.progress={phase:'verify',label:'Verifying installed files',percent:null}`,context);
 const verify=vm.runInContext('permissionCard(fixture)',context);
 assert.match(verify,/is-indeterminate/);assert.match(verify,/Verifying installed files/);assert.doesNotMatch(verify,/aria-valuenow/);
});
test('custom localhost connection can omit a key while hosted endpoints require one',()=>{
 const {context}=renderer();context.URL=URL;
 vm.runInContext(`B={assistant:{providers:[],connections:{}}};fields={'#ai-provider':{value:'custom'},'#ai-key':{},'#ai-base-url':{value:'http://localhost:11434/v1'},'#ai-base-field':{}};$=s=>fields[s];updateConnectionProvider(false)`,context);
 assert.equal(vm.runInContext(`fields['#ai-key'].required`,context),false);
 vm.runInContext(`fields['#ai-base-url'].value='https://hosted.example/v1';updateConnectionProvider(false)`,context);
 assert.equal(vm.runInContext(`fields['#ai-key'].required`,context),true);
});
test('Grok subscription hides API key entry and does not navigate when connection completes',async()=>{
 const {context}=renderer();context.URL=URL;
 vm.runInContext(`B={assistant:{providers:[],connections:{},grok:{status:'disconnected'}}};fields={'#ai-provider':{value:'grok-subscription'},'#ai-key':{},'#ai-key-field':{},'#ai-key-note':{},'#ai-base-url':{},'#ai-base-field':{},'#ai-save-status':{}};$=s=>fields[s];updateConnectionProvider(false)`,context);
 assert.equal(vm.runInContext(`fields['#ai-key'].disabled`,context),true);
 assert.equal(vm.runInContext(`fields['#ai-key'].required`,context),false);
 assert.equal(vm.runInContext(`fields['#ai-key-field'].hidden`,context),true);
 vm.runInContext(`modalKind='ai-connection';page='chat';fields['#grok-connection']={};api=async route=>route==='assistant/grok'?{status:'connected',available:true,models:['grok-4.6']}:{configured:true,grok:{status:'connected'}}`,context);
 await vm.runInContext('pollGrokConnection()',context);
 assert.equal(vm.runInContext('page',context),'chat');
 assert.equal(vm.runInContext('B.assistant.configured',context),true);
 assert.match(vm.runInContext(`fields['#grok-connection'].innerHTML`,context),/Disconnect/);
});
test('a late Grok status response cannot overwrite another Settings section',async()=>{
 const {context}=renderer();context.URL=URL;
 vm.runInContext(`B={assistant:{grok:{status:'disconnected'}}};modalKind='ai-connection';fields={'#ai-provider':{value:'grok-subscription'},'#grok-connection':{innerHTML:'initial'}};$=s=>fields[s];api=()=>new Promise(resolve=>{finishGrok=resolve});pendingGrok=pollGrokConnection();modalKind='settings';finishGrok({status:'connected'})`,context);
 await vm.runInContext('pendingGrok',context);
 assert.equal(vm.runInContext(`fields['#grok-connection'].innerHTML`,context),'initial');
 assert.equal(vm.runInContext('B.assistant.grok.status',context),'disconnected');
});
test('Grok expiry hides the dead callback link and offers a fresh connection',()=>{
 const {context}=renderer();context.URL=URL;
 vm.runInContext(`fields={'#ai-provider':{value:'grok-subscription'},'#grok-connection':{}};$=s=>fields[s];paintGrokConnection({status:'waiting',expiresAt:1,authUrl:'https://auth.x.ai/oauth2/authorize?state=old',available:true})`,context);
 const html=vm.runInContext(`fields['#grok-connection'].innerHTML`,context);
 assert.match(html,/sign-in expired/);assert.match(html,/Connect Grok/);assert.doesNotMatch(html,/state=old/);assert.doesNotMatch(html,/grok-cancel/);
});
test('direct Install sends one typed action and leaves the manual queue untouched',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One',managed:true,available:true}];page='discover';B={queue:[{id:'Old',type:'install'}],inventory:{managed:[]}};calls=[];api=async (route,data)=>{calls.push({route,data});return {id:'manual-action',profile:'one',origin:'manual',status:'resolving',requests:[{id:'Waterfall',type:'install'}]}};refreshModActionSlots=()=>{};`,context);
 await vm.runInContext(`addInstall('Waterfall','1.0')`,context);
 assert.equal(vm.runInContext('calls.length',context),1);assert.equal(vm.runInContext('calls[0].route',context),'mod-action');
 assert.equal(vm.runInContext('calls[0].data.version',context),'1.0');assert.equal(vm.runInContext('B.queue[0].id',context),'Old');
 assert.equal(vm.runInContext('page',context),'discover');
});
test('permission changes stay bound to their originating profile',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'},{id:'two',name:'Two'}];api=()=>new Promise(resolve=>{finishPermission=resolve});pending=savePermissionMode('full');state.active='two';finishPermission({mode:'full',revision:1});`,context);
 await vm.runInContext('pending',context);
 assert.equal(vm.runInContext('permissionFor("one").mode',context),'full');assert.equal(vm.runInContext('permissionFor("two").mode',context),'ask');
});

test('an older action snapshot cannot erase a newly accepted install',()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';oldActionRevision=actionRevision('one');acceptModAction({id:'new',profile:'one',origin:'manual',status:'resolving',requests:[]});staleAccepted=acceptActionSnapshot({profile:'one',permission:{mode:'ask',revision:0},actions:[]},oldActionRevision)`,context);
 assert.equal(vm.runInContext('staleAccepted',context),false);assert.equal(vm.runInContext('actionsFor()[0].id',context),'new');
});
test('retry after a lost install response reuses its request ID and refreshes an already completed result',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One',managed:true}];page='discover';B={queue:[],inventory:{managed:[]}};requests=[];attempts=0;refreshModActionSlots=()=>{};api=async (route,data)=>{if(route==='mod-action'){requests.push(data);if(++attempts===1)throw Error('Connection lost');return {id:'done',profile:'one',origin:'manual',status:'completed',requests:[{id:'Waterfall',type:'install'}]};}return {active:'one',profiles:state.profiles,queue:[],inventory:{managed:[{id:'Waterfall'}]},activeJob:null};}`,context);
 await assert.rejects(vm.runInContext(`addInstall('Waterfall','1')`,context));
 await vm.runInContext(`addInstall('Waterfall','1')`,context);
 assert.equal(vm.runInContext('requests[0].requestId===requests[1].requestId',context),true);
 assert.equal(vm.runInContext('B.inventory.managed[0]?.id',context),'Waterfall');
});

test('a reload that first sees an already finished action clears stale global busy state',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';state.profiles=[{id:'one',name:'One'}];page='discover';doneAction={id:'done',profile:'one',origin:'manual',status:'completed',job:'finished-job',requests:[]};profileActions.one=[doneAction];B={activeJob:'finished-job',recentJobs:[{id:'finished-job',chatAction:'done'}],inventory:{managed:[]}};busy=true;refreshModActionSlots=()=>{};api=async route=>route.startsWith('mod-actions?')?{profile:'one',actions:[doneAction],permission:{mode:'ask',revision:0}}:{active:'one',profiles:state.profiles,activeJob:null,inventory:{managed:[{id:'Waterfall'}]}}`,context);
 await vm.runInContext(`pollModActions('one')`,context);
 assert.equal(vm.runInContext('busy',context),false);assert.equal(vm.runInContext('B.activeJob',context),null);assert.equal(vm.runInContext('B.inventory.managed[0]?.id',context),'Waterfall');
});

test('installed game versions distinguish cached copies from detected sources and offer scoped deletion',async()=>{
 const {context}=renderer();
 vm.runInContext(`api=async()=>({detectedCount:1,versions:[{version:'1.12.5',ready:false,cached:true,incomplete:true,logicalBytes:1234,profiles:[{name:'Exploration',archived:false}]},{version:'1.11.2',ready:false,detected:true,source:'Steam'}]});openSettingsContent=(title,subtitle,body,footer,kind)=>{modalKind=kind;markup=title+body};`,context);
 await vm.runInContext('gameSettings()',context);
 const html=vm.runInContext('markup',context);
 assert.match(html,/Installed game versions/);assert.match(html,/Incomplete cached copy/);assert.match(html,/Exploration/);assert.match(html,/data-delete-version="1.12.5"/);assert.doesNotMatch(html,/data-delete-version="1.11.2"/);assert.match(html,/share storage/i);
});

test('Settings replaces only workspace content and keeps the profile sidebar available',()=>{
 const {context}=renderer();
 vm.runInContext(`nodes={};$=selector=>nodes[selector]||(nodes[selector]={hidden:selector==='#settings-page',inert:false,innerHTML:'',dataset:{},focus(){this.focused=true;},setAttribute(){}});document.body={classList:{toggle(){}}};window={};B={assistant:{configured:false},ckan:{available:true},freeBytes:100,queue:[]};`,context);
 vm.runInContext('settings()',context);
 assert.equal(vm.runInContext(`nodes['#app'].hidden`,context),false);
 assert.equal(vm.runInContext(`nodes['#app'].inert`,context),false);
 assert.equal(vm.runInContext(`nodes['#settings-page'].hidden`,context),false);
 assert.equal(vm.runInContext(`nodes['#overlay'].hidden`,context),true);
 assert.match(vm.runInContext(`nodes['#settings-content'].innerHTML`,context),/Appearance/);
 vm.runInContext('closeSettings()',context);
 assert.equal(vm.runInContext(`nodes['#app'].hidden`,context),false);
 assert.equal(vm.runInContext(`nodes['#settings-page'].hidden`,context),true);
});
test('native Settings stays in the existing workspace without posting a new-window request',()=>{
 const {context}=renderer();
 vm.runInContext(`nodes={};$=selector=>nodes[selector]||(nodes[selector]={hidden:selector==='#settings-page',inert:false,innerHTML:'',dataset:{},focus(){},setAttribute(){}});document.body={classList:{toggle(){}}};window={webkit:{messageHandlers:{kerbal:{postMessage:()=>{throw Error('Unexpected window request')}}}}};B={assistant:{configured:false},ckan:{available:true},freeBytes:100,queue:[]};page='discover'`,context);
 vm.runInContext('settings()',context);
 assert.equal(vm.runInContext('settingsActive',context),true);
 assert.equal(vm.runInContext('page',context),'discover');
 vm.runInContext('closeSettings()',context);
 assert.equal(vm.runInContext('navigationPage()',context),'mods');
});
test('leaving Settings ignores a pending game-version response',async()=>{
 const {context}=renderer();
 vm.runInContext(`nodes={};$=selector=>nodes[selector]||(nodes[selector]={hidden:selector==='#settings-page',inert:false,innerHTML:'',dataset:{},focus(){},setAttribute(){}});document.body={classList:{toggle(){}}};window={};api=()=>new Promise(resolve=>finishVersions=resolve);pendingSettings=gameSettings();closeSettings();finishVersions({versions:[],detectedCount:0})`,context);
 await vm.runInContext('pendingSettings',context);
 assert.equal(vm.runInContext(`nodes['#settings-page'].hidden`,context),true);
});

test('AI connection saves through its page footer instead of requiring an overlay button',async()=>{
 const {context}=renderer();
 vm.runInContext(`input={value:'fixture-key'},submit={disabled:false,isConnected:true},status={textContent:''};FormData=class{get(key){return {provider:'openrouter',model:'fixture/model',key:'fixture-key'}[key]}};$=selector=>selector==='#ai-key'?input:selector==='#ai-save-status'?status:null;form={isConnected:false,id:'connection-form'};document.querySelector=selector=>selector==='button[form="connection-form"][type="submit"]'?submit:null;B={assistant:{}};api=async(route,data)=>{savedPayload=data;return {configured:true}};renderChat=()=>{};`,context);
 await vm.runInContext('saveConnection(form)',context);
 assert.equal(vm.runInContext('input.value',context),'');
 assert.equal(vm.runInContext('savedPayload.model',context),'fixture/model');
 assert.equal(vm.runInContext('submit.disabled',context),false);
});

test('an older version-list response cannot replace a newly opened settings section',async()=>{
 const {context}=renderer();
 vm.runInContext(`nodes={};$=selector=>nodes[selector]||(nodes[selector]={hidden:selector==='#settings-page',inert:false,innerHTML:'',dataset:{},focus(){},setAttribute(){}});document.body={classList:{toggle(){}}};window={};replies=[];api=()=>new Promise(resolve=>replies.push(resolve));oldVersionPage=gameSettings();openSettingsContent('Settings','','');newVersionPage=gameSettings();replies[1]({versions:[{version:'1.12.5',ready:true,profiles:[]}],detectedCount:0})`,context);
 await vm.runInContext('newVersionPage',context);
 vm.runInContext(`replies[0]({versions:[{version:'1.11.2',ready:true,profiles:[]}],detectedCount:0})`,context);
 await vm.runInContext('oldVersionPage',context);
 const html=vm.runInContext(`nodes['#settings-content'].innerHTML`,context);
 assert.match(html,/1.12.5/);assert.doesNotMatch(html,/1.11.2/);
});

test('repeated chat mod cards use separate inline panels and the shared install action',()=>{
 const {context}=renderer();
 vm.runInContext(`B={inventory:{managed:[]},queue:[]};cardMod={id:'Waterfall',name:'Waterfall',description:'Plumes',version:'0.11',compatible:true};`,context);
 const first=vm.runInContext(`catalogCard(cardMod,'one.message1')`,context),second=vm.runInContext(`catalogCard(cardMod,'one.message2')`,context);
 const panel=html=>html.match(/aria-controls="([^"]+)"/)[1];
 assert.notEqual(panel(first),panel(second));
 assert.match(first,/data-install="Waterfall" data-release="0.11"/);
 assert.match(first,/data-detail-panel="chat-mod-detail-one.message1-Waterfall"/);
 assert.doesNotMatch(first,/data-page=/);
});

test('mods without publisher images use distinct named icons instead of generic boxes',()=>{
 const {context}=renderer();
 vm.runInContext(`B={inventory:{managed:[]},queue:[]};`,context);
 assert.equal(vm.runInContext(`modInitials({id:'APPLE',name:'Approved Popular Pre-Launch Experiment'})`,context),'APPLE');
 assert.equal(vm.runInContext(`modInitials({id:'SkyhawkScienceSystem',name:'Skyhawk Science System'})`,context),'SS');
 const card=vm.runInContext(`catalogCard({id:'SkyhawkScienceSystem',name:'Skyhawk Science System',version:'1'})`,context);
 assert.match(card,/class="mod-initials/);assert.match(card,/>SS<\/span>/);assert.match(card,/Publisher image unavailable/);
});

test('idle workspace discovers MCP proposals and presents the normal permission card',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';B={activeJob:null};pending=null;setTimeout=fn=>{pending=fn;return 1};
 fixture={id:'external-one',run:'external-one',profile:'one',origin:'mcp',status:'awaiting_approval',requests:[{id:'Waterfall',type:'install'}],changes:[]};
 api=async()=>({profile:'one',permission:{mode:'full',revision:3},actions:[fixture]});refreshModActionSlots=()=>{};
 acceptActionSnapshot({profile:'one',permission:{mode:'full',revision:3},actions:[]})`,context);
 assert.equal(vm.runInContext('typeof pending',context),'function');
 await vm.runInContext('pending()',context);
 const html=vm.runInContext('orphanActionCards([])',context);
 assert.match(html,/External agent/);assert.match(html,/Allow once/);assert.match(html,/Waterfall/);
});

test('an unchanged idle action poll leaves the focused workspace mounted',async()=>{
 const {context}=renderer();
 vm.runInContext(`state.active='one';B={activeJob:null};busy=false;redraws=0;renderChrome=()=>{redraws++};refreshModActionSlots=()=>{};
 profileActions.one=[];profilePermissions.one={mode:'ask',revision:0};
 api=async()=>({profile:'one',permission:{mode:'ask',revision:0},actions:[]})`,context);
 await vm.runInContext('pollModActions("one")',context);
 assert.equal(vm.runInContext('redraws',context),0);
});
