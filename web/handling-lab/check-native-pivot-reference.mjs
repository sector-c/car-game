import assert from 'node:assert/strict';
import {contactGate,steerWeight,pivotStep,normalMount,rearDirectionTarget,rearReference,accelerationStep,orbitInput,orbitStep} from './dist/js/native-pivot-reference.js';
const close=(a,b,t=1e-9)=>assert.ok(Math.abs(a-b)<t,`${a} != ${b}`);
const F=[0,0,1],U=[0,1,0],P=[0,0,0];
close(contactGate(1,1,1,2.5).target,.5);
close(contactGate(1,1,1,2.5).value,.875);
close(contactGate(.5,1,1,0).value,.505);
close(contactGate(.5,0,1,0).value,.375);
close(steerWeight(1,15,F,[0,0,15]).target,.5);
const idle=pivotStep({rawPosition:P,bodyForward:F,bodyUp:U,velocity:P});
assert.deepEqual(idle.pivot,P);
const slow=pivotStep({rawPosition:P,bodyForward:F,bodyUp:U,velocity:[0,0,10],p598:.3,p599:.4,p601:1.5,oldSpeedPivot:0,previousSteerWeight:0});
close(slow.target,.75);close(slow.speedPivot,.0375);close(slow.pivot[1],.4);close(slow.pivot[2],.3375);
const mount=normalMount({p301:1.32,p302:5.70,p304:.54,p305:-2,filteredSpeed:.6,speedPivot:.75,rotatedChaseDirection:F,bodyForward:F});
close(mount.eye[2],5.85);close(mount.target[2],-2);close(mount.eye[1],1.32);
const run=normalMount({p302:5.70,filteredSpeed:1,rotatedChaseDirection:F,bodyForward:F});
close(run.eye[2],4.70); // p600 subtracts from positive camera-back distance.
const a=accelerationStep({velocity:[0,-.1,0],previousVelocity:P});
close(a[1],-.18);
const accelMount=normalMount({rotatedChaseDirection:F,bodyForward:F,filteredAccelerationY:a[1]});
close(accelMount.eye[1],1.0554);
assert.deepEqual(rearDirectionTarget([0,0,2],[0,1,-4],U),F);
assert.deepEqual(rearReference([0,0,2],F,5.7),[0,0,-3.7]);
assert.deepEqual(orbitInput(0,.03),{yaw:0,gain:0});
close(orbitInput(0,-1).yaw,-Math.PI);close(orbitInput(1,0).yaw,-Math.PI/2);
const ret=orbitStep({x:0,y:0,angle:.2,previousGain:0,relativeAngle:0});
close(ret.angle,.162);close(ret.returnWeight,.004);
const snap=orbitStep({x:1,y:0,angle:0});
close(snap.frameYaw,-Math.PI/2);
const retract=orbitStep({x:0,y:0,angle:.2,previousGain:1,relativeAngle:.4,bodyForward:F});
close(retract.compensatingYaw,-.1);close(retract.angle,.262);
assert.deepEqual(retract.repositionDirection,F);
// Independently verify pivot-distance cancellation when direction aligns with body.
for(let i=0;i<=1000;i++){
 const h=i/1000*1.5,s=i/1000;
 const local=normalMount({p302:5.7,filteredSpeed:s,speedPivot:h,rotatedChaseDirection:F,bodyForward:F});
 close(h-local.eye[2],-(5.7-s));
}
console.log('pivot, contact, local mounts, acceleration, orbit branches and 1001 aligned cancellation cases pass');
