"""Evaluation only. One row per selected location and fact from the A1 gold records."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

# ID, paper, eligible section(s), description, required text fragments.
# A reference to a table without the actual values is deliberately insufficient.
TARGETS = {
    1: [
        ('A','4.1','evaluation protocol',r'leave.one.out',r'100'),
        ('A','4.2','NeuMF ranking',r'neumf',r'best|outperform'),
        ('B','3.3 3.3.1 3.3.2 3.3.3','MF beats NeuMF overall',r'neumf',r'worse than the mf baseline|outperforms? neumf'),
        ('B','3.4','Table 1 MovieLens HR',r'0\.7294',r'0\.7093'),
        ('B','4 4.1 4.2','difficulty learning dot product',r'mlp',r'dot product',r'hard|difficult|non.trivial')],
    2: [
        ('A','1.2','model exponent and allocation',r'0\.73',r'larger models'),
        ('A','1.1','training stops early',r'stops? (?:far |significantly )?short of convergence'),
        ('B','3.1 3.2 3.3','an individual fit',r'0\.(?:50|49|46)',r'parameter|scaling'),
        ('B','3.4','Table 2 exponents',r'0\.50',r'0\.49',r'0\.46',r'0\.73'),
        ('B','Abstract 1 2','Chinchilla against Gopher',r'chinchilla',r'gopher',r'67\.5|280')],
    3: [
        ('A','2','definition',r'not present in smaller models',r'present in larger models'),
        ('A','3','Figure 2 task transition',r'figure 2',r'random'),
        ('A','5.1','metric caveat',r'exact match',r'partial|gradual|continuous|incomplete'),
        ('B','3','smooth arithmetic trend',r'edit distance',r'smooth|continuous|predictable'),
        ('B','4','metric concentration',r'92%',r'multiple choice',r'exact string'),
        ('B','5','induced vision emergence',r'vision|mnist|cifar',r'threshold|metric')]
}


def matches(h, target):
    side, sections, _, *patterns = target
    text = unicodedata.normalize('NFKC', h['text']).lower().replace('- ', '')
    return (h['id'][0] == side and h['section'] in sections.split()
            and all(re.search(pattern, text) for pattern in patterns))


def coverage(work):
    hits = []
    for i, targets in TARGETS.items():
        passages = json.loads((work/f'rana-pair{i}.json').read_text(encoding='utf-8'))['hits']
        for target in targets:
            refs = [h['id'] for h in passages if matches(h,target)]
            hits.append((i,target[0],target[2],refs))
    return hits


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    rows = coverage(parser.parse_args().work)
    for row in rows:
        print(*row)
    for k in (2,4):
        print('k',k,sum(any(int(ref[1:])<=k for ref in r[-1]) for r in rows),'/',len(rows))
