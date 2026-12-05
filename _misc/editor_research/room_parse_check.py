import sys, collections
rom=open(r'V:\Solstice\_solstice.nes','rb').read()
B3=0x18010
def rd(cpu): return rom[B3+cpu-0x8000]
N=253
ptr=[rd(0x8000+i)|(rd(0x80FD+i)<<8) for i in range(N)]
def popc(x): return bin(x).count('1')
def parse(p):
    s=p; r={}
    r['pal']=[rd(p),rd(p+1),rd(p+2)]; r['size']=rd(p+3); p+=4
    n=rd(p); p+=1; r['spr']=[]
    for i in range(n): r['spr'].append([rd(p+k) for k in range(5)]); p+=5
    r['walls']=[rd(p+k) for k in range(4)]; p+=4
    r['floor']=[rd(p+k) for k in range(9)]; p+=9
    e=rd(p); p+=1; ne=popc(e&0x0F)+popc(e&0x30); r['exits']=e; p+=2*ne
    n=rd(p); p+=1; r['nb']=n; man=0
    for i in range(n):
        if rd(p+3)&0x80: p+=4
        else: p+=16; man+=1
    r['man']=man
    n=rd(p); p+=1; r['ns']=n; types=[]
    for i in range(n):
        t=rd(p+3); types.append(t); p+=16+(24 if t==4 else 0)
    r['stypes']=types
    r['len']=p-s
    return r,p
order=sorted(set(ptr))
nxt={a:(order[i+1] if i+1<len(order) else None) for i,a in enumerate(order)}
bad=0; stats=collections.Counter()
for i,a in enumerate(ptr):
    r,end=parse(a)
    gap=(nxt[a]-end) if nxt[a] else None
    if gap not in (0,None):
        bad+=1; print(f'room {i:02X} @{a:04X} end {end:04X} next {nxt[a]:04X} gap {gap}')
    stats['size',r['size']]+=1
    for w in r['walls'][2:]: stats['wallgfx',w]+=1
    for f in r['floor'][:2]: stats['floor',f]+=1
    for s in r['spr']: stats['sprid',s[0]]+=1
    for t in r['stypes']: stats['stype',t]+=1
    stats['nspr',len(r['spr'])]+=1
print('bad',bad,'unique ptrs',len(order),'last end',hex(parse(order[-1])[1]))
for k in sorted(stats): 
    if k[0] in('wallgfx','floor','stype','nspr'): print(k,stats[k])
print('distinct sprite ids',len([k for k in stats if k[0]=='sprid']))
print('max blocks', max(parse(a)[0]['nb'] for a in ptr), 'max special',max(parse(a)[0]['ns'] for a in ptr))
