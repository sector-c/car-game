import fs from 'node:fs';import assert from 'node:assert/strict';
import {nativeGearboxStep} from './dist/js/native/native-gearbox.mjs';
import {nativeSteering} from './dist/js/native/native-steering-reference.mjs';
import {prepareNativeSteering} from './dist/js/native/native-steering-upstream.mjs';
import {nativeTire} from './dist/js/native/native-tire-reference.mjs';
import {nativeLoad,differentialFactors} from './dist/js/native/native-vehicle-job.mjs';
import {contactHistory,nativeSuspension,rollingResistance,wheelSlipBuildUp} from './dist/js/native/native-wheel.mjs';
import {h as ht,rows,tireInput} from './native-coupled-fixtures/tire-fixtures.mjs';
const read=n=>JSON.parse(fs.readFileSync(new URL('./native-coupled-fixtures/'+n,import.meta.url)));
let count=0,max=0;
function compare(values,expected,tol,label){for(let i=0;i<expected.length;i++){const error=Math.abs(values[i]-expected[i]);max=Math.max(max,error);assert(Number.isFinite(error)&&error<=tol,`${label}: ${i} expected ${expected[i]}, got ${values[i]}`);}count++}
const [base,sk,ik,ok,grows]=read('gearbox-fixtures.json');
for(const [s,i,o] of grows){let q=nativeGearboxStep({...base,...Object.fromEntries(sk.map((k,j)=>[k,s[j]]))},Object.fromEntries(ik.map((k,j)=>[k,i[j]])));compare(ok.map(k=>q[k]),o,.001,'full gearbox');}
for(const f of read('steering-upstream.json')){let q=prepareNativeSteering(f.p,f.state);compare(Object.keys(f.result).map(k=>q[k]),Object.values(f.result),1e-4,'upstream steering');}
for(const f of read('steering-final.json'))compare([nativeSteering(f.p,f.state)],[f.result],1e-4,'final steering');
for(const [input,expected] of rows)for(const forwardFlag of [1,0]){
 const r=nativeTire({...tireInput(input),forwardFlag},ht);
 compare([r.side[0],r.forward[2],r.angle,r.filteredAngle,r.slip,r.filteredSlip,r.U],expected,1e-5,'tire');if(!forwardFlag)assert.equal(r.forwardScalar,0);
}
for(const [speed,out] of [[-30,18.75],[-13,8.125],[-.5,.15625],[0,0],[.5,-.15625],[1,-.625],[13,-8.125],[30,-18.75],[80,-50]])compare([rollingResistance({V:[0,0,speed],F:[0,0,1],coefficient:10,wheelCount:4,materialMultiplier:1,governor:1})[2]],[out],1e-7,'rolling');
const hs={0x2d54:20,0x2d58:3,0x2d5c:.5,0x2d60:.1,0x3534:1.2,0x3538:.8,0x353c:.5,0x3540:1.1};
for(const [D,N,V,axleFlag,special,contact0,expected] of [
[.2,[0,1,0],[1,-2,3],1,0,1,[0,5.03999996,0,1,0,3]],
[.14,[.6,.8,0],[2,-3,4],0,0,1,[0,2.3039999,0,2,-1.79999995,4]],
[.7,[0,.8,.6],[2,4,3],1,0,1,[0,44.34000015,0,2,-.99999952,3]],
[.05,[0,1,0],[0,2,0],0,1,0,[0,-1.4712001,0,0,0,0]],
[-.1,[0,1,0],[2,1,2],0,0,1,[0,0,0,2,1,2]],
[.3,[0,-1,0],[2,-2,0],1,1,1,[0,0,0,2,-2,0]],
[.08,[0,1,0],[0,-2,0],0,0,1,[0,.1920000017,0,0,0,0]],
[.4,[.8,.6,0],[0,3,0],0,0,1,[0,13.24991989,0,0,1.19999993,0]]
]){const r=nativeSuspension({D,N,V,axleFlag,special,contact0,U:[0,1,0],F:[0,0,1],R:[1,0,0]},hs);compare([...r.B,...r.V],expected,1e-5,'spring');}
compare(contactHistory({H:[.01,0,.02],oldPoint:[0,0,0],newPoint:[.1,0,.1],N:[0,1,0],V:[1,0,2],F:[0,0,1],circ:2,oldMaterial:1,newMaterial:1,oldKey:2,newKey:2,oldPart:1,newPart:1,special:0,newFlag:1,vRef:[1,0,0]}).H,[.02604729,0,.01488417],1e-6,'history');
for(const [long,circ,V,S,old,material,expected] of [
 [20,40,[0,0,20],[1,0,0],.5,5,.519999981],
 [10,10,[0,0,10],[1,0,0],.5,5,.495000005],
 [10,15.05,[0,0,10],[1,0,0],.5,5,.51000005],
 [10,15,[0,0,10],[1,0,0],.5,5,.495000005],
 [10,20,[0,0,10],[1,0,0],.1,7,.1048000008],
 [10,10,[20,0,10],[1,0,0],.8,7,.784799993],
 [-10,-15,[0,0,-10],[1,0,0],.5,5,.519999981],
 [10,20,[0,0,10],[1,0,0],.1,-2,.0975000039]
])compare([wheelSlipBuildUp(old,{long,circ,V,S,material,grip:material===5?1:material===7?.7:0})],[expected],1e-6,'slip-state');
const hl=Object.fromEntries(['3324','3320','32B4','3328','3510','32B8','32C4','32BC','32C0','32CC','354C','3548','32B0','32D4','33BC','33C0','32D8','31F8','32D0','332C','32C8','2FD0'].map(k=>[parseInt(k,16),.1]));
Object.assign(hl,{0x32B4:.5,0x2FD0:100,0x31F8:30,0x33BC:5});
for(const [x,y] of [
 [[[1,0,20],[.9,0,19],[0,0,0],.5,.5,0,.01,.01,0,.3,0,1,0,[0,0,20],[0,0,20],0],[.2000080049,.3000120223,.2187587619,.2812612653,.6000000238,.5625,.6250001192,0,6.25]],
 [[[10,0,20],[9.9,0,20],[.01,0,.02],.5,.5,.2,.1,-.05,-200,0,0,1,0,[9,0,18],[11,0,22],0],[.2315689921,.2702874541,.2191856802,.2826707661,.538575232,.5632502437,.632502377,0,.0149999997]],
 [[[-.1,0,-22],[-.2,0,-21],[.02,0,-.03],.5,.6,.3,.03,.02,300,.9,0,.9,0,[1,0,-23],[-1,0,-21],.1],[.3000145257,.2250109017,.2180105448,.2820136547,.400000006,.5640000105,.6399999857,0,-6.272500038]],
 [[[1,0,45],[1,0,45],[0,0,0],.55,.5,.7,.05,.02,150,.3,1,1.2,1,[1,0,45],[1,0,45],.2],[.175035432,.3750759661,.2500506341,.2500506341,.6500000358,.5,0,0,0]]
]){const names=['V','previousV','localAcceleration','oldAxle','oldSide','headingState','forceFwd','forceOther','steerRaw','C8','CC','q','D0','rear1','rear3','trailer'];const z=nativeLoad(Object.fromEntries(names.map((k,i)=>[k,x[i]])),hl);compare([...z.lanes,z.axle,z.side,...z.A],y,2e-5,'adaptive load');}
const ws=[{lateral:-1},{lateral:1},{lateral:-1},{lateral:1}].map(w=>({...w,depth:.1,material:1,driven:true,force:0}));
compare(differentialFactors(ws,5,10,1,-.4,[.25,.25,.2,.8],1080,9000),[.3,1.7,.3,1.7],1e-6,'negative blend');
console.log(count+' native source fixture rows passed, maximum absolute discrepancy '+max);
