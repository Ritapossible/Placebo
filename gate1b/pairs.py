"""Find first-fix / follow-up-fix pairs in a clone. Prints counts only, so the solver stays blind."""
import json,re,subprocess,sys,pathlib
def git(r,*a): return subprocess.run(["git","-C",str(r),*a],capture_output=True,text=True,errors="replace").stdout
T=re.compile(r"(^|/)(tests?|testing)(/|_)|(^|/)test_[^/]*$|conftest")
FOLLOW=re.compile(r"follow[- ]?up|regress|incomplete|still (fail|broken|crash|wrong|happen)|did(n't| not) (fully )?(fix|handle|cover)|missed|introduced (in|by)|broke[n]? (by|in|since)|caused by|after #|since #|partial(ly)? (fix|revert)",re.I)
def scan(r):
    log=git(r,"log","--first-parent","--format=%x1e%H%x1f%P%x1f%ct%x1f%an%x1f%s%x1f%b%x1f","--name-only")
    cs=[]
    for e in log.split("\x1e")[1:]:
        h,p,t,a,s,b,f=e.split("\x1f"); f=f.split()
        m=re.search(r"\(#(\d+)\)\s*$",s) or re.search(r"[Mm]erge pull request #(\d+)",s)
        cs.append(dict(h=h,p=p.split()[:1],t=int(t),a=a,s=s,b=b,files=f,pr=m and int(m[1]),
          prod=[x for x in f if x.endswith(".py") and not T.search(x)],test=[x for x in f if T.search(x)]))
    by={c["pr"]:c for c in cs if c["pr"]}; out=[]
    for c in cs:
        if not(c["prod"] and c["test"]): continue
        txt=re.sub(r"\(#\d+\)\s*$","",c["s"])+"\n"+c["b"]
        for n in {int(x) for x in re.findall(r"(?:#|pull/)(\d+)",txt)}:
            a=by.get(n)
            if a and a is not c and a["t"]<c["t"] and a["prod"] and a["test"] and set(a["prod"])&set(c["prod"]):
                out.append(dict(first=a["h"],first_pr=n,second=c["h"],days=round((c["t"]-a["t"])/86400,1),strong=bool(FOLLOW.search(txt))))
    return cs,out
if __name__=="__main__":
    res={}
    for r in sys.argv[1:]:
        cs,o=scan(r); n=pathlib.Path(r).name; res[n]=o
        print(n,"commits",len(cs),"with tests",sum(bool(c["prod"] and c["test"]) for c in cs),"pairs",len(o),"strong",sum(x["strong"] for x in o))
    json.dump(res,open("pairs.json","w"))
