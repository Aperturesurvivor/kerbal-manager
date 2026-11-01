const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
const {render}=require('../web/markdown.js');

test('activity updates and new answers preserve a conversation scrolled away from the bottom',()=>{
 const node=()=>({hidden:false,dataset:{},style:{setProperty(){},removeProperty(){}},setAttribute(){},toggleAttribute(){}});
 const elements={},label={textContent:''};let writes=0,html='';
 const log={...node(),scrollTop:0,scrollHeight:2000,querySelector:selector=>selector==='.assistant-thinking>span'?label:null,querySelectorAll:()=>[]};
 Object.defineProperty(log,'innerHTML',{get:()=>html,set:value=>{writes++;html=value;}});
 elements['#chat-messages']=log;elements['#chat-input']={...node(),value:''};
 const context=vm.createContext({busy:false,page:'chat',state:{active:'one',chatEnabled:true},messages:[{role:'user',text:'Question'}],chatRuns:{one:{activity:'Thinking…'}},chatSizes:{},chatDrafts:{},chatOlderCounts:{},B:{assistant:{configured:true}},renderedChatThread:null,renderedChatCount:0,renderedChatMode:null,renderedChatThinking:false,renderedChangeCard:'',renderedChatEnabled:true,renderedChatSignature:'',chatFollowLatest:true,thinkingInProfile:()=>true,changeCardMarkup:()=>'',syncPermissionPicker:()=>{},actionsFor:()=>[],orphanActionCards:()=>'',conversationActionCards:()=>'',profile:()=>({name:'One'}),icon:()=>'',esc:value=>String(value),ChatMarkdown:{render},document:{activeElement:null},$:selector=>elements[selector]||(elements[selector]=node()),updateDrawerBounds(){}});
 const source=readFileSync(require.resolve('../web/workspace.js'),'utf8');
 vm.runInContext(source.slice(source.indexOf('function chatMessage('),source.indexOf('function showConversation(')),context);
 vm.runInContext('renderChat();chatFollowLatest=false',context);
 log.scrollTop=100;const before=writes;
 vm.runInContext(`chatRuns.one.activity='Searching the catalog…';renderChat()`,context);
 assert.equal(log.scrollTop,100);
 assert.equal(writes,before);
 assert.equal(label.textContent,'Searching the catalog…');
 vm.runInContext(`messages.push({role:'assistant',text:'An answer'});renderChat()`,context);
 assert.equal(log.scrollTop,100);
 assert.match(log.innerHTML,/An answer/);
 vm.runInContext(`messages.splice(0,1);messages.push({role:'assistant',text:'Latest window answer'});renderChat()`,context);
 assert.match(log.innerHTML,/Latest window answer/);
 assert.equal(log.scrollTop,100);
});
