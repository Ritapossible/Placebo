import subprocess,json,sys,concurrent.futures as cf
R="pandas-dev/pandas pydantic/pydantic pytest-dev/pytest sympy/sympy pylint-dev/pylint pallets/click psf/black pydata/xarray tobymao/sqlglot sqlfluff/sqlfluff networkx/networkx conan-io/conan Textualize/textual marshmallow-code/marshmallow python-attrs/attrs".split()
def q(s,page=1):
    r=subprocess.run(["gh","api","-X","GET","search/issues","-f","q="+s,"-f","per_page=100","-f",f"page={page}"],capture_output=True,text=True)
    assert r.returncode==0,r.stderr[:200]
    return json.loads(r.stdout)
out=[]
for r in R:
    s=f"repo:{r} is:issue is:closed reason:completed linked:pr closed:2026-12-01..2026-12-28"
    d=q(s); items=d["items"]; p=1
    while len(items)<d["total_count"] and p<10: p+=1; items+=q(s,p)["items"]
    print(r,d["total_count"],len(items))
    out+=[dict(repo=r,number=i["number"],title=i["title"],author=i["user"]["login"],created=i["created_at"],closed=i["closed_at"],labels=[l["name"] for l in i["labels"]],body=i["body"] or "") for i in items]
json.dump(out,open("frame.json","w")); print(len(out))
