const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
function motion(reduced=false){
 const source=readFileSync(require.resolve('../web/workspace.js'),'utf8');
 const start=source.indexOf('const selectionMemory'),end=source.indexOf('function positionSelections',start);
 assert.ok(start>=0,'selection memory is available for replaced pickers');
 const context=vm.createContext({window:{matchMedia:()=>({matches:reduced})}});
 vm.runInContext(source.slice(start,end),context);return context;
}
function track(selection,x,width=82,frameWidth=200){
 const writes=[],style=new Proxy({}, {set(obj,key,value){writes.push([key,value]);obj[key]=value;return true;}});
 const highlight={hidden:true,style,dataset:{},classList:{add(){},remove(){}},getBoundingClientRect:()=>({left:10+x,top:23,width,height:34}),offsetHeight:34};
 const selected={dataset:{page:selection},textContent:selection,getBoundingClientRect:()=>({left:10+x,top:23,width,height:34})};
 const element={dataset:{motionKey:'mods-view'},clientLeft:0,clientTop:0,scrollLeft:0,scrollTop:0,getBoundingClientRect:()=>({left:10,top:20,width:frameWidth}),querySelector:s=>s==='.selection-highlight'?highlight:selected};
 return {element,highlight,writes};
}
test('a replacement picker starts at the prior visible pill position and slides to the new selection',()=>{
 const context=motion(),before=track('installed',3),after=track('discover',90);
 context.before=before.element;context.after=after.element;context.root={querySelectorAll:()=>[before.element]};
 vm.runInContext('positionSelectionHighlight(before);rememberSelectionPositions(root);positionSelectionHighlight(after)',context);
 assert.deepEqual(after.writes.filter(([key])=>key==='transform').map(([,value])=>value),['translate(3px, 3px)','translate(90px, 3px)']);
});
test('layout notifications for an unchanged target do not interrupt the active transition',()=>{
 const context=motion(),current=track('installed',3);context.current=current.element;
 vm.runInContext('positionSelectionHighlight(current)',context);current.writes.length=0;
 vm.runInContext('positionSelectionHighlight(current,false)',context);assert.equal(current.writes.length,0);
});
test('reduced motion and changed picker width place the highlight immediately',()=>{
 for(const reduced of [false,true]){
  const context=motion(reduced),before=track('installed',3),after=track('discover',90,82,reduced?200:260);
  context.before=before.element;context.after=after.element;context.root={querySelectorAll:()=>[before.element]};
  vm.runInContext('positionSelectionHighlight(before);rememberSelectionPositions(root);positionSelectionHighlight(after)',context);
  assert.deepEqual(after.writes.filter(([key])=>key==='transform').map(([,value])=>value),['translate(90px, 3px)']);
 }
});
test('scrolling option lists keep the shared highlight aligned in content coordinates',()=>{
 const context=motion(),current=track('option',3);current.element.scrollTop=120;context.current=current.element;
 vm.runInContext('positionSelectionHighlight(current)',context);
 assert.equal(current.highlight.style.transform,'translate(3px, 123px)');
});
