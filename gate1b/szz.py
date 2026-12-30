"""Later bug fixes that edit lines a recent merged change added. Prints counts only."""
import json,re,sys,pathlib,collections,concurrent.futures as cf
from pairs import scan,git
FIX=re.compile(r"\bfix|\bbug|regress|\bGH-?\d+|crash|incorrect|wrong|\braise",re.I)
NOT=re.compile(r"\b(docs?|typo|lint|ruff|mypy|typing|type hint|refactor|bump|ci|chore|changelog|flaky|test)\b",re.I)
def one(r):
    cs,_=scan(r); idx={c["h"]:c for c in cs}; out=[]
    for c in cs:
        if not(c["prod"] and c["test"] and c["p"] and FIX.search(c["s"]) and not NOT.search(c["s"])) or len(c["prod"])>5: continue
        d=git(r,"diff","-U0",c["p"][0],c["h"],"--",*c["prod"]); hit=collections.Counter(); f=None
        for l in d.splitlines():
            if l.startswith("--- "): f=l[6:] if l.startswith("--- a/") else None
            m=re.match(r"@@ -(\d+)(?:,(\d+))?",l)
            if m and f:
                n=int(m[2] or 1); s=int(m[1])
                if n==0: continue
                for b in git(r,"blame","--first-parent","-l","-s",f"-L{s},+{n}",c["p"][0],"--",f).splitlines():
                    if not b.startswith("^"): hit[b.split()[0]]+=1
        for h,n in hit.most_common(1):
            a=idx.get(h)
            if a and a["prod"] and a["test"] and len(a["prod"])<=8 and a["h"]!=cs[-1]["h"]:
                kind="fix" if FIX.search(a["s"]) else "other"
                out.append(dict(first=h,second=c["h"],lines=n,share=round(n/sum(hit.values()),2),days=round((c["t"]-a["t"])/86400,1),kind=kind,first_author=a["a"]==c["a"]))
    return pathlib.Path(r).name,out
if __name__=="__main__":
    res={}
    with cf.ProcessPoolExecutor(4) as e:
        for n,o in e.map(one,sys.argv[1:]): res[n]=o; print(n,"pairs",len(o),"first was a fix",sum(x["kind"]=="fix" for x in o),"median days",sorted(x["days"] for x in o)[len(o)//2] if o else "-",flush=True)
    json.dump(res,open("szz.json","w"))
    a=[x for o in res.values() for x in o]; print("total",len(a),"fix",sum(x["kind"]=="fix" for x in a),"within 14d",sum(x["days"]<=14 for x in a))
