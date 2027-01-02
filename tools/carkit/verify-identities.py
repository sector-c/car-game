"""Verify the published names and stable internal identifiers across car specs and both handling runtimes."""
import importlib.util, json, re
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
catalog=json.loads((here/'vehicle-identities.json').read_text())
roster_path=root/'web/handling-lab/dist/js/roster.js'
native_path=root/'godot/addons/slide_car/DriverSfRoster.cs'
assert roster_path.exists()==native_path.exists(), 'Both handling rosters must exist together'
roster=json.loads(roster_path.read_text().removeprefix('export const roster = ').rstrip().removesuffix(';')) if roster_path.exists() else None
native=native_path.read_text() if native_path.exists() else None
if roster is not None: assert set(catalog)==set(roster)
assert len({item['assetStem'] for item in catalog.values()}) == len(catalog)
assert {p.name for p in (here/'cars').glob('*.py')} == {Path(item['sourceFile']).name for item in catalog.values()}
aliases=set()
for key,item in catalog.items():
    m=importlib.util.spec_from_file_location('car_'+key,here/item['sourceFile'])
    car=importlib.util.module_from_spec(m);m.loader.exec_module(car)
    s=car.SPEC
    assert s['model_key']==key
    assert s['asset_stem']==item['assetStem']==Path(item['sourceFile']).stem
    for path in [item['legacySourceFile'], *item.get('sourceAliases', [])]:
        alias = (here / path).resolve()
        assert not alias.exists() and alias not in aliases, f'Conflicting source alias: {path}'
        aliases.add(alias)
    assert (s['maker'],s['name'],s['display_name'])==(item['manufacturer'],item['model'],item['displayName'])
    assert s['display_name']==s['maker']+' '+s['name']
    if roster is not None:
        label=roster[key]['Label']
        assert label.startswith(item['displayName']+' (')
        native_match=re.search(r'"'+key+r'"\s*=>\s*new DriverSfSpec\s*\{(.*?)\n\s*\},',native,re.S)
        assert native_match and re.search(r'Label\s*=\s*'+re.escape(json.dumps(label)),native_match.group(1))
        assert abs(roster[key]['Wheelbase']-(s['axles'][0]-s['axles'][1])) < 1e-6
        assert abs(roster[key]['Track']-s['track']) < 1e-6
        assert abs(roster[key]['WheelRadius']-s['wheel_radius']) < 1e-6
    print(key,item['displayName'])
