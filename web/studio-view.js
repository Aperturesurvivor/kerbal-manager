import * as THREE from './vendor/three/three.module.js';
import {OrbitControls} from './vendor/three/OrbitControls.js';
import {TransformControls} from './vendor/three/TransformControls.js';
import {toView,fromView,quaternionToView} from './studio-math.js';

function typed(encoded,Type){const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));return new Type(bytes.buffer);}

export class StudioView{
 constructor(element,{api,profile,onSelect,onTransform,onProgress}){
  Object.assign(this,{element,api,profile,onSelect,onTransform,onProgress});this.parts={};this.objects=new Map();this.templates=new Map();this.resources=new Set();this.alive=true;this.sequence=0;
  this.renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'});this.renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));this.renderer.setSize(100,100);this.renderer.outputColorSpace=THREE.SRGBColorSpace;element.append(this.renderer.domElement);
  this.scene=new THREE.Scene();this.camera=new THREE.PerspectiveCamera(38,1,.01,20000);this.camera.position.set(12,10,18);
  this.controls=new OrbitControls(this.camera,this.renderer.domElement);this.controls.enableDamping=false;this.controls.addEventListener('change',()=>this.render());
  this.scene.add(new THREE.HemisphereLight(0xffffff,0x8b8b8b,2.3));const key=new THREE.DirectionalLight(0xffffff,3);key.position.set(8,15,10);this.scene.add(key);const fill=new THREE.DirectionalLight(0xc4d2e0,1.2);fill.position.set(-10,2,-10);this.scene.add(fill);
  this.grid=new THREE.GridHelper(200,100,0x454545,0x222222);this.grid.material.transparent=true;this.grid.material.opacity=.45;this.scene.add(this.grid);
  this.content=new THREE.Group();this.scene.add(this.content);this.markers=new THREE.Group();this.scene.add(this.markers);
  this.transform=new TransformControls(this.camera,this.renderer.domElement);this.transform.setSize(.75);this.transform.setSpace('world');this.scene.add(this.transform.getHelper());this.tool='inspect';
  this.transform.addEventListener('change',()=>this.render());this.transform.addEventListener('dragging-changed',e=>{this.controls.enabled=!e.value;this.dragging=e.value;});
  this.transform.addEventListener('mouseUp',()=>{const object=this.transform.object;if(object)this.onTransform?.(object.userData.instance,fromView(object.position.toArray()),quaternionToView(object.quaternion.toArray()));});
  this.pointerDown=e=>{this.start=[e.clientX,e.clientY]};this.pointerUp=e=>{if(!this.start||this.dragging||this.transform.axis||Math.hypot(e.clientX-this.start[0],e.clientY-this.start[1])>5)return;const r=this.renderer.domElement.getBoundingClientRect();const mouse=new THREE.Vector2((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);const ray=new THREE.Raycaster();ray.setFromCamera(mouse,this.camera);const hit=ray.intersectObjects(this.content.children,true).find(h=>{let o=h.object;while(o&&!o.userData.instance)o=o.parent;return !!o?.userData.instance;});if(hit){let o=hit.object;while(o&&!o.userData.instance)o=o.parent;this.select(o.userData.instance);this.onSelect?.(o.userData.instance);}};
  this.renderer.domElement.addEventListener('pointerdown',this.pointerDown);this.renderer.domElement.addEventListener('pointerup',this.pointerUp);
  this.resize=new ResizeObserver(()=>{const {width,height}=element.getBoundingClientRect();if(width<1||height<1)return;this.camera.aspect=width/height;this.camera.updateProjectionMatrix();this.renderer.setSize(width,height);this.render()});this.resize.observe(element);
  this.themeObserver=new MutationObserver(()=>this.paintTheme());this.themeObserver.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});this.paintTheme();
 }
 own(resource){this.resources.add(resource);return resource;}
 paintTheme(){const light=document.documentElement.dataset.theme==='light';this.grid.material.color?.set(light?0x999999:0x555555);this.render();}
 render(){if(this.alive){this.outline?.update();this.renderer.render(this.scene,this.camera);}}
 material(data,scene){
  const color=data?.colors?._Color||[1,1,1,1],shader=data?.shader||'';
  const material=this.own(new THREE.MeshStandardMaterial({color:new THREE.Color(Math.max(0,color[0]),Math.max(0,color[1]),Math.max(0,color[2])),metalness:.12,roughness:.67,side:THREE.DoubleSide}));
  if(/Cutoff|legacy\/[89]$/.test(shader))material.alphaTest=.45;
  if(/Translucent/.test(shader)){material.transparent=true;material.opacity=color[3]??1;material.depthWrite=false;}
  const property=data?.textures?._MainTex,source=property?scene.textures[property.index]:null;
  if(source?.asset){const url='./api/studio/texture?'+new URLSearchParams({profile:this.profile.id,asset:source.asset});const map=this.own(new THREE.TextureLoader().load(url,()=>this.render(),undefined,()=>{material.color.set(0x888888);this.render()}));map.colorSpace=THREE.SRGBColorSpace;map.flipY=source.format!=='.dds';map.wrapS=map.wrapT=THREE.RepeatWrapping;map.repeat.fromArray(property.scale||[1,1]);map.offset.fromArray(property.offset||[0,0]);material.map=map;}
  return material;
 }
 makeNode(node,materials){
  const group=new THREE.Group();group.name=node.name;group.position.fromArray(toView(node.position));group.quaternion.fromArray(quaternionToView(node.rotation));group.scale.fromArray(node.scale);
  if(node.mesh?.positions){const data=node.mesh,geometry=this.own(new THREE.BufferGeometry());const positions=typed(data.positions,Float32Array);for(let k=2;k<positions.length;k+=3)positions[k]*=-1;geometry.setAttribute('position',new THREE.BufferAttribute(positions,3));
   if(data.normals){const normals=typed(data.normals,Float32Array);for(let k=2;k<normals.length;k+=3)normals[k]*=-1;geometry.setAttribute('normal',new THREE.BufferAttribute(normals,3));}
   if(data.uv)geometry.setAttribute('uv',new THREE.BufferAttribute(typed(data.uv,Float32Array),2));
   const groups=data.groups.map(encoded=>typed(encoded,Uint32Array)),length=groups.reduce((n,g)=>n+g.length,0),indices=new Uint32Array(length);let offset=0;
   groups.forEach((values,k)=>{for(let n=0;n<values.length;n+=3){indices[offset+n]=values[n];indices[offset+n+1]=values[n+2];indices[offset+n+2]=values[n+1];}geometry.addGroup(offset,values.length,k);offset+=values.length;});geometry.setIndex(new THREE.BufferAttribute(indices,1));if(!data.normals)geometry.computeVertexNormals();
   const fallback=()=>this.own(new THREE.MeshStandardMaterial({color:0xb6b6b6,metalness:.1,roughness:.7,side:THREE.DoubleSide}));const assigned=node.materials.map(k=>materials[k]||fallback());group.add(new THREE.Mesh(geometry,assigned.length?assigned:[fallback()]));
  }
  for(const child of node.children)group.add(this.makeNode(child,materials));return group;
 }
 async template(part){
  if(!this.templates.has(part))this.templates.set(part,(async()=>{const data=await this.api('studio/model?'+new URLSearchParams({profile:this.profile.id,part}));if(!this.alive)return null;const root=new THREE.Group();for(const scene of data.scenes){const materials=scene.materials.map(m=>this.material(m,scene));const transform=new THREE.Group();transform.position.fromArray(toView(scene.transform.position));const e=scene.transform.rotation.map(v=>v*Math.PI/180);transform.quaternion.fromArray(quaternionToView(new THREE.Quaternion().setFromEuler(new THREE.Euler(...e,'ZXY')).toArray()));transform.scale.fromArray(scene.transform.scale);transform.add(this.makeNode(scene.root,materials));root.add(transform);}root.userData.issues=data.issues;return root;})().catch(error=>{this.onProgress?.(error.message);return null}));return this.templates.get(part);
 }
 placeholder(name){const root=new THREE.Group();const geometry=this.own(new THREE.BoxGeometry(.6,.6,.6));const material=this.own(new THREE.MeshBasicMaterial({color:0x808080,wireframe:true}));root.add(new THREE.Mesh(geometry,material));const canvas=document.createElement('canvas');canvas.width=512;canvas.height=80;const ctx=canvas.getContext('2d');ctx.fillStyle='#111e';ctx.fillRect(0,0,512,80);ctx.fillStyle='#eee';ctx.font='22px monospace';ctx.textAlign='center';ctx.fillText('UNAVAILABLE / '+name.slice(0,27),256,47);const texture=this.own(new THREE.CanvasTexture(canvas)),sprite=new THREE.Sprite(this.own(new THREE.SpriteMaterial({map:texture,depthTest:false})));sprite.scale.set(3,.47,1);sprite.position.y=.7;root.add(sprite);return root;}
 async setScene(craft,parts,frame=false){
  const seq=++this.sequence;this.parts=parts;this.craft=craft;this.transform.detach();this.content.clear();this.objects.clear();this.clearSelection();let done=0;
  const unique=[...new Set(craft.instances.map(p=>p.part))],pending=[...unique];const workers=Array.from({length:Math.min(3,pending.length)},async()=>{while(pending.length){const part=pending.shift();if(parts[part])await this.template(part);if(seq!==this.sequence||!this.alive)return;this.onProgress?.('Loading models '+(++done)+' / '+unique.length)}});await Promise.all(workers);
  if(seq!==this.sequence||!this.alive)return;
  for(const instance of craft.instances){const template=parts[instance.part]?await this.templates.get(instance.part):null;const object=new THREE.Group();object.userData.instance=instance.id;object.add(template?.children.length?template.clone(true):this.placeholder(instance.part));object.position.fromArray(toView(instance.position));object.quaternion.fromArray(quaternionToView(instance.rotation));object.scale.fromArray(instance.mirror);this.content.add(object);this.objects.set(instance.id,object);}
  this.content.updateMatrixWorld(true);const bounds=new THREE.Box3().setFromObject(this.content);this.grid.position.y=bounds.isEmpty()?0:bounds.min.y-.02;if(frame)this.frameSelection(true);this.render();this.onProgress?.(craft.instances.length?craft.instances.length+' parts / draft saved':'Choose a root part to start building');
 }
 clearSelection(){this.transform.detach();if(this.outline){this.scene.remove(this.outline);this.outline.geometry.dispose();this.outline.material.dispose();this.outline=null;}this.markers.clear();}
 select(id){this.clearSelection();this.selected=id;const object=this.objects.get(id);if(!object)return;this.outline=new THREE.BoxHelper(object,0xeeeeee);this.scene.add(this.outline);if(this.tool!=='inspect')this.transform.attach(object);
  const instance=this.craft.instances.find(p=>p.id===id),part=this.parts[instance?.part];for(const node of part?.nodes||[]){const marker=new THREE.Mesh(this.own(new THREE.SphereGeometry(.045,8,6)),this.own(new THREE.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.7,depthTest:false})));marker.position.fromArray(toView(node.position));object.updateMatrixWorld();marker.position.applyMatrix4(object.matrixWorld);this.markers.add(marker);}this.render();}
 setTool(mode){this.tool=mode;if(mode==='inspect')this.transform.detach();else{this.transform.setMode(mode);if(this.selected&&this.objects.has(this.selected))this.transform.attach(this.objects.get(this.selected));}this.render();}
 frameSelection(all=false){const object=all?this.content:this.objects.get(this.selected)||this.content;const box=new THREE.Box3().setFromObject(object);if(box.isEmpty()){box.min.set(-1,-1,-1);box.max.set(1,1,1)}const center=box.getCenter(new THREE.Vector3()),size=Math.max(box.getSize(new THREE.Vector3()).length(),2);this.controls.target.copy(center);this.camera.position.copy(center).add(new THREE.Vector3(.7,.45,1).normalize().multiplyScalar(size*1.6));this.camera.near=Math.max(.01,size/2000);this.camera.far=Math.max(2000,size*50);this.camera.updateProjectionMatrix();this.controls.update();this.render();}
 orientation(axis){const center=this.controls.target.clone(),distance=Math.max(3,this.camera.position.distanceTo(center));const direction={front:[0,.05,1],right:[1,.05,0],top:[.001,1,0]}[axis];if(direction){this.camera.position.copy(center).add(new THREE.Vector3(...direction).multiplyScalar(distance));this.controls.update();this.render();}}
 dispose(){this.alive=false;this.sequence++;this.resize.disconnect();this.themeObserver.disconnect();this.renderer.domElement.removeEventListener('pointerdown',this.pointerDown);this.renderer.domElement.removeEventListener('pointerup',this.pointerUp);this.clearSelection();this.controls.dispose();this.transform.dispose();for(const resource of this.resources)resource.dispose?.();this.grid.geometry.dispose();this.grid.material.dispose();this.renderer.dispose();this.renderer.forceContextLoss();this.renderer.domElement.remove();this.templates.clear();}
}
