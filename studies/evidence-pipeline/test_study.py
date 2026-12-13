import json
from pathlib import Path
import unittest

from citation import cells
from study import deliver, plan, score

HERE = Path(__file__).resolve().parent


class PipelineReplay(unittest.TestCase):
    def test_actual_loopback_refusal_does_not_become_evidence(self):
        for case, arm in plan():
            if arm != 'refused_delivery':
                continue
            with self.subTest(case=case['block']):
                packet, receipts = deliver(case, arm, case['required'])
                self.assertEqual([x['id'] for x in packet],case['required'][:-1])
                self.assertEqual(receipts[-1],{'id':case['required'][-1],'status':429,'retryAfter':'30'})
                full, _ = deliver(case,'pinned_selection',case['required'])
                direct, no_reads = deliver(case,'direct',case['required'])
                self.assertEqual(direct,full)
                self.assertEqual(no_reads,[])

    def test_retained_outcomes_recompute(self):
        rows=json.loads((HERE/'results.json').read_bytes())
        for (case,arm), row in zip(plan(),rows,strict=True):
            self.assertEqual((case['block'],arm),(row['block'],row['arm']))
            scored=score(case,row)
            self.assertEqual(scored,{k:row[k] for k in scored})
        cases={(c[0],f):c[2] for c,f in cells()}
        citation=json.loads((HERE/'citation-results.json').read_bytes())
        self.assertEqual(set(cases),{(r['block'],r['form']) for r in citation})
        for row in citation:
            target=cases[row['block'],row['form']]
            self.assertEqual(row['delivered'],[target])
            self.assertEqual(row['supported'],row['decision']=='unknown' and row['citations']==[target])


if __name__ == '__main__':
    unittest.main()
