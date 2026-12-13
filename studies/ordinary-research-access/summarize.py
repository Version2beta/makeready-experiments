"""Recompute aggregate counts from the released author-coded cells."""
import json
from pathlib import Path
from statistics import median

rows = json.loads(Path(__file__).with_name('observations.json').read_bytes())
for arm in ('access','no_access'):
    group = [r for r in rows if r['arm']==arm]
    fields = ['targetHits','targetDelivered','reads','refusals','modelTurns','modelMs','inputBytes',
              'completeSupported','usefulPartial','completeLink','justifiedAbstention','unsupportedClaim']
    total = {k:sum(r[k] for r in group) for k in fields}
    total.update(sessions=len(group), medianWallMs=median(r['wallMs'] for r in group))
    print(arm,json.dumps(total))
