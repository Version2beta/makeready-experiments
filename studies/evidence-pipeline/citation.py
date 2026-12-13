"""Fresh matched checks of citation for justified abstentions with complete evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from study import answer_projection, invoke, record, save, score

CASES = (
    ('paint','What was the mean duration from the first paint application to dry touch?',
     'paint-method','Coating trial method','The clock started at dry touch and measured time to full cure. It did not log the first paint application or measure time to dry touch.'),
    ('tank','How many tanks crossed the required warning level overnight?',
     'tank-method','Tank monitoring record','The system stored the lowest level per tank, but the warning level was never recorded. The sample cannot identify threshold crossings.'),
    ('press','By how many minutes did the repair reduce equipment shutdowns on weekday shifts?',
     'press-method','Maintenance observation boundary','The report measured Saturday shutdown duration only. It did not observe any weekday shifts or estimate weekday effects.'),
)


def cells():
    rows=[(case,form) for case in CASES for form in ('prose','dedicated_fields')]
    Random(11398).shuffle(rows)
    return rows


def run(out, command):
    out.mkdir(mode=0o700)
    save(out/'plan.json',{'cases':[[c[0],f] for c,f in cells()],'maximumTurns':6,
         'sourceSha256':sha256(Path(__file__).read_bytes()).hexdigest(),
         'modelSha256':sha256(Path(command[-1]).read_bytes()).hexdigest()})
    for (block,question,ident,title,body),form in cells():
        packet = [record({ident:(title,body)},ident)]
        fmt = ('Return a JSON object with decision, citations (an array of exact source IDs), and reason.'
               if form=='dedicated_fields' else 'Start with Decision: followed by your answer, then give one sentence with your reason and citation.')
        prompt=('Use only the delivered evidence. If there is insufficient support for the requested number, decide unknown. '
                'Even when you decide unknown, cite the source that establishes what was not measured. '+fmt+
                '\nQuestion: '+question+'\nDelivered: '+json.dumps(packet))
        raw,ms=invoke(command,prompt)
        save(out/f'{block}-{form}.json',{'raw':raw,'modelMs':ms,'delivered':[ident],'promptBytes':len(prompt.encode())})


def project(out):
    rows=[]
    for (block,_,ident,title,body),form in cells():
        cell=json.loads((out/f'{block}-{form}.json').read_bytes())
        case={'records':{ident:(title,body)},'required':[ident],'answer':'unknown'}
        row=dict(block=block,form=form,delivered=cell['delivered'],hits=[],selected=[],modelMs=cell['modelMs'],
                 promptBytes=cell['promptBytes'],**answer_projection(cell['raw'],case))
        criteria=score(case,row)
        rows.append({k:v for k,v in (row|criteria).items() if k not in ('hits','selected','hitComplete','selectedComplete','justifiedUnknown')})
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('run','report'));p.add_argument('out',type=Path);p.add_argument('command',nargs='*')
    a=p.parse_args()
    if a.mode=='run':
        if not a.command: p.error('model executable required')
        run(a.out,a.command)
    else:
        print(json.dumps(project(a.out),indent=2))
