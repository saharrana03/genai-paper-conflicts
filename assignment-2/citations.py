"""Render the model's own selected passage after each sentence, without changing its selection."""
import re


def split_statements(text):
    # Protect abbreviations present in these articles and decimal points.
    clean = re.sub(r'\b(et al|Fig|Eq|vs)\.',r'\1<dot>',text.strip())
    pieces = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9“"])',clean)
    return [s.replace('<dot>','.').strip() for s in pieces if s.strip()]


def units(out,hits):
    rows = []
    for side in 'AB':
        ref = out.get(side,'')
        h = next((h for h in hits if h['id']==ref and ref.startswith(side)),None)
        if h is None:
            raise ValueError('Invalid citation')
        section = h['section'] if h['section']=='Abstract' else 'Section '+h['section']
        pages = ', '.join(map(str,h['pages']))
        label = f'[Paper {side}, {section}, PDF p. {pages}, {ref}]'
        pieces = split_statements(out['statement_'+side])
        if not pieces:
            raise ValueError('Empty statement')
        for i,s in enumerate(pieces,1):
            rows.append(dict(side=side,number=i,id=ref,statement=s,label=label))
    return rows


def validate(out,hits):
    return ' '.join(row['statement'].rstrip('.')+' '+row['label']+'.' for row in units(out,hits))
