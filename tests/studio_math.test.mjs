import test from 'node:test';
import assert from 'node:assert/strict';
import {toView,fromView,quaternionToView,rotate,alignNodes} from '../web/studio-math.js';
test('coordinate reflection is reversible without changing units',()=>{
 assert.deepEqual(toView([2,3,4]),[2,3,-4]);assert.deepEqual(fromView([2,3,-4]),[2,3,4]);
 assert.deepEqual(quaternionToView([1,2,3,4]),[-1,-2,3,4]);
});
test('rotation and aligned opposing nodes use KSP coordinates',()=>{
 assert.deepEqual(rotate([0,0,1,0],[1,2,3]),[-1,-2,3]);
 assert.deepEqual(alignNodes([0,2,0],[0,0,0,1],[0,1,0],[0,-1,0]),[0,4,0]);
});
