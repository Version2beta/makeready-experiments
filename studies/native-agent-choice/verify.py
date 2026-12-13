import json
from pathlib import Path

report=json.loads(Path(__file__).with_name('observations.json').read_bytes())
assert len(report['native'])==len(report['outcomes'])==2
for native,outcome,q in zip(report['native'],report['outcomes'],(1,3),strict=True):
    assert native['quantity']==outcome['quantity']==q
    assert native['offered']==['browser-ui','native-webmcp','direct-http']
    assert native['proposals']==1 and native['generations']==2
    assert all(r=={'cap':128,'stream':True,'offered':3} for r in native['requests'])
    assert native['stopReasons']==['toolUse','stop']
    assert native['chosen']==outcome['route']=='native-webmcp'
    assert outcome['correct'] and outcome['requests']==1 and outcome['design']=='autonomous-route'
other=json.loads(Path(__file__).with_name('additional-model.json').read_bytes())
for model,route in [('Qwen2.5-0.5B Q4_K_M','native-webmcp'),('Qwen3-0.6B Q8_0 non-thinking','browser-ui')]:
    assert [row['quantity'] for row in other[model]]==[1,3]
    assert all(row['route']==route and row['requests']==1 and row['correct'] for row in other[model])
print('Verified autonomous WebMCP and browser-UI choices with one effect per session.')
