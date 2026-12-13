from collections import Counter
import json
from pathlib import Path

root=Path(__file__).resolve().parent
load=lambda name: json.loads((root/name).read_bytes())
rows=load('assigned.json')
assert Counter(x['route'] for x in rows)=={'browser-ui':2,'native-webmcp':2,'direct-http':2}
assert all(x['matched'] and x['requests']==1 for x in rows)
for q in (2,4):
    assert len([x for x in rows if x['quantity']==q])==3
engines=load('engines.json')
assert {x['engine'] for x in engines}=={'firefox','webkit'}
for x in engines:
    assert x['capability']=={'secureContext':True,'documentModelContext':False,'navigatorModelContext':False}
    assert x['receipt']=={'method':'POST','body':{'item':'fictional-oak','quantity':3}}
print('Three assigned routes, two correct effects each; two cross-engine UI controls.')
