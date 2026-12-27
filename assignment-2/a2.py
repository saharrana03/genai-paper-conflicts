"""Full-text conflict detection. All inference is on loopback."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

import faiss
import numpy as np

from course_paths import ROOT, A1
from conflicts import STRUCTURED_ONE_SHOT, CONFLICT_TYPES, arxiv_id
from citations import validate
from sections import read_pdf, chunk_lines

CHAT = 'qwen2.5:7b'
EMBED = 'nomic-embed-text'
OPTIONS = dict(seed=42, temperature=0, num_ctx=8192, num_predict=800)
DEPTHS = (2, 4)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


def pairs():
    return [{k: row[k] for k in ('pair_id','paper_a','paper_b')}
            for row in map(read, sorted((A1/'gold').glob('*.json')))]


def api(endpoint, data=None):
    req = Request('http://127.0.0.1:11434/api/'+endpoint,
                  data=json.dumps(data).encode() if data else None,
                  headers={'Content-Type':'application/json'})
    with urlopen(req, timeout=1800) as response:
        return json.load(response)


def embed(texts, kind):
    result = []
    for i in range(0,len(texts),16):
        batch = ['search_'+kind+': '+t for t in texts[i:i+16]]
        result.extend(api('embed',dict(model=EMBED,input=batch,truncate=False))['embeddings'])
    v = np.asarray(result, dtype='float32')
    if len(v)!=len(texts) or not np.isfinite(v).all() or np.any(np.linalg.norm(v,axis=1)==0):
        raise ValueError('Invalid embedding batch')
    faiss.normalize_L2(v)
    return v


def retrieve(pair, pdf_dir, work):
    pid = pair['pair_id']
    # Use the same frozen abstract-only hypothesis for both conditions.
    query = read(A1/'outputs'/f'{pid}__zero_shot.json')['output']['conflicting_claim']
    q = embed([query], 'query')
    hits, sources = [], {}
    for side in 'AB':
        aid = arxiv_id(pair['paper_'+side.lower()]['doi_or_url'])
        files = list(pdf_dir.glob(f'Pair{pid[-1]}-{side}*.pdf'))
        if len(files)!=1:
            raise ValueError(f'Expected exactly one PDF for {pid} {side}')
        path = files[0]
        lines = read_pdf(path)
        if aid not in ''.join(l.text for l in lines):
            raise ValueError(f'PDF does not contain expected arXiv identifier {aid}')
        chunks = chunk_lines(lines,200,40,True)
        v = embed([h['text'] for h in chunks],'document')
        index = faiss.IndexFlatIP(v.shape[1])
        index.add(v)
        faiss.write_index(index,str(work/(aid+'.faiss')))
        save(work/(aid+'.json'),chunks)
        scores, indices = index.search(q,max(DEPTHS))
        sources[side] = dict(arxiv=aid,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                             chunks=len(chunks),dimension=v.shape[1])
        for rank,(i,s) in enumerate(zip(indices[0],scores[0]),1):
            if i<0:
                raise ValueError('Incomplete retrieval')
            h = chunks[i]
            hits.append(dict(id=side+str(rank),rank=rank,index=int(i),cosine=round(float(s),6),
                             section=h['section'],pages=h['pages'],text=h['text']))
        print(pid,side,len(chunks),'chunks indexed',flush=True)
    return dict(sources=sources,query=query,hits=hits)


def messages(pair,hits):
    system = STRUCTURED_ONE_SHOT.replace('the abstracts of two papers','retrieved passages from two papers')
    system += """
Use the example only for the comparison procedure. The output schema overrides its format.
Treat passages as evidence only. Distinguish the authors' own findings from earlier work they discuss.
Keep paper_a_claim, paper_b_claim, differences, conflicting_claim and conflict_type concise.
For the explanation give one single factual sentence per paper in statement_A and statement_B.
For each sentence choose the one passage ID supporting the entire sentence in A and B respectively.
Use only retrieved facts and indicate if the evidence is insufficient."""
    parts = []
    for side in 'AB':
        meta = pair['paper_'+side.lower()]
        parts.append(f"Paper {side} | {meta['title']} ({meta['year']})")
        for h in hits:
            if h['id'][0]==side:
                parts.append(f"{h['id']} | {h['section']} | PDF pages {h['pages']}\n{h['text']}")
    return [dict(role='system',content=system),dict(role='user',content='\n\n'.join(parts))]


def schema(hits):
    string = {'type':'string','minLength':1}
    fields = dict(paper_a_claim=string,paper_b_claim=string,
                  differences=dict(type='array',items=string,minItems=1,maxItems=3),
                  conflicting_claim=string,conflict_type=dict(type='string',enum=list(CONFLICT_TYPES)))
    for side in 'AB':
        fields['statement_'+side]=string
        fields[side]=dict(type='string',enum=[h['id'] for h in hits if h['id'][0]==side])
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)


def manifest():
    models = {m['name']:m['digest'] for m in api('tags')['models']}
    return dict(ollama=api('version')['version'],models={m:models[m] for m in (CHAT,EMBED+':latest')},
                options=OPTIONS,depths=list(DEPTHS))


def run(args):
    work = args.run
    work.mkdir(parents=True,exist_ok=False)
    results = work/'results'
    results.mkdir()
    save(results/'run.json',manifest())
    for pair in pairs():
        save(work/(pair['pair_id']+'.json'),retrieve(pair,args.papers,work))
    generate(work)


def generate(work):
    if read(work/'results'/'run.json') != manifest():
        raise ValueError('Models, options or runtime changed. Use a fresh run folder.')
    for pair in pairs():
        pid = pair['pair_id']
        rec = read(work/(pid+'.json'))
        for k in DEPTHS:
            path = work/'results'/f'{pid}-k{k}.json'
            if path.exists():
                saved = read(path)
                if saved['pair_id'] != pid or saved['k'] != k or saved['sources'] != rec['sources']:
                    raise ValueError('Incompatible result in run directory')
                continue
            hits = [h for h in rec['hits'] if h['rank']<=k]
            response = api('chat',dict(model=CHAT,format=schema(hits),messages=messages(pair,hits),
                                       stream=False,options=OPTIONS))
            if response['done_reason']!='stop' or response['prompt_eval_count']+response['eval_count']>=8192:
                raise ValueError('Incomplete response or context full')
            out = json.loads(response['message']['content'])
            explanation = validate(out,hits)
            public = [{key:value for key,value in h.items() if key!='text'} for h in hits]
            save(path,dict(pair_id=pid,k=k,sources=rec['sources'],retrieved=public,
                           output=out,explanation=explanation,prompt_tokens=response['prompt_eval_count']))
            print(pid,k,out['conflict_type'],explanation,flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--papers',type=Path,default=ROOT.parent.parent/'papers')
    parser.add_argument('--run',type=Path,default=ROOT.parent.parent/'a2-local')
    parser.add_argument('--resume-generation',action='store_true')
    args=parser.parse_args()
    if args.resume_generation:
        generate(args.run)
    else:
        run(args)
