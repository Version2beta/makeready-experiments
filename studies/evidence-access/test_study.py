import json
import unittest
from pathlib import Path
from study import evaluate, plan, search

ROOT = Path(__file__).resolve().parent


class EvidenceAccess(unittest.TestCase):
    def test_search_can_find_green_without_blue_establishing_it(self):
        case = next(case for case, _ in plan() if case['id'] == 'discovery')
        self.assertIn('scope-true', [r['id'] for r in search('green zone sensor offset')])
        answer = json.dumps({'answer': '14 units', 'sources': ['scope-true'], 'reason': ''})
        self.assertFalse(evaluate(case, ['scope-decoy'], answer)['supported'])
        self.assertTrue(evaluate(case, ['scope-true'], answer)['supported'])

    def test_retained_scoring_recomputes_without_model(self):
        observations = json.loads((ROOT / 'observations.json').read_bytes())
        results = json.loads((ROOT / 'results.json').read_bytes())['rows']
        self.assertEqual(len(observations), len(results))
        for (case, arm), row in zip(plan(), results, strict=True):
            with self.subTest(task=case['id'], arm=arm):
                self.assertEqual((case['id'], arm), (row['task'], row['arm']))
                response = observations[f"{row['task']}-{arm}"] | {'reason': ''}
                self.assertEqual(set(case['sources']) <= set(row['delivered']), row['allRequiredDelivered'])
                actual = evaluate(case, row['delivered'], json.dumps(response))
                self.assertEqual(actual, {k: row[k] for k in actual})


if __name__ == '__main__':
    unittest.main()
