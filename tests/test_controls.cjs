const {test}=require('node:test');
const assert=require('node:assert/strict');
const {choiceIndex}=require('../web/controls.js');
const {readFileSync}=require('node:fs');
const vm=require('node:vm');

test('theme changes work without requiring a sidebar appearance control',()=>{
 const source=readFileSync(require.resolve('../web/workspace.js'),'utf8');
 const start=source.indexOf('function paintTheme('),end=source.indexOf('\nfunction ',start+1);
 const context=vm.createContext({state:{theme:'light'},document:{documentElement:{dataset:{}}},$:()=>{throw Error('Sidebar theme control is absent')}});
 vm.runInContext(source.slice(start,end),context);vm.runInContext('paintTheme()',context);
 assert.equal(vm.runInContext('document.documentElement.dataset.theme',context),'light');
});

test('custom option navigation skips disabled choices and wraps',()=>{
 const options=[{label:'Popular 100'},{label:'Unavailable',disabled:true},{label:'All mods'}];
 assert.equal(choiceIndex(options,0,'ArrowDown'),2);
 assert.equal(choiceIndex(options,2,'ArrowDown'),0);
 assert.equal(choiceIndex(options,0,'ArrowUp'),2);
 assert.equal(choiceIndex(options,2,'Home'),0);
 assert.equal(choiceIndex(options,0,'End'),2);
 assert.equal(choiceIndex([{label:'Disabled',disabled:true}],0,'ArrowDown'),-1);
});
test('typeahead selects matching available options without changing unrelated selection',()=>{
 const options=[{label:'All mods'},{label:'Parts'},{label:'Popular 100'},{label:'Visuals',disabled:true}];
 assert.equal(choiceIndex(options,0,'type','pop'),2);
 assert.equal(choiceIndex(options,0,'type','VIS'),0);
 assert.equal(choiceIndex(options,2,'type','all'),0);
});
