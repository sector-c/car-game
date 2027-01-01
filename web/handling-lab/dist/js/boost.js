// Single-player meter mechanics derived from the user's PS3 copy of Driver SF.
// The shop's capacity and recharge upgrades are independent.
export const BOOST_CAPACITY=[100,120,140,160];
export const BOOST_DRAIN=[60,38,32,28];
export const BOOST_RECHARGE=[1,1.2,1.4,1.6];
export const BOOST_START_POINTS=10, BOOST_STOP_POINTS=1, BOOST_REARM_SECONDS=.5;
export const BOOST_THRUST=1.5,BOOST_SPEED_INCREMENT=2.5,BOOST_RAMP_SECONDS=.05;
export class BoostMeter {
  constructor(size=0,recharge=0){this.configure(size,recharge);}
  configure(size,recharge){
    this.size=Math.max(0,Math.min(3,size|0));this.recharge=Math.max(0,Math.min(3,recharge|0));
    this.capacity=BOOST_CAPACITY[this.size];this.points=this.capacity;
    this.active=false;this.releaseRequired=false;this.cooldown=0;this.pressure=0;
  }
  get chargeRate(){return (this.points<15?7:this.points<100?9:11)*BOOST_RECHARGE[this.recharge];}
  step(held,eligible,dt){
    if(!held)this.releaseRequired=false;
    if(this.active&&(!held||!eligible||this.points<BOOST_STOP_POINTS)){
      this.active=false;this.cooldown=BOOST_REARM_SECONDS;
    }
    this.cooldown=Math.max(0,this.cooldown-dt);
    if(!this.active&&held&&eligible&&!this.releaseRequired&&this.cooldown<=0&&this.points>=BOOST_START_POINTS){
      this.active=true;this.releaseRequired=true;
    }
    // A running boost is charged per simulation second (not per rendered frame).
    if(this.active){
      this.points=Math.max(0,this.points-BOOST_DRAIN[this.size]*dt);
    }else{
      this.points=Math.min(this.capacity,this.points+this.chargeRate*dt);
    }
    const target=this.active?1:0;
    this.pressure+=Math.sign(target-this.pressure)*Math.min(Math.abs(target-this.pressure),dt/BOOST_RAMP_SECONDS);
    return this.pressure;
  }
}
