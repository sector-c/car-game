import * as THREE from '../lib/three.module.js';
import {Car,World,findContacts,DEFAULTS,radians,SURFACES} from './car.js';
import {DriverSf,DriverSfRide} from './drvsf.js';
import {NativeSpringRide} from './candidate-ride.js';
import {NativeCoupledDrive} from './native-coupled-drive.js';
import {suspensionPresentation} from './suspension-profiles.js';
import {profiles as references} from './profiles.js';
import {roster} from './roster.js';
import {MODEL_KEYS,loadOriginal,animateOriginal} from './models.js';
import {DynamicCamera,CAMERA_MODES,CAMERA_NAMES,cameraSize} from './camera.js';
import {cameraWorld} from './camera-world.js';
import {collisionShape,solvePilotContacts} from './collision-pilot.js';
import {shape3D,solveCompoundContacts,compoundForCar} from './collision-pilot-3d.js';
const profiles={...references,...roster};
import {tunings} from './tunings.js';
const $=s=>document.querySelector(s),canvas=$('#track');
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})}catch(e){$('#error').hidden=false;$('#error').textContent='WebGL 2 is unavailable. Try Chrome or Edge with hardware acceleration enabled.';throw e}
renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.1;
const scene=new THREE.Scene();scene.background=new THREE.Color(0x95b9db);scene.fog=new THREE.FogExp2(0x95b9db,.00175);
scene.add(new THREE.HemisphereLight(0xd7edff,0x746555,2.0));
const sun=new THREE.DirectionalLight(0xffe2b1,2.5);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-32,right:32,top:32,bottom:-32,near:1,far:150});sun.shadow.normalBias=.035;scene.add(sun,sun.target);
const cam=new THREE.PerspectiveCamera(65,1,.1,1800);
const material=(color,roughness=.8,metalness=0)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
const mat={white:material(0xf4f2e6),red:material(0xba4033),rubber:material(0x191b20,.98),rim:material(0xabbac7,.3,.65),glass:material(0x233b50,.23,.35),front:material(0xffefc2,.28),rear:material(0xaf1c16,.4)};
function box(parent,size,pos,mat,shadow=false){const m=new THREE.Mesh(new THREE.BoxGeometry(...size),mat);m.position.set(...pos);m.castShadow=shadow;m.receiveShadow=true;parent.add(m);return m}
const surfaces=[['Snow',0xd2e0e8],['Tarmac',0x555b62],['Gravel',0xa38d70],['Dirt',0x795b46],['Water',0x326c8b]];
const ground=[],walls=[],runwayEnd=-4000,runwayLength=4100,runwayCenter=-1950;
function quad(name,points,color){
 ground.push({surface:name,at:points.flat(),tri:[0,2,1,0,3,2]});
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(points.flat(),3));g.setIndex([0,2,1,0,3,2]);g.computeVertexNormals();
 const m=new THREE.Mesh(g,material(color));m.material.side=THREE.DoubleSide;m.receiveShadow=true;scene.add(m);
}
function sign(label,x,z){const c=document.createElement('canvas');c.width=512;c.height=128;const ctx=c.getContext('2d');ctx.fillStyle='#26354a';ctx.fillRect(0,0,512,128);ctx.strokeStyle='#d8e1eb';ctx.lineWidth=7;ctx.strokeRect(5,5,502,118);ctx.fillStyle='#fff';ctx.font='bold 44px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(label.toUpperCase(),256,65);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;const m=new THREE.Mesh(new THREE.PlaneGeometry(10,2.5),new THREE.MeshBasicMaterial({map:t,side:THREE.DoubleSide}));m.position.set(x,3,z);scene.add(m);box(scene,[.1,3,.1],[x-4.7,1.5,z],mat.white);box(scene,[.1,3,.1],[x+4.7,1.5,z],mat.white)}
for(let j=0;j<5;j++){const x=(j-1)*60,[n,c]=surfaces[j];quad(n,[[x-30,0,runwayEnd],[x+30,0,runwayEnd],[x+30,0,100],[x-30,0,100]],c);sign(n,x,60);const stripes=new THREE.InstancedMesh(new THREE.BoxGeometry(.27,.018,6),mat.white,164),matrix=new THREE.Matrix4();for(let k=0;k<164;k++)stripes.setMatrixAt(k,matrix.makeTranslation(x,.011,80-k*25));stripes.receiveShadow=true;scene.add(stripes);}
for(const x of [-90,210]){walls.push([x,runwayEnd,x,100,0,2]);box(scene,[1.5,2,runwayLength],[x,1,runwayCenter],mat.red)}
for(const z of [runwayEnd,100]){walls.push([-90,z,210,z,0,2]);box(scene,[300,2,1.5],[60,1,z],mat.red)}
for(const x of [15,75]){const z=-200,n=x===15?'Tarmac':'Gravel';quad(n,[[x-5,0,z+9],[x+5,0,z+9],[x+5,1.9,z-9],[x-5,1.9,z-9]],0xc39845);box(scene,[10,.18,.65],[x,1.82,z-9],mat.white)}
const world=new World({ground,walls});
const cameraEnvironment=cameraWorld(world,walls),chaseRig=new DynamicCamera();
const colliderOverlay=new THREE.Group();scene.add(colliderOverlay);
const debugMats={Car:new THREE.LineBasicMaterial({color:0x5fc6ff,depthTest:false,transparent:true,opacity:.9}),Tyre:new THREE.LineBasicMaterial({color:0x48ffc7,depthTest:false,transparent:true,opacity:.9})};
function clearColliders(){for(const line of [...colliderOverlay.children]){colliderOverlay.remove(line);line.geometry.dispose();}}
function showColliders(){
 const visible=$('#showColliders').checked&&['curved','compound'].includes($('#collisionMode').value)&&mode!=='sr2';
 colliderOverlay.visible=visible;if(!visible)return;
 const shapes=[...compoundForCar(car).parts,...compoundForCar(parked).parts];
 if(colliderOverlay.children.length!==shapes.length){clearColliders();for(const p of shapes){
  const g=p.type==='box'?new THREE.BoxGeometry(...p.half.map(v=>2*v)):new THREE.CylinderGeometry(p.radialRadius,p.radialRadius,2*p.halfHeight,24);
  const line=new THREE.LineSegments(new THREE.EdgesGeometry(g),debugMats[p.material]??debugMats.Car);g.dispose();line.renderOrder=100;colliderOverlay.add(line);
 }}
 for(let i=0;i<shapes.length;i++){
  const p=shapes[i],line=colliderOverlay.children[i];line.position.set(...p.center);
  if(p.type==='box')line.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(...p.axes.map(v=>new THREE.Vector3(...v))));
  else line.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),new THREE.Vector3(...p.axis));
 }
}

