import glob,re,math,collections,sys
A=collections.defaultdict(list);C=collections.defaultdict(lambda:[0]*6);X=collections.Counter()
for f in glob.glob(sys.argv[1] if len(sys.argv)>1 else '/tmp/h2h2/*.out'):
    q=f.split('/')[-1].split('.'); arm=q[0]+' v '+q[1]; s=q[2]; cur=None;P={}
    for l in open(f,errors='replace'):
        if l.startswith('H2H-PAIR'): cur=l.split()[1]
        if l.startswith('Game Result') and cur is not None:
            m=re.search(r'#(\d)#(\d) has won',l); P.setdefault(cur,[]).append(None if not m else 1-int(m[2]))
        m=re.search(r'calls=(\d+) eligible=(\d+).*timeouts=(\d+) overrides=(\d+) \(wins found=(\d+), losses avoided=(\d+)',l)
        if m:
            for i,v in enumerate(m.groups()): C[arm,s][i]+=int(v);C[arm,'ALL'][i]+=int(v)
        if 'Exception' in l: X[arm]+=1
    for v in P.values():
        if len(v)==2 and None not in v:
            A[arm,s].append(sum(v)/2);A[arm,'ALL'].append(sum(v)/2)
for k,v in sorted(A.items()):
    n=len(v);m=sum(v)/n;sd=math.sqrt(sum((x-m)**2 for x in v)/max(1,n-1)/n)
    print(k,'pairs',n,'win %.1f%% ±%.1f'%(100*m,100*sd),dict(zip('calls elig timeout ovr wins losses'.split(),C[k])))
print('exceptions',dict(X))
