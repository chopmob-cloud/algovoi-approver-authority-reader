"""Run the mutated inputs of break_r3.py through the reader and the example receiver.

Usage: python compare_r3.py <suite>/candidates/aeoess-approver-authority
"""
import sys,json,copy,collections,pathlib
S=sys.argv[1]; sys.path[:0]=[str(pathlib.Path(__file__).resolve().parent),S]
import reader_r3, break_r3, check
cases=json.load(open(S+'/vectors.json',encoding='utf-8'))['cases']
n=same=0; inputs={"ours":0,"theirs":0}; ours=collections.defaultdict(set); theirs=collections.defaultdict(set); boom=collections.Counter()
for c in cases:
    for p in break_r3.paths(c['input']):
        for v in break_r3.JUNK:
            x=break_r3.put(c['input'],p,v); n+=1
            a=reader_r3.evaluate(x)['decision']
            try: b=check.receive(copy.deepcopy(x))['decision']
            except Exception as e: boom[type(e).__name__]+=1; continue
            same+=a==b
            key=('.'.join('*' if isinstance(k,int) else k for k in p), 'GONE' if v is break_r3.GONE else repr(v)[:12])
            inputs['ours']+=a=='approval_applies' and b!=a; inputs['theirs']+=b=='approval_applies' and a!=b
            if a=='approval_applies' and b!=a: ours[key[0]].add(key[1]+' '+c['id'])
            if b=='approval_applies' and a!=b: theirs[key[0]].add(key[1]+' '+c['id'])
print('inputs',n,'same decision',same,'theirs raises',dict(sorted(boom.items())))
for name,d in (('ONLY OURS APPLIES',ours),('ONLY THEIRS APPLIES',theirs)):
    print(name,'inputs',inputs['ours' if d is ours else 'theirs'])
    for k,s in sorted(d.items()): print('  ',k,len(s),sorted(s)[:6])
