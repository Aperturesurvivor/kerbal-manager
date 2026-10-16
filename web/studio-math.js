// KSP coordinates are left handed. Reflect Z at the renderer boundary once.
export const toView=p=>[p[0],p[1],-p[2]];
export const fromView=toView;
export const quaternionToView=q=>[-q[0],-q[1],q[2],q[3]];
export function multiply(a,b){const[x,y,z,w]=a,[X,Y,Z,W]=b;return[w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z];}
export function rotate(q,p){return multiply(multiply(q,[...p,0]),[-q[0],-q[1],-q[2],q[3]]).slice(0,3);}
export function alignNodes(position,rotation,parentNode,childNode){const a=rotate(rotation,parentNode),b=rotate(rotation,childNode);return position.map((v,i)=>v+a[i]-b[i]);}