let cameraMode='chase',reduceShake=false,cameraPadPrevious=false;
const inputs=new Set();let mode='dsf2',profile='pronghorn',assists=true,paused=false,car=null,elapsed=0,distance=0,parked=null,model=null,parkedMesh=null;
function makeCar(p,color,key){
 const group=new THREE.Group();scene.add(group);const body=material(color,.38,.12);
 const width=p.Track+.24,len=p.Wheelbase+1.23,r=p.WheelRadius;
 box(group,[width,.46,len],[0,r+.24,0],body,true);
 box(group,[width*.84,.46,len*.43],[0,r+.64,.18],mat.glass,true);
 box(group,[width*.77,.09,len*.34],[0,r+.91,.2],body,true);
 for(const side of [-1,1]){box(group,[.47,.16,.05],[side*width*.31,r+.26,-len/2-.025],mat.front);box(group,[.42,.12,.05],[side*width*.31,r+.23,len/2+.025],mat.rear)}
 const wheels=[];
 for(let j=0;j<4;j++){
   const steer=new THREE.Group(),spin=new THREE.Group();steer.add(spin);group.add(steer);
   const tire=new THREE.Mesh(new THREE.CylinderGeometry(r,r,.24,16),mat.rubber);tire.rotation.z=Math.PI/2;tire.castShadow=true;spin.add(tire);
   const rim=new THREE.Mesh(new THREE.CylinderGeometry(r*.55,r*.55,.248,12),mat.rim);rim.rotation.z=Math.PI/2;spin.add(rim);
   box(spin,[.25,.04,r*1.0],[0,0,0],mat.rubber);wheels.push({steer,spin,angle:0});
 }
 const visual={group,wheels,original:null};
 if(MODEL_KEYS.includes(key)){
  loadOriginal(key,p,renderer.capabilities.getMaxAnisotropy()).then(original=>{
   if(!group.parent)return;
   for(const child of group.children)child.visible=false;
   group.add(original.model);visual.original=original;
   if(visual===model)$('#modelStatus').textContent='Original Carkit model loaded · '+original.filtering.level+'× texture filtering';
  }).catch(error=>{console.error(error);if(visual===model)$('#modelStatus').textContent='Original model failed to load — reference mesh shown';});
 }
 return visual;
}
function updateVisual(c,mesh,p,alpha=1){
 mesh.group.position.lerpVectors(c.before,c.at,alpha);mesh.group.quaternion.copy(c.turnedBefore).slerp(c.turned,alpha);
 for(let j=0;j<4;j++){const w=mesh.wheels[j];w.steer.position.set((j%2?1:-1)*p.Track/2,p.WheelRadius+c.travel[j]-.125,(j<2?-1:1)*p.Wheelbase/2);w.steer.rotation.y=j<2?-(c.dsf?.wheelAngle??c.steer*.56):0;w.spin.rotation.x=w.angle}
 if(mesh.original)animateOriginal(mesh.original,c,mesh.wheels);
}
const tune=k=>{const drive=profiles[k].FrontDrive;return {...DEFAULTS,...tunings[drive===0?'rwd':drive===1?'fwd':'awd']}};
function chooseRide(key,p){return $('#rideMode').value==='native'?new NativeSpringRide(p,suspensionPresentation[key]):new DriverSfRide(p)}
function chooseDrive(key,p){return mode==='dsf2'&&$('#rideMode').value==='coupled'?new NativeCoupledDrive(p,key,suspensionPresentation[key]):new DriverSf(p)}
function setButtons(){$('#roster').value=profile in roster?profile:'';document.querySelectorAll('[data-mode]').forEach(b=>{b.classList.toggle('active',b.dataset.mode===mode);b.setAttribute('aria-pressed',b.dataset.mode===mode)});document.querySelectorAll('[data-profile]').forEach(b=>{b.classList.toggle('active',b.dataset.profile===profile);b.setAttribute('aria-pressed',b.dataset.profile===profile)});$('#rideMode').disabled=mode!=='dsf2';$('#rideDetail').textContent=mode!=='dsf2'?'Available in DRVSF.':$('#rideMode').value==='coupled'?'Coupled gearbox, tires, spring impulses and 3D body. 25 Hz / 120 Hz.':$('#rideMode').value==='native'?'Recovered spring and damping response; adapted impulse scale and wheel travel.':'Original V16 four-corner suspension.';$('#assist').disabled=mode==='sr2';$('#assist').setAttribute('aria-pressed',assists);$('#assist').innerHTML=(car?.dsf?.stepCar?(assists?'Native steering':'Direct steering'):(assists?'Assists on':'Assists off'))+' <kbd>F</kbd>';$('#reverse').disabled=mode==='sr2';$('#boostSize').disabled=mode==='sr2';$('#boostRecharge').disabled=mode==='sr2';$('#boostMeter').hidden=mode==='sr2';$('#collisionMode').disabled=mode==='sr2';$('#speedPolicy').disabled=mode==='sr2';$('#reverse').setAttribute('aria-pressed',car?.dsf?.reverse||false)}
function spawn(){
 const p=profiles[profile];if(model)scene.remove(model.group);
 car=new Car(world,tune(profile));car.wheelPositions=Array.from({length:4},(_,j)=>[(j%2?1:-1)*p.Track/2,(j<2?-1:1)*p.Wheelbase/2]);
 if(mode!=='sr2'){car.dsf=chooseDrive(profile,p);car.dsf.assist=assists;car.dsf.useArcadeGovernor=$('#speedPolicy').value==='arcade';car.dsf.advanced=mode==='dsf2';if(car.dsf.advanced)car.ride=car.dsf.ride??chooseRide(profile,p);car.dsf.boost.configure(Number($('#boostSize').value),Number($('#boostRecharge').value));}const x=(Number($('#surface').value)-1)*60,scenario=$('#impactScenario').value;
 const pilot=mode!=='sr2'&&$('#collisionMode').value!=='legacy';
 const start=scenario==='wall'?new THREE.Vector3(car.dsf?.stepCar?-84:-76,0,0):scenario==='free'?new THREE.Vector3(x,0,35):new THREE.Vector3(x,0,car.dsf?.stepCar?12:20);
 const heading=scenario==='wall'?-Math.PI/2:0;
 car.place(start,heading);car.impulseCollisions=pilot;car.collisionShape=collisionShape(profile,p);car.collision3D=shape3D(profile,p);
 if(scenario!=='free'){car.model.speed=12;if(car.dsf)car.dsf.omega.fill(12/p.WheelRadius);}model=makeCar(p,0x396cb9,profile);$('#modelStatus').textContent=profile in roster?'Loading original Carkit model…':'Generic benchmark mesh';
 if(!parked){parked=new Car(world,tune('bubbi'));parked.wheelPositions=Array.from({length:4},(_,j)=>[(j%2?1:-1)*profiles.bubbi.Track/2,(j<2?-1:1)*profiles.bubbi.Wheelbase/2]);parkedMesh=makeCar(profiles.bubbi,0xd9af4a,'bubbi');}
 parked.place(scenario==='rear'||scenario==='offset'?new THREE.Vector3(x+(scenario==='offset'?.72:0),0,3):new THREE.Vector3(-12,0,-60),0);
 parked.impulseCollisions=pilot;parked.collisionShape=collisionShape('bubbi',profiles.bubbi);parked.collision3D=shape3D('bubbi',profiles.bubbi);clearColliders();
 parked.impactAge=Infinity;parked.impactRamp=0;parked.lastImpact=null;
 parked.dsf=pilot?chooseDrive('bubbi',profiles.bubbi):null;
 if(parked.dsf){parked.dsf.assist=false;parked.dsf.advanced=mode==='dsf2';}
 parked.ride=parked.dsf?.advanced?(parked.dsf.ride??chooseRide('bubbi',profiles.bubbi)):null;
 elapsed=distance=0;setButtons();notice('Free drive • '+p.Label);chaseRig.reset();cameraSnap=true;
}
let noticeUntil=0;function notice(s){$('#notice').textContent=s;$('#notice').style.opacity=1;noticeUntil=performance.now()+3800}
function changeMode(m){mode=m;spawn()}
function changeProfile(p){profile=p;spawn()}
function toggleAssist(){if(!car.dsf)return;assists=!assists;car.dsf.assist=assists;setButtons();notice(car.dsf.stepCar?(assists?'Native countersteer and steering rates':'Source alternate direct steering'):(assists?'Countersteer / yaw assistance on':'Countersteer / yaw assistance off'))}
function reverse(){if(!car.dsf)return;if(car.speed>.3){notice('Stop the car before selecting reverse.');return}car.dsf.reverse=!car.dsf.reverse;setButtons();notice(car.dsf.reverse?'Reverse selected':'Drive selected')}
function changeCamera(next){if(!CAMERA_MODES.includes(next))return;cameraMode=next;$('#cameraMode').value=next;cameraSnap=true;notice(CAMERA_NAMES[next]);}
function cycleCamera(){changeCamera(CAMERA_MODES[(CAMERA_MODES.indexOf(cameraMode)+1)%CAMERA_MODES.length])}
function pause(){paused=!paused;$('#pause').textContent=paused?'Resume':'Pause';notice(paused?'Paused':'Resumed');inputs.clear()}
function keydown(e){const k=e.key.toLowerCase();if(['w','a','s','d',' ','arrowup','arrowdown','arrowleft','arrowright','t','r','f','v','1','2','3','escape','e','c','q'].includes(k)&&e.target.tagName!=='SELECT'){e.preventDefault();if(!e.repeat){if(k==='t')changeMode(mode==='dsf2'?'dsf':mode==='dsf'?'sr2':'dsf2');if(k==='1')changeProfile('awd');if(k==='2')changeProfile('rwd');if(k==='3')changeProfile('fwd');if(k==='f')toggleAssist();if(k==='v')reverse();if(k==='r')spawn();if(k==='escape')pause();if(k==='c')cycleCamera()}inputs.add(k)}}
window.addEventListener('keydown',keydown);window.addEventListener('keyup',e=>inputs.delete(e.key.toLowerCase()));window.addEventListener('blur',()=>inputs.clear());
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{changeMode(b.dataset.mode);b.blur()});document.querySelectorAll('[data-profile]').forEach(b=>b.onclick=()=>{changeProfile(b.dataset.profile);b.blur()});
$('#assist').onclick=()=>{toggleAssist();$('#assist').blur()};$('#reverse').onclick=()=>{reverse();$('#reverse').blur()};$('#reset').onclick=()=>{spawn();$('#reset').blur()};$('#pause').onclick=()=>{pause();$('#pause').blur()};$('#surface').onchange=()=>{spawn();$('#surface').blur()};
for(const [key,p] of Object.entries(roster)){const opt=document.createElement('option');opt.value=key;opt.textContent=p.Label.replace(/ \((?:RWD|FWD|AWD)\)$/,'');$('#roster').append(opt)}$('#boostSize').onchange=$('#boostRecharge').onchange=()=>{spawn();document.activeElement.blur()};
$('#speedPolicy').onchange=()=>{if(car.dsf)car.dsf.useArcadeGovernor=$('#speedPolicy').value==='arcade';$('#speedPolicy').blur();notice(car.dsf?.useArcadeGovernor?'DSF reference governor':'Powertrain limited · no arcade governor')};
$('#rideMode').onchange=$('#collisionMode').onchange=$('#impactScenario').onchange=()=>{spawn();document.activeElement.blur()};
$('#cameraMode').onchange=()=>{changeCamera($('#cameraMode').value);$('#cameraMode').blur()};
$('#reduceShake').onchange=()=>{reduceShake=$('#reduceShake').checked;$('#reduceShake').blur()};
$('#roster').onchange=()=>{if($('#roster').value)changeProfile($('#roster').value);else changeProfile('rwd');$('#roster').blur()};
document.querySelectorAll('[data-hold]').forEach(b=>{const clear=()=>{inputs.delete(b.dataset.hold);b.classList.remove('held')};b.onpointerdown=e=>{e.preventDefault();b.setPointerCapture(e.pointerId);inputs.add(b.dataset.hold);b.classList.add('held')};b.onpointerup=clear;b.onpointercancel=clear;b.onlostpointercapture=clear});
let last=performance.now(),acc=0,cameraSnap=true;
function tick(){
 const pad=Array.from(navigator.getGamepads?.()??[]).find(p=>p?.connected),axis=pad?.axes?.[0]??0;
 const target=(inputs.has('d')||inputs.has('arrowright')?1:0)-(inputs.has('a')||inputs.has('arrowleft')?1:0)|| (Math.abs(axis)>.12?axis:0);
 car.steer+=Math.max(-5/60,Math.min(5/60,target-car.steer));car.gas=Math.max(inputs.has('w')||inputs.has('arrowup')?1:0,pad?.buttons?.[7]?.value??0);car.brake=Math.max(inputs.has('s')||inputs.has('arrowdown')?1:0,pad?.buttons?.[6]?.value??0);car.handbrake=inputs.has(' ')||Boolean(pad?.buttons?.[0]?.pressed);car.boost=inputs.has('e')||Boolean(pad?.buttons?.[5]?.pressed);
 if(!car.impulseCollisions)findContacts([car,parked]);car.step();parked.step();if(car.impulseCollisions){if(['curved','compound'].includes($('#collisionMode').value))solveCompoundContacts(world,[car,parked],1/60,$('#collisionMode').value==='curved');else solvePilotContacts(world,[car,parked],1/60,$('#collisionMode').value==='native');}elapsed+=1/60;distance+=car.speed/60;
 for(let j=0;j<4;j++){model.wheels[j].angle-= (car.dsf?.omega[j]??(car.handbrake&&j>=2?0:car.speed/profiles[profile].WheelRadius))/60;parkedMesh.wheels[j].angle-=(parked.dsf?.omega[j]??parked.speed/profiles.bubbi.WheelRadius)/60}
 if(!Number.isFinite(car.at.y)||car.at.y<-8||Math.abs(car.at.x)>230||car.at.z<runwayEnd-20||car.at.z>130){spawn();notice('Car left the test area — reset.')}
}
function hud(){const m=car.model,p=profiles[profile],dsf=car.dsf;if(dsf){const b=dsf.boost;$('#boostFill').style.width=100*b.points/b.capacity+'%';$('#boostMeter .boost-track span').style.left=100*10/b.capacity+'%';$('#boostValue').textContent=Math.floor(b.points)+' / '+b.capacity;$('#boostMeter').classList.toggle('boosting',b.active);$('#boostStatus').textContent=b.active?'BOOSTING':b.points<10?'RECHARGING':b.points>=b.capacity?'READY':'CHARGING';}$('#speed').textContent=Math.round(car.speed*3.6);$('#gear').textContent=m.gear<0?'R':m.gear||'N';$('#rpm').textContent=Math.round(m.rpm)+' RPM';$('#rpmbar').style.width=Math.min(100,100*m.rpm/(dsf?p.Redline:9000))+'%';$('#slip').textContent='SLIDE '+Math.round(radians(m.visibleSlide)*180/Math.PI)+'°';$('#road').textContent=SURFACES[car.surface[2]]+(car.airborne?' • AIR':'');$('#modeName').textContent=dsf?(dsf.stepCar?'DRVSF V18':dsf.advanced?'DRVSF V17':'DRVSF V1'):'SEGA RALLY 2';$('#throttle').style.width=car.gas*100+'%';$('#brake').style.width=car.brake*100+'%';$('#frontG').textContent=dsf?dsf.longitudinalG.toFixed(2)+' g LONG':'LEGACY MODEL';$('#sideG').textContent=dsf?dsf.lateralG.toFixed(2)+' g LAT':'';$('#impactTelemetry').textContent=car.lastImpact?car.lastImpact.type+' · '+(car.lastImpact.closingSpeed*3.6).toFixed(0)+' km/h · '+(car.lastImpact.impulse/1000).toFixed(1)+' kN·s':car.impulseCollisions?($('#collisionMode').value==='curved'?'V16 native curved · no impact':$('#collisionMode').value==='compound'?'V15 3D compound · no impact':$('#collisionMode').value==='native'?'V14 native material pilot · no impact':'V12 impulse pilot · no impact'):'Legacy push · no impulse telemetry';$('#contactDetail').textContent=['curved','compound'].includes($('#collisionMode').value)?(car.lastImpact?.partA?car.lastImpact.partA+' / '+car.lastImpact.partB+' · '+car.lastImpact.materialA+' / '+car.lastImpact.materialB+' · '+(car.lastImpact.verticalImpulse/1000).toFixed(2)+' kN·s vertical':($('#collisionMode').value==='curved'?'Native curved wheel contacts and 3D box chassis.':'V15 wheel contacts use a faceted proxy.')):'Previous planar collision model.';$('#distance').textContent=Math.round(distance)+' m';$('#time').textContent=elapsed.toFixed(1)+' s'}
function resize(){renderer.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()}window.addEventListener('resize',resize);resize();spawn();
const target=new THREE.Vector3(),look=new THREE.Vector3(),cameraDirection=new THREE.Vector3();let hudTime=0;
function frame(now){requestAnimationFrame(frame);const delta=Math.min(.10,Math.max(0,(now-last)/1000));last=now;if(!paused){acc+=delta;while(acc>=1/60){tick();acc-=1/60}}
 const alpha=paused?1:Math.min(1,acc*60);updateVisual(car,model,profiles[profile],alpha);updateVisual(parked,parkedMesh,profiles.bubbi,alpha);
 target.copy(model.group.position);
 const pad=Array.from(navigator.getGamepads?.()??[]).find(p=>p?.connected),cameraPad=Boolean(pad?.buttons?.[8]?.pressed);
 if(cameraPad&&!cameraPadPrevious)cycleCamera();cameraPadPrevious=cameraPad;
 const axis=pad?.axes?.[2]??0,lookBack=inputs.has('q')||Boolean(pad?.buttons?.[11]?.pressed);
 const dsf=car.dsf,pose=chaseRig.step({position:target,aspect:cam.aspect,heading:radians(car.model.heading),slide:radians(car.model.visibleSlide),speed:car.speed,topSpeed:profiles[profile].SpeedLimit,reverse:!!dsf?.reverse,bodyRoll:car.roll,boostActive:!!dsf?.boost.active,boostPressure:dsf?.boost.pressure??0,size:cameraSize(profile,profiles[profile].Wheelbase),mode:cameraMode,orbit:Math.abs(axis)>.13?axis:0,lookBack,reduceShake,snap:cameraSnap},paused?0:delta,cameraEnvironment);
 cameraSnap=false;model.group.visible=pose.bodyVisible;
 cam.position.set(pose.eye.x,pose.eye.y,pose.eye.z);look.set(pose.focus.x,pose.focus.y,pose.focus.z);
 cam.fov=pose.fov;cam.updateProjectionMatrix();cameraDirection.subVectors(look,cam.position).normalize();cam.up.set(0,1,0).applyAxisAngle(cameraDirection,pose.roll);cam.lookAt(look);
 if(now-hudTime>40)$('#cameraTelemetry').textContent=(pose.horizontalFov!=null?pose.horizontalFov.toFixed(1)+'° H-FOV':pose.fov.toFixed(1)+'° V-FOV')+' · '+pose.pullback.toFixed(2)+' m boost';
 sun.position.set(target.x-21,target.y+37,target.z+16);sun.target.position.copy(target);sun.target.updateMatrixWorld();showColliders();renderer.render(scene,cam);if(now-hudTime>40){hud();hudTime=now}if(now>noticeUntil)$('#notice').style.opacity=.28
}
requestAnimationFrame(frame);

