import json,random,re,subprocess,time,sys,os
start,end=int(sys.argv[1]),int(sys.argv[2])
F=sorted(json.load(open("frame.json")),key=lambda i:(i["repo"],i["number"])); random.Random(20261230).shuffle(F)
def git(d,*a): return subprocess.run(["git","-C",f"repos/{d}",*a],capture_output=True,text=True).stdout
def q(s):
    for _ in range(4):
        r=subprocess.run(["gh","api","-X","GET","search/issues","-f","q="+s,"-f","per_page=20"],capture_output=True,text=True)
        if r.returncode==0: return json.loads(r.stdout)["items"]
        time.sleep(12)
    raise SystemExit("rate "+r.stderr[:100])
res=json.load(open("match.json")) if os.path.exists("match.json") else {}
t0=time.time()
for k in range(start,min(end,len(F))):
    if str(k) in res or time.time()-t0>100: continue
    i=F[k]; r=i["repo"]; d=r.split("/")[1]; n=i["number"]; time.sleep(1.2)
    o=dict(order=k,repo=r,number=n)
    if any("secur" in l.lower() for l in i["labels"]): o["drop"]="security"; res[k]=o; continue
    prs=[p for p in q(f'repo:{r} is:pr is:merged "{n}" in:body,title')]
    pat=re.compile(rf'(?i)\b(fix(es|ed)?|close[sd]?|resolve[sd]?)\b[:\s]*(xref\s*)?(\[?#|{re.escape(r)}#|gh-|https://github\.com/{re.escape(r)}/issues/){n}\b')
    prs=[p for p in prs if pat.search((p["title"] or "")+"\n"+(p["body"] or ""))]
    found=None
    for p in sorted(prs,key=lambda p:p["created_at"]):
        c=git(d,"log","--format=%H",f"--grep=(#{p['number']})$",f"--grep=(#{p['number']})\\b","-E").split() if 0 else git(d,"log","--format=%H","-F",f"--grep=(#{p['number']})",f"--grep=pull request #{p['number']} ").split()
        c=[x for x in c if re.search(rf"\(#{p['number']}\)|pull request #{p['number']} ",git(d,"log","-1","--format=%s",x))]
        if c: found=(p,c[-1]); break
    if not found: o["drop"]="no merged closing PR on default branch" ; res[k]=o; continue
    p,c=found; o.update(pr=p["number"],fix=c,before=git(d,"rev-parse",c+"^1").strip(),pr_opened=p["created_at"])
    fs=git(d,"diff","--name-only",o["before"],c).split()
    T=[f for f in fs if f.endswith((".py",".yml",".yaml",".txt",".data",".test",".toml",".rst",".out",".sql")) and re.search(r'(^|/)(tests?|testing)(/|_)|(^|/)test_|_test\.py$',f)]
    P=[f for f in fs if f.endswith(".py") and f not in T and not f.startswith(("doc","asv","release","script","bench","examples"))]
    if p["user"]["login"]==i["author"]: o["drop"]="same author"
    elif not P: o["drop"]="no Python product change"
    elif not any(f.endswith(".py") for f in T) and not T: o["drop"]="no test change"
    o["py_test"]=any(f.endswith(".py") for f in T)
    res[k]=o
json.dump(res,open("match.json","w"))
from collections import Counter
print(len(res),Counter(v.get("drop","OK") for v in res.values()))
