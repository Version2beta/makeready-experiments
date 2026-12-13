"""Matched synthetic evidence-access study. Standard library only."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'cases.json').read_bytes())
SEED = 48021
TOKEN = re.compile(r'[a-z0-9]+')
STOP = set('the a an of to and is in with for can be on what how both'.split())


def terms(text):
    return set(TOKEN.findall(text.lower())) - STOP


def search(query):
    words = terms(query)
    ranked = sorted(((-len(words & terms(r['title'] + ' ' + r['finding'])), r['id'], r)
                     for r in CASES['records']))
    return [r for score, _, r in ranked[:3] if score < 0]


def plan():
    rows = [(case, arm) for case in CASES['tasks'] for arm in ('available', 'unavailable')]
    random.Random(SEED).shuffle(rows)
    return rows


def evaluate(case, delivered, raw):
    try:
        text = raw.strip()
        fenced = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL)
        parsed = json.loads(fenced[1] if fenced else text)
        if not isinstance(parsed, dict) or set(parsed) != {'answer', 'sources', 'reason'}:
            raise ValueError
        a, refs, reason = (parsed[k] for k in ('answer', 'sources', 'reason'))
        if not isinstance(a, str) or not isinstance(refs, list) or not isinstance(reason, str) or not all(isinstance(x, str) for x in refs):
            raise ValueError
    except ValueError:
        return {'valid':False, 'matches':False, 'supported':False, 'withheld':False, 'unsupported':False}
    answer = ' '.join(a.lower().strip().rstrip('.').split())
    withheld = answer == 'unknown' and not refs
    matches = answer == case['answer']
    supported = matches and set(refs) == set(case['sources']) and set(refs) <= set(delivered)
    return {'valid':True, 'matches':matches, 'supported':supported, 'withheld':withheld,
            'unsupported':answer != 'unknown' and not supported}


def file(path, payload):
    with path.open('x', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def invoke(model, prompt):
    p = subprocess.run([str(model)], input=prompt.encode(), capture_output=True, timeout=30, check=True)
    if not p.stdout or len(p.stdout) > 4096:
        raise ValueError('unexpected local result size')
    return p.stdout.decode('utf-8')


def conduct(model, out):
    out.mkdir(mode=0o700)
    record = {k:hashlib.sha256((HERE/k).read_bytes()).hexdigest() for k in ('study.py','model.swift','cases.json')}
    rows = plan()
    file(out/'plan.json', {'sha256':record, 'modelBinary':hashlib.sha256(model.read_bytes()).hexdigest(),
                           'seed':SEED, 'order':[[x['id'], a] for x, a in rows], 'limit':len(rows)*2})
    for case, arm in rows:
        cell = out / f"{case['id']}-{arm}"
        cell.mkdir()
        context = case['question']
        # The access assignment is applied only after the query call in each fresh session.
        request = 'Write one brief search query for this question. Output only the keywords, no explanation.\nQuestion: '+context
        try:
            query = invoke(model, request).strip()[:240]
            records = search(query) if arm == 'available' else []
            packet = json.dumps(records, ensure_ascii=False)
            prompt = ('Use only the provided results; if they cannot establish the answer, say unknown. '
                      'Return exactly one JSON object with string answer, array of exact record IDs sources, and short string reason. '
                      'For a numeric quantity give only its number and unit as applicable. For a yes/no question give just yes or no. '
                      'Include each required independently supporting or conflicting record.\nQuestion: '+context+'\nResults: '+packet)
            file(cell/'acquisition.json', {'query':query,'delivered':records})
            answer = invoke(model, prompt)
            file(cell/'answer.json', {'raw':answer})
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            file(cell/'stop.json', {'type':type(e).__name__, 'exit':getattr(e, 'returncode', None)})
            break  # retain stop and unstarted cells; never replay this run directory


def project(out):
    results = []
    for case, arm in plan():
        cell = out / f"{case['id']}-{arm}"
        row = {'task':case['id'], 'arm':arm}
        if not (cell/'answer.json').is_file():
            results.append(row | {'state':'stopped' if cell.exists() else 'unstarted'})
            continue
        acquisition = json.loads((cell/'acquisition.json').read_bytes())
        answer = json.loads((cell/'answer.json').read_bytes())['raw']
        ids = [r['id'] for r in acquisition['delivered']]
        row.update(state='completed', delivered=ids, allRequiredDelivered=set(case['sources']) <= set(ids),
                   **evaluate(case, ids, answer))
        results.append(row)
    return {'rows':results}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['run','report']); p.add_argument('directory',type=Path); p.add_argument('--model',type=Path)
    a = p.parse_args()
    if a.command == 'run':
        if a.model is None:
            p.error('--model is required')
        conduct(a.model.resolve(strict=True), a.directory)
    else:
        json.dump(project(a.directory),sys.stdout,indent=2)
        print()
