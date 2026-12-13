"""Recompute stage counts and supervised transport times from anonymous rows."""
import json
from pathlib import Path

rows = json.loads(Path(__file__).with_name('observations.json').read_bytes())
for arm in ('page-one', 'continuation', 'direct'):
    group = [row for row in rows['arms'] if row['arm'] == arm]
    sums = {k: None if all(row[k] is None for row in group) else sum(row[k] for row in group)
            for k in ('requiredHits', 'requiredSelected', 'requiredDelivered', 'fullySupported', 'usefulPartial')}
    print(arm, len(group), sums)
assert all(row['exactProjectionMatch'] for row in rows['transport'])
for route in ('batch', 'serial'):
    print(route, {k:sum(row[route][k] for row in rows['transport']) for k in ('requests','supervisedMs','refusals')})
