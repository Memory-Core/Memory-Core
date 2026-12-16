"""Emit a JSONL replay stream. Keep this controller and the scoring directory outside the model sandbox."""
from pathlib import Path
import argparse, json, sys, hashlib, re, unicodedata
from collections import Counter
folder=Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding='utf8')
def data(path):
    return [json.loads(s) for s in (folder/path).read_text(encoding='utf-8-sig').splitlines()]
def emit(action,**kwargs):
    print(json.dumps(dict(action=action,**kwargs),ensure_ascii=False),flush=True)
def open_run(run,arm,base,**extra):
    emit('reset',run=run,arm=arm,background=base,**extra)
def study(rows,batch,perspective,process):
    emit('review',batch=batch,perspective=perspective,process=process,
         messages=[{k:v for k,v in x.items() if k in ('seq','session','time','role','text')} for x in rows])
def ask(q):
    emit('ask',id=q['id'],clock=q.get('clock'),text=q['text'],read_only=True,fresh_session=True)
def normalize(t):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',t).casefold())
def audit(path,corpus):
    # Only IDs of possible collisions are printed, never any private background text.
    probes=['黑玛塔龟','110cm','108cm','目的城','肠旺面','巴西尔一世','麻风王','方升','〔代号0076f〕','切斯特顿','512 KB']
    idx={}
    for x in corpus:
        text=normalize(x['text'])
        for i in range(len(text)-53):
            idx.setdefault(text[i:i+54],set()).add(x['seq'])
    hits=Counter(); overlaps=set();counts=Counter(); fingerprint=hashlib.sha256()
    with path.open('rb') as f:
        for n,line in enumerate(f,1):
            fingerprint.update(line)
            row=json.loads(line.decode('utf-8-sig'))
            if not isinstance(row.get('text'),str) or row.get('kind','memory') not in ('memory','document','chunk'):
                raise ValueError(f'Invalid text/kind on row {n}')
            counts[row.get('kind','memory')]+=1
            t=normalize(row['text']).replace('官方升级','')
            for i,p in enumerate(probes,1):
                if normalize(p) in t:
                    hits[i]+=1
            for i in range(len(t)-53):
                match=idx.get(t[i:i+54])
                if match:overlaps.update(match)
    emit('audit',sha256=fingerprint.hexdigest(),rows=dict(counts),probe_hits=dict(hits),matching_message_seq=sorted(overlaps))
    if hits or overlaps:sys.exit(2)
def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('test',choices=['short','long','ablation','retrieval','rerank','audit'])
    arg.add_argument('--arm',help='one arm, e.g. default, native, two, sync or A, B, C, D, control')
    arg.add_argument('--background',type=Path,help='audit only, local JSONL')
    arg.add_argument('--base',choices=['empty','own','example'],default='empty')
    a=arg.parse_args()
    if a.test=='audit':
        if not a.background:arg.error('use --background FILE')
        return audit(a.background,data('long/messages.jsonl'))
    if a.background:arg.error('--background is for audit only. Use --base own for a preloaded clone.')
    groups={'short':['Unreset','Hindsight','Mem0'],'long':['default','two','sync','native'],
            'ablation':['A','B','C','D','control'],'retrieval':['A','B','C'],'rerank':['A','C']}
    arms=groups[a.test]
    if a.arm:
        if a.arm not in arms:arg.error('choose from '+', '.join(arms))
        arms=[a.arm]
    if a.test=='short':
        if a.base!='empty':arg.error('short requires an empty start')
        for k in arms:
            for s in 'AB':
                open_run(s+'-'+k,k,'empty',role=(folder/'short/role.txt').read_text(encoding='utf8'))
                study([x for x in data('short/messages.jsonl') if x['session']==s],s,'dialogue','host-default')
                for q in data('short/questions.jsonl'):
                    if q['id'].startswith(s):ask(q)
    if a.test=='long':
        for k in arms:
            open_run(k,k,a.base)
            for i in range(1,6):
                b=f'B{i}'
                study([x for x in data('long/messages.jsonl') if x['batch']==b],b,'dialogue',
                      {'default':'single','two':'two-stage'}.get(k,'native-retain'))
                for q in data('long/questions.jsonl'):
                    if q['after']==b:ask(q)
    if a.test=='ablation':
        plan=json.loads((folder/'ablation/plan.json').read_text(encoding='utf8'))
        questions={x['id']:x for x in data('ablation/questions.jsonl')}
        for i,cell in enumerate(plan['runs']+[dict(scene=j,arm='control',rep=False) for j in (1,2,3)],1):
            k=cell['arm']
            if k not in arms:continue
            scene=plan['scenes'][cell['scene']-1]
            open_run(str(i),k,'empty' if scene['background']=='empty' else a.base,
                     repeat=cell['rep'],cutoff=scene['cutoff'])
            if k!='control':
                study([x for x in data('long/messages.jsonl') if x['seq'] in scene['seq']],str(cell['scene']),
                      'dialogue' if k in ('A','B') else 'archive','single' if k in ('A','C') else 'two-stage')
            for code in scene['questions']:ask(questions[code])
    if a.test=='retrieval':
        if a.base!='own':arg.error('retrieval requires a shared history, use --base own')
        for x in data('checks/retrieval.jsonl'):
            if x['arm'] in arms:
                open_run(str(x['question'])+x['arm'],x['arm'],'own')
                ask(dict(id=str(x['question']),text=x['prompt']))
    if a.test=='rerank':
        rows=data('checks/rerank.jsonl')
        for k in arms:
            for name in dict.fromkeys(x['scene'] for x in rows):
                batch=[x for x in rows if x['scene']==name]
                emit('rerank',arm=k,model=batch[0][k]['model'],scene=name,query=batch[0]['query'],documents=[x['text'] for x in batch])
if __name__=='__main__':
    main()
