"""Build a private reading sheet. Optional rank verification embeds each query again."""
import argparse
import hashlib
from pathlib import Path
from html import escape
import faiss
import numpy as np
from citations import units
from a2 import pairs, read, validate, DEPTHS, ROOT, embed
from sections import read_pdf, chunk_lines
from evaluate import require
from evidence import coverage


def inspect(work, papers, verify_ranks=False):
    body = ['<meta charset="utf-8"><title>Private citation review</title>',
            '<style>body{max-width:840px;margin:40px auto;font:17px/1.5 Segoe UI;color:#192f45}'
            'article{padding:16px;border-top:2px solid #06746c;break-inside:avoid}'
            'blockquote{margin:8px 0;background:#eff6fa;padding:14px}label{margin-right:15px}'
            '@media print{body{font-size:10pt}}</style>',
            '<h1>Assignment 2 · Private citation review</h1>',
            '<p>For each statement open the PDF and read the quoted passage in context. '
            'Check authorship, direction, conditions and numbers. Select Full only if every factual '
            'part is supported. Print to PDF to save your decisions before closing this page.</p>']
    count = 0
    for pair in pairs():
        pid = pair['pair_id']
        rec = read(work/(pid+'.json'))
        selected = {h['id']:h for h in rec['hits']}
        if verify_ranks:
            query = embed([rec['query']], 'query')[0]
        pdf = {}
        for side,source in rec['sources'].items():
            aid = source['arxiv']
            path, = papers.glob(f'Pair{pid[-1]}-{side}*.pdf')
            pdf[side] = path.resolve().as_uri()
            require(hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256'],'Changed PDF')
            chunks = read(work/(aid+'.json'))
            require(chunk_lines(read_pdf(path),200,40,True)==chunks, 'Passages changed')
            index = faiss.read_index(str(work/(aid+'.faiss')))
            require(index.ntotal==len(chunks)==source['chunks'],'Missing vectors')
            vectors = index.reconstruct_n(0,index.ntotal)
            norms = np.linalg.norm(vectors,axis=1)
            require(np.allclose(norms,1), 'Unnormalised index')
            if verify_ranks:
                scores = vectors @ query
                for rank, idx in enumerate(np.argsort(-scores)[:max(DEPTHS)],1):
                    h = selected[side+str(rank)]
                    require(idx==h['index'] and abs(float(scores[idx])-h['cosine'])<1e-5,
                            'Independent rank or score mismatch')
            for h in selected.values():
                if h['id'][0]==side:
                    c = chunks[h['index']]
                    require(all(c[key]==h[key] for key in ('text','pages','section')), 'Passage mismatch')
        for k in DEPTHS:
            result = read(work/'results'/f'{pid}-k{k}.json')
            out = result['output']
            validate(out,result['retrieved'])
            require(result['sources']==rec['sources'],'Wrong source')
            for passage in result['retrieved']:
                require(all(selected[passage['id']][key]==v for key,v in passage.items()),'Trace mismatch')
            body.append(f'<h2>Pair {pid[-1]} · {k} passages per paper</h2>')
            for unit in units(out,result['retrieved']):
                side = unit['side']
                count += 1
                h = selected[out[side]]
                url = pdf[side]+'#page='+str(h['pages'][0])
                body.append(f'<article><b>{count}. {escape(unit["statement"])}</b>'
                            f'<p><a target="_blank" rel="noopener" href="{url}">Paper {side} · {h["section"]} · PDF pages {h["pages"]}'
                            f' · {h["id"]}</a></p><blockquote>{escape(h["text"])}</blockquote>')
                for grade in ('Full','Partial','Unsupported'):
                    body.append(f'<label><input type="radio" name="r{count}">{grade}</label>')
                body.append('</article>')
    body.append('<h2>Gold evidence checks</h2>')
    for i, side, desc, refs in coverage(work):
        body.append(f'<p>Pair {i}{side} · {desc} · {refs or "no match"}</p>')
    require(count>=12,'Incomplete check sheet')
    with (work/'Review.html').open('x',encoding='utf-8') as f:
        f.write('\n'.join(body))
    print('Verified six PDFs, indexes and generation traces. Review',count,'statements in',work/'Review.html')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    parser.add_argument('--papers',type=Path,default=ROOT.parent.parent/'papers')
    parser.add_argument('--verify-ranks', action='store_true',help='Re-embed queries locally for a NumPy check')
    args=parser.parse_args()
    inspect(args.work,args.papers,args.verify_ranks)
