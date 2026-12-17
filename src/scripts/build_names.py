"""Rebuild the autocomplete list from data/autocomplete/everyday_names.txt.

    python3 scripts/build_names.py

Writes data/autocomplete/everyday_names.json and puts the same list into app/static/index.html.
Each line of the .txt is: row | keyword | Hindi | Hinglish | English | Tamil | Bengali.
The keyword must appear in that row's official text, or be "-" for a judgement call.
"""
import json,sys,collections,re,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
base=str(ROOT/'data')+'/'
S={r['id']:r for r in json.load(open(base+'schedule.json'))}
out=[];bad=[];stat=collections.Counter()
for ln in open(base+'autocomplete/everyday_names.txt',encoding='utf-8'):
    ln=ln.strip()
    if not ln or ln.startswith('#'):continue
    p=ln.split('|')
    if len(p)!=7: bad.append(('fields',ln));continue
    rid,kw,*names=p
    r=S.get(rid)
    if not r: bad.append(('no row',ln));continue
    if r.get('source','').lower().startswith('cleartax') or rid.startswith('C'): chk='secondary'
    elif kw=='-': chk='judgement'
    elif kw.lower() in r['description'].lower(): chk='checked'
    else: bad.append(('kw not in text',rid,kw,r['description'][:120]));chk='judgement'
    stat[chk]+=1
    e={'id':rid,'n':names,'r':r['rate'],'s':r['schedule'],'sn':r.get('sno'),'h':r.get('hsn'),'en':names[2],'d':r['description'],'chk':chk}
    if r.get('condition_type') in('price_per_pair','price_per_piece'):
        e['c']={'u':'pair' if r['condition_type']=='price_per_pair' else 'piece','t':r['threshold'] or 2500,'hi':r.get('rate_above') or 18}
    out.append(e)
json.dump(out,open(base+'autocomplete/everyday_names.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(out),dict(stat),'rows covered',len({e['id'] for e in out}))
for b in bad:print(b)
page=ROOT/'app'/'static'/'index.html'
h=page.read_text(encoding='utf-8')
line='const ITEMS='+json.dumps(out,ensure_ascii=False,separators=(',',':'))+';'
h2,n=re.subn(r'^const ITEMS=.*;$',lambda m:line,h,count=1,flags=re.M)
if n!=1:sys.exit('could not find the ITEMS line in app/static/index.html')
page.write_text(h2,encoding='utf-8')
print('updated',page.relative_to(ROOT))
