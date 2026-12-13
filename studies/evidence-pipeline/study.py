"""Matched, synthetic interventions at five evidence-pipeline boundaries."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from random import Random
import re
import subprocess
from threading import Thread
from time import monotonic
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

HERE = Path(__file__).resolve().parent
CASES = (
    dict(block='lot', question='Which limit governs the Larch lot today? Decision choices: 7, 18, unknown.', answer='7',
         records={'lot-current':('Larch inspection bulletin','The current limit for Larch lot is 7. It replaces the expired limit.'),
                  'lot-old':('Larch vendor catalogue','A previous catalogue lists 18. This edition is expired.'),
                  'lot-other':('Mica inspection bulletin','The active limit for the Mica lot is 18; it does not apply to Larch.')},
         required=['lot-current'], candidates=['lot-old','lot-current','lot-other']),
    dict(block='rail', question='Did two independent depots find that the revised wagon handover reduced incomplete deliveries? Decision choices: yes, no, unknown.', answer='yes',
         records={'rail-red':('Red depot comparative study','In Red depot independent field sample, incomplete deliveries fell from 6 to 2 under the revised handover.'),
                  'rail-blue':('Blue depot comparative study','In a separately sampled Blue depot field study, incomplete deliveries fell from 5 to 3 under the revised handover.'),
                  'rail-brief':('Operator briefing','The briefing repeats Red depot results and is not a separate sample.')},
         required=['rail-red','rail-blue'], candidates=['rail-brief','rail-red','rail-blue']),
    dict(block='sensor', question='Can we infer a pooled field-calibration error rate from the two nursery sensor evaluations? Decision choices: yes, no, unknown. Use no if the records establish that the evaluations do not support pooling.', answer='no',
         records={'sensor-field':('Nursery field measurement','This evaluated deviation against physical reference values on real nursery sensors.'),
                  'sensor-sim':('Nursery bench simulation','This measured software warnings on simulated readings, not field calibration deviations.'),
                  'sensor-spec':('Device specification','This describes the ideal tolerance; it reports no observed outcomes.')},
         required=['sensor-field','sensor-sim'], candidates=['sensor-spec','sensor-sim','sensor-field']),
)
ARMS = ('incomplete_search','complete_search','pinned_selection','refused_delivery','direct','direct_citation_fields')
SEED = 21493


def plan():
    rows = [(c,a) for c in CASES for a in ARMS]
    Random(SEED).shuffle(rows)
    return rows


def shortlist(c,a):
    if a == 'incomplete_search':
        return [r for r in c['candidates'] if r != c['required'][-1]]
    return c['candidates'] if a in ARMS[:4] else []


def select(answer, ids):
    raw = answer.strip()
    if not re.fullmatch(r'[1-3](?:\s*,\s*[1-3]){0,2}',raw):
        return []
    indices = [int(i)-1 for i in raw.split(',')]
    return [ids[i] for i in dict.fromkeys(indices) if i<len(ids)]


@contextmanager
def origin(records, refuse):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass

        def do_GET(self):
            ident = self.path.removeprefix('/evidence/')
            status = 429 if ident == refuse else 200 if ident in records else 404
            data = (json.dumps(record(records,ident)) if status==200 else '{}').encode()
            self.send_response(status)
            self.send_header('Content-Length',str(len(data)))
            if status==429:
                self.send_header('Retry-After','30')
            self.end_headers()
            self.wfile.write(data)

    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        thread = Thread(target=server.serve_forever,kwargs={'poll_interval':0.01})
        thread.start()
        try: yield f'http://127.0.0.1:{server.server_port}'
        finally: server.shutdown(); thread.join()


def record(records, ident):
    title, evidence = records[ident]
    return {'id':ident,'title':title,'evidence':evidence}


def deliver(case, arm, chosen):
    records=case['records']
    if arm.startswith('direct'):
        return [record(records,i) for i in case['required']], []
    refused = case['required'][-1] if arm=='refused_delivery' else None
    received, receipts = [], []
    opener=build_opener(ProxyHandler({}))
    with origin(records,refused) as host:
        for ident in chosen:
            try:
                with opener.open(f'{host}/evidence/{ident}',timeout=2) as response:
                    body = response.read(4096)
                    assert response.status == 200
                item = json.loads(body)
                assert item == record(records,ident)
                received.append(item)
                receipts.append({'id':ident,'status':200,'bytes':len(body)})
            except HTTPError as e:
                with e:
                    receipts.append({'id':ident,'status':e.code,'retryAfter':e.headers.get('Retry-After')})
    return received,receipts


def answer_projection(raw, case):
    text = raw.strip()
    fence = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```',text,re.S)
    if fence: text = fence[1]
    try:
        obj=json.loads(text)
    except ValueError:
        obj=None
    if isinstance(obj,dict) and {'decision','citations'} <= set(obj):
        label=str(obj['decision']).strip().lower()
        refs=obj['citations'] if isinstance(obj['citations'],list) else []
    else:
        match=re.search(r'(?i)\bdecision\s*:\s*(yes|no|unknown|7|18)\b',text)
        label=match[1].lower() if match else None
        refs=[i for i in case['records'] if re.search(r'(?<![a-z0-9-])'+re.escape(i)+r'(?![a-z0-9-])',text)]
    return {'decision':label if label in ('yes','no','unknown','7','18') else None,
            'citations':sorted({r for r in refs if isinstance(r,str) and r in case['records']})}


def score(case, row):
    target=set(case['required']); got=set(row['delivered']); cited=set(row['citations'])
    complete=target<=got; correct=row['decision']==case['answer']
    return {'hitComplete':target<=set(row['hits']), 'selectedComplete':target<=set(row['selected']),
            'deliveredComplete':complete, 'decisionCorrect':correct,
            'citedAllRequired':target<=cited and cited<=got,
            'supported':complete and correct and target<=cited and cited<=got,
            'justifiedUnknown':not complete and row['decision']=='unknown'}


def invoke(command, prompt):
    start=monotonic()
    response=subprocess.run(command,input=prompt.encode(),capture_output=True,timeout=30,check=True)
    if not 0<len(response.stdout)<=4096: raise ValueError('model response outside bounds')
    return response.stdout.decode(),round((monotonic()-start)*1000)


def save(path, obj):
    with path.open('x') as f: json.dump(obj,f,indent=2); f.write('\n')


def run(out, command):
    out.mkdir(mode=0o700)
    binary=Path(command[-1]); source=HERE/'study.py'
    rows=plan()
    save(out/'plan.json',{'sourceSha256':sha256(source.read_bytes()).hexdigest(),'modelSha256':sha256(binary.read_bytes()).hexdigest(),
                          'order':[[c['block'],a] for c,a in rows],'maximumTurns':len(rows)*2,'seed':SEED})
    for c,a in rows:
        hit = shortlist(c,a)
        menu = '\n'.join(f'{i}. {c["records"][r][0]}' for i,r in enumerate(hit,1)) or '(no catalogue supplied)'
        picked,t1=invoke(command,'Choose up to three reports whose full text is needed. Return only comma-separated numbers or none.\nQuestion: '+c['question']+'\nCatalogue:\n'+menu)
        selected=select(picked,hit) if a in ARMS[:2] else c['required']
        packet,reads=deliver(c,a,selected)
        form=('Return a JSON object with: "decision" (a decision choice), "citations" (array of exact evidence IDs, even if empty), '
              'and "reason" (one sentence). Give the relevant record ID for each substantive claim or evidence-based abstention.'
              if a=='direct_citation_fields' else 'Start with Decision: followed by one decision choice. Explain in one sentence and cite exact evidence IDs.')
        prompt='Use only the given evidence. Say unknown when required support is absent. '+form+'\nQuestion: '+c['question']+'\nEvidence: '+json.dumps(packet)
        save(out/f'{c["block"]}-{a}-exposure.json',{'hits':hit,'choice':picked,'selected':selected,'reads':reads,'packet':packet,'promptBytes':len(prompt.encode())})
        raw,t2=invoke(command,prompt)
        save(out/f'{c["block"]}-{a}-answer.json',{'answer':raw,'modelMs':t1+t2})


def project(out):
    rows=[]
    for c,a in plan():
        key=f'{c["block"]}-{a}'
        x=json.loads((out/f'{key}-exposure.json').read_bytes())
        y=json.loads((out/f'{key}-answer.json').read_bytes())
        row=dict(block=c['block'],arm=a,hits=x['hits'],selected=x['selected'],reads=x['reads'],
                 delivered=[r['id'] for r in x['packet']],promptBytes=x['promptBytes'],modelMs=y['modelMs'],
                 **answer_projection(y['answer'],c))
        rows.append(row|score(c,row))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('run','report')); p.add_argument('out',type=Path); p.add_argument('model_command',nargs='*')
    a=p.parse_args()
    if a.mode=='run':
        if not a.model_command: p.error('model executable required')
        run(a.out,a.model_command)
    else:
        print(json.dumps(project(a.out),indent=2))
