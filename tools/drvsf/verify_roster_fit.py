import json, math
from pathlib import Path
from profile_generator import synthesize, read_anchors
here=Path(__file__).resolve().parent
specs=json.loads((here/'roster-derived-specs.json').read_text())
anchors=json.loads((here/'roster-derived-anchors.json').read_text())
roster=read_anchors()
for key,spec in specs.items():
    expected,_=synthesize(spec,anchors)
    expected.update(spec.get('candidate_overrides',{}))
    actual=roster[key]
    for field,want in expected.items():
        if field=='Label': continue
        got=actual[field]
        if isinstance(want,list):
            assert len(got)==len(want) and all(math.isclose(a,b,abs_tol=1e-6) for a,b in zip(got,want)),(key,field,got,want)
        elif isinstance(want,(float,int)):
            assert math.isclose(got,want,abs_tol=1e-6),(key,field,got,want)
        else: assert got==want,(key,field,got,want)
    print(key,'reproduced from saved reference and anchor')
assert roster['kestrel']['FrontDrive']==.35 and len(roster['kestrel']['RelativeGears'])==6
assert roster['dachs']['FrontDrive']==0 and roster['vantir']['FrontDrive']==0
assert roster['pronghorn']['Redline']==5500
