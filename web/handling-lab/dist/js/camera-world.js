// Geometry-only adapter for the flat lab/ramp/wall world. No rendering-mesh assumptions.
export function cameraWorld(world,wallSegments){
 return {
 height(x,z,reference){return world.below(x,reference+6,reference-8,z)?.y??null},
 clip(start,end,radius){
  const dx=end.x-start.x,dy=end.y-start.y,dz=end.z-start.z,length=Math.hypot(dx,dy,dz);
  if(length<1e-6)return 1;
  let best=1;
  for(const [ax,az,bx,bz,low,high] of wallSegments){
   const wx=bx-ax,wz=bz-az,den=dx*wz-dz*wx;if(Math.abs(den)<1e-9)continue;
   const ox=ax-start.x,oz=az-start.z,t=(ox*wz-oz*wx)/den,u=(ox*dz-oz*dx)/den;
   if(t<0||t>best||u<0||u>1)continue;
   const y=start.y+dy*t;
   // Rendered barriers extend .75 m either side of their mathematical edge.
   if(y<low-radius||y>high+radius)continue;
   const normalTravel=Math.abs(den)/Math.hypot(wx,wz);best=Math.max(0,t-(.75+radius)/Math.max(.001,normalTravel));
  }
  const steps=Math.max(2,Math.ceil(length/.30));
  for(let i=1;i<=steps;i++){const t=i/steps;if(t>=best)break;const x=start.x+t*dx,y=start.y+t*dy,z=start.z+t*dz;const road=world.below(x,y+3,y-3,z);if(road&&road.y+radius>y)best=Math.max(0,(i-1)/steps);}
  return best;
 }};
}
