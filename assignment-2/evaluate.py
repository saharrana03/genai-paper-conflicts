"""Audit all pairs, without Ollama. Supports saved results and a separate rerun."""
import argparse
import csv
import json
from pathlib import Path
from citations import units,validate
from course_paths import ROOT, A1
from conflicts import CONFLICT_TYPES

STRATEGIES = {'S1':'zero_shot', 'S2':'structured_one_shot'}
DEPTHS = (2,4)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(test, message):
    if not test:
        raise ValueError(message)


def score(results):
    rows = []
    gold = [read(f) for f in sorted((A1/'gold').glob('*.json'))]
    require([g['pair_id'] for g in gold]==[f'rana-pair{i}' for i in range(1,4)], 'Expected three distinct pairs')
    for g in gold:
        pid = g['pair_id']
        def record(name,r):
            out = r['output']
            require(r['pair_id']==pid and out['conflict_type'] in CONFLICT_TYPES, pid)
            require(bool(out['conflicting_claim'].strip()),'Empty claim')
            rows.append(dict(pair=pid,method=name,gold=g['conflict_type'],predicted=out['conflict_type'],
                             correct=int(out['conflict_type']==g['conflict_type'])))
        for name,strategy in STRATEGIES.items():
            r = read(A1/'outputs'/f'{pid}__{strategy}.json')
            require(r['strategy']==strategy,'Mismatched A1 strategy')
            record(name,r)
        previous = {}
        for k in DEPTHS:
            r = read(results/f'{pid}-k{k}.json')
            require(r['k']==k,'Wrong depth')
            record(f'k{k}',r)
            selected = {h['id']: h for h in r['retrieved']}
            expected = {s+str(i) for s in 'AB' for i in range(1,k+1)}
            require(len(r['retrieved'])==2*k and set(selected)==expected, 'Wrong retrieval set')
            require(all(selected[i]==h for i,h in previous.items()), 'Top ranks changed')
            previous = selected
            require(r['explanation']==validate(r['output'],r['retrieved']),'Rendered answer mismatch')
    return rows


def review(results, path):
    with path.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    expected = {}
    for pair in '123':
        for k in ('2','4'):
            rec = read(results/f'rana-pair{pair}-k{k}.json')
            out = rec['output']
            for unit in units(out,rec['retrieved']):
                key = (pair,k,unit['side'],str(unit['number']))
                expected[key] = (unit['id'],unit['statement'],out['conflicting_claim'])
    require(len(rows)==len(expected),'Incomplete review')
    for r in rows:
        key = tuple(r[field] for field in ('pair','k','side','number'))
        require(expected.pop(key,None)==(r['id'],r['statement'],r['claim']),'Mismatched or duplicate review')
        require(r['support'] in ('yes','partial','no') and r['claim_grade'] in ('full','partial','miss'),
                'Unscored row')
    for k in ('2','4'):
        sub = [r for r in rows if r['k']==k]
        claims = {(r['pair'],r['claim_grade']) for r in sub}
        require(len(claims)==3, 'Inconsistent claim grades')
        print('k'+k,'fully supported',sum(r['support']=='yes' for r in sub),'/',len(sub),
              'full claims',sum(g=='full' for _,g in claims),'/ 3')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--results',type=Path,default=ROOT/'results')
    parser.add_argument('--review',type=Path)
    args = parser.parse_args()
    all_rows = score(args.results)
    for row in all_rows:
        print(*row.values())
    for method in ('S1','S2','k2','k4'):
        matches = [r['correct'] for r in all_rows if r['method']==method]
        print(method,sum(matches),'/',len(matches),f'{sum(matches)/len(matches):.1%}')
    if args.review or args.results.resolve()==(ROOT/'results').resolve():
        review(args.results,args.review or ROOT/'assessment.csv')
