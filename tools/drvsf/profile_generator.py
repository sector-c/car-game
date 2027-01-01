#!/usr/bin/env python3
"""Create an original Driver-inspired candidate from real vehicle specs, not a DSF VO3D.
Only existing car-game roster profiles are used as anchors. Inputs must have documented units.
The output is a DriverSfSpec-compatible JSON object; the calibration report goes to stderr.
"""
import argparse, json, math, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def read_anchors():
    text=(ROOT/'web/handling-lab/dist/js/roster.js').read_text()
    return json.loads(text.removeprefix('export const roster = ').rstrip().removesuffix(';'))

def clamp(x,lo,hi): return max(lo,min(hi,x))
def display_speed(v): return v if v<=22 else v*min(1.3,1+((v-22)*.00995)**1.7)
def world_speed(v):
    lo,hi=0,v
    for _ in range(48):
        mid=(lo+hi)/2
        if display_speed(mid)<v: lo=mid
        else: hi=mid
    return (lo+hi)/2

def synthesize(spec, anchors=None):
    anchors=anchors or read_anchors()
    required=('name','mass_kg','length_m','width_m','height_m','wheelbase_m','track_m','wheel_radius_m','front_weight','front_drive_share','peak_torque_nm','peak_power_kw','idle_rpm','redline_rpm','gear_ratios','final_drive','top_speed_kmh')
    missing=[k for k in required if k not in spec]
    if missing: raise ValueError('Missing: '+', '.join(missing))
    m,l,w,h,wb,tr,r,fw,fd,torque,power,idle,red,final,top=(float(spec[k]) for k in required[1:14]+('final_drive','top_speed_kmh'))
    nums=(m,l,w,h,wb,tr,r,torque,power,idle,red,final,top)
    if not all(math.isfinite(x) and x>0 for x in nums):raise ValueError('Mass, dimensions, power, torque, RPM, gearing and speed must be finite and positive.')
    if not (0<fw<1 and 0<=fd<=1 and idle<red and wb<l and tr<=w):raise ValueError('Check weight shares, RPM, wheelbase and track.')
    gears=[float(x) for x in spec['gear_ratios']]
    if not (1<=len(gears)<=6 and all(math.isfinite(g) and g>0 for g in gears) and all(a>b for a,b in zip(gears,gears[1:]))):raise ValueError('Supply 1–6 descending, positive forward ratios.')
    drive=lambda x:'rwd' if x==0 else 'fwd' if x==1 else 'awd'
    compatible={k:v for k,v in anchors.items() if drive(v['FrontDrive'])==drive(fd)}
    if not compatible:raise ValueError('No compatible anchor.')
    # Class is an explicit design decision. If unspecified, choose by mass, wheelbase,
    # radius and power proxy, comparing only the same drivetrain family.
    requested=spec.get('anchor')
    if requested and requested not in compatible:raise ValueError('Anchor must exist and share the drivetrain family.')
    predicted_strength=math.exp(3.2354)*torque**.1211*power**.4497
    def score(k):
        a=compatible[k]
        return (abs(math.log(m/a['Mass'])) + abs(math.log(wb/a['Wheelbase']))*2+
                abs(math.log(r/a['WheelRadius'])) + abs(math.log(predicted_strength/max(a['EngineStrength'],1)))*.65)
    key=requested or min(compatible,key=score)
    anchor=compatible[key];out=dict(anchor)
    ratio=m/anchor['Mass']
    # Preserve comparable ride and tyre character per mass, not literal donor force.
    for k in ('SpringRateReference','DamperRateReference','LateralStiffness','LongitudinalStiffness','RollingCoefficient'):
        out[k]=anchor[k]*ratio
    # Source-reported DSF fleet fit: roughly 0.65 grip units per kg.
    out['Grip']=anchor['Grip']/anchor['Mass']*m
    # Reference fleet inertia factors model a deliberately heavy rotation response.
    out.update(PitchInertia=2.30*m*(l*l+h*h)/12,
               YawInertia=2.36*m*(l*l+w*w)/12,
               RollInertia=2.70*m*(w*w+h*h)/12)
    arcade_fw=clamp(fw,.42,.58)
    gear_ref=min(gears,key=lambda g:abs(g-1))
    relative=[gear_ref/g for g in gears]
    pace=spec.get('pace','dsf')
    if pace not in ('dsf','world'):raise ValueError('pace must be dsf or world.')
    # DSF source documents a nonlinear *display* speed map. Match reference displayed
    # speed as an optional world pacing transformation. The lab always shows actual speed.
    if pace=='dsf':
        for i,g in enumerate(gears):
            red_speed=red*2*math.pi/60*r/(final*g)
            relative[i]*=world_speed(red_speed)/red_speed
    out.update(Label=spec['name'],Mass=m,Wheelbase=wb,Track=tr,WheelRadius=r,
               FrontWeight=fw,FrontDrive=fd,CgHeight=float(spec.get('cg_height_m',clamp(h*.36,.36,.85))),
               AxleBalance=.9448-.8298*arcade_fw,RearSpringScale=3.035-3.812*arcade_fw,
               EngineStrength=predicted_strength,IdleRpm=idle,Redline=red,
               RelativeRatioScale=1/(final*gear_ref),RelativeGears=relative,
               ReverseRatio=gear_ref/abs(float(spec.get('reverse_ratio',gears[0]))),
               SpeedLimit=world_speed(top/3.6) if pace=='dsf' else top/3.6)
    if 'steering_lock_deg' in spec:out['Lock']=float(spec['steering_lock_deg'])
    if 'shift_time_s' in spec:out['ShiftTime']=float(spec['shift_time_s'])
    if 'torque_curve' in spec:
        curve=spec['torque_curve']
        peak=max(curve,key=lambda x:x[1])
        peak_nm=peak[1]
        if peak_nm<=0:raise ValueError('Torque curve must include positive torque.')
        knots=sorted(curve)
        def interpolate(rpm):
            if rpm<=knots[0][0]:return knots[0][1]
            for (a,x),(b,y) in zip(knots,knots[1:]):
                if a<=rpm<=b:return x+(y-x)*(rpm-a)/(b-a)
            return knots[-1][1]
        out.update(TorqueAtIdle=clamp(interpolate(idle)/peak_nm,.5,.87),
                   TorqueAtRedline=clamp(interpolate(red)/peak_nm,.53,.78),
                   TorquePeakFraction=clamp((peak[0]-idle)/(red-idle),.38,.75))
    if 'drag_area_m2' in spec:
        # 0.5*rho*CdA in SI. Candidate multiplies its coefficient by 25.
        out['DragCoefficient']=.5*1.225*float(spec['drag_area_m2'])/25
    if out['CgHeight']<=0 or not 0<out['Lock']<=65 or out['ShiftTime']<0 or out['DragCoefficient']<0:raise ValueError('Invalid CG height, steering lock, shift time, or drag area.')
    # Retain anchor calibrated torque conversion: empirical p18 is not Nm and is not
    # the complete DSF powertrain. The same anchor preserves our game-feel calibration.
    for k,v in out.items():
        if isinstance(v,float):out[k]=round(v,6)
    note={'anchor':key,'drive':drive(fd),'pace':pace,'strength_game_units':round(predicted_strength,2),'actual_speed_limit_kmh':round(out['SpeedLimit']*3.6,2),'assumptions':['inertia factors and axle regressions from PC fleet study','tyre/stiffness and assistance from compatible car-game anchor','not a retail DSF calibration']}
    return out,note

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('spec',type=Path);ap.add_argument('output',type=Path);args=ap.parse_args()
    profile,note=synthesize(json.loads(args.spec.read_text()))
    args.output.write_text(json.dumps(profile,indent=2)+'\n')
    print(json.dumps(note,indent=2),file=sys.stderr)
if __name__=='__main__':main()
