"""All 184 entries of the checklist in one table: counted ones with their verdict on each island, the others with the reason.  fulllist.py CHECKLIST.md NAME=label [...]"""
import sys,re,os,json
S=os.environ['COAST_WORK']+'/riv/isl/';B=json.load(open(S+'scoreboard.json'));A=[a.split('=') for a in sys.argv[2:]]
WHY={}
def why(r,*ids):
    for i in ids:WHY[i]=r
why('Needs points far closer than 5 m',58,62,67,89,109,110,111,112,117,118,119,120,121,122,123,124)
why('The engine has one height per place, so this cannot exist in it',84,113,114,115,116,133,134)
why('No rule makes it',24,66,87,155,156,104,108)
why('No seasons in the engine',27,49,105)
why('Ours can be counted. Heights alone do not show it on real islands',21,45,47,57,61,73,75,76,90,98,100,102,107,142,166,'A02','A03','A04','A10','A11','A14','A15')
why('No survey of the sea floor for the real islands',143,144,145,'A16')
why('Needs the history of the place, which heights do not tell',25,39,40,103,106,146,147,148,149,151,152,153,154,157,'A12')
why('A view to judge by eye, not a count',158,159,160,161,162,163,164,165)
why('Counted, but never found on the real coasts used here',132)
why('No real valley used here has one',82)
why('The model does not tell sand from pebbles and boulders on a beach',130,131)
why('Countable on both sides, no counter yet',2,11,12,22,26,28,35,46,56,83,138,141,168,'A01','A06','A08','A09','A13')
E_=[];sec=None
for l in open(sys.argv[1]):
    m=re.match(r'\| \*\*(A?\d+)\*\* · (.+?) \| (.+?) \|',l)
    if m:E_.append((int(m[1]) if m[1].isdigit() else m[1],m[2],m[3]))
V={}
for n,_ in A:
    for ids,name,v,r in B.get(n,[]):
        for i in ids:V.setdefault(i,{}).setdefault(n,[]).append((name,v,r))
assert len(E_)==184,len(E_)
def word(L):
    s=[v for _,v,_ in L if v];u=sorted(set(s),key=s.index);return '–' if not s else u[0] if len(u)==1 else 'mixed: '+', '.join(u)
print('| No. | Entry | Expected | '+' | '.join(l for _,l in A)+' |\n|---|---|---|'+'---|'*len(A));miss=[]
for i,name,exp in E_:
    if i in V and any(word(V[i].get(n,[]))!='–' for n,_ in A):c=[word(V[i].get(n,[])) for n,_ in A]
    else:
        if i not in WHY:miss.append(i)
        c=['not counted: '+WHY.get(i,'?')]+['']*(len(A)-1)
    print(f'| {i} | {name} | {exp} | '+' | '.join(c)+' |')
print('\n',len([i for i,_,_ in E_ if i in V]),'counted,',len([i for i,_,_ in E_ if i not in V]),'not counted; without a reason:',miss,'; reason given though counted:',[i for i in WHY if i in V],file=sys.stderr)
