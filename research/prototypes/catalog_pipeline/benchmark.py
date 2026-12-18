"""Compare result sets and timings on synthetic text (not production benchmark)."""
import statistics,time,sys,json,platform,sqlite3
from pipeline import Search
from test_pipeline import record
def run(n):
    rows=[{"uid":f"r{i:07d}",**record(str(i),"release",f"架空音盤{i:07d} "+("架空仙台" if i%1000==0 else "架空東京"),keys={"catalog":f"ZZ-{i:07d}"})} for i in range(n)]
    t=time.perf_counter(); s=Search(rows); build=round(time.perf_counter()-t,3); result=[]
    for q in ("仙台","架空仙台",f"ZZ-{n//2:07d}","not-found"):
        a=s.find(q,engine="linear"); b=s.find(q,engine="hybrid")
        assert a==b,(q,len(a),len(b))
        times={}
        for engine in ("linear","hybrid"):
            ts=[]
            for _ in range(7):
                t=time.perf_counter(); s.find(q,engine=engine)
                ts.append((time.perf_counter()-t)*1000)
            times[engine]=round(statistics.median(ts),3)
        result.append({"query":q,"hits":len(a),**times})
    s.close(); return {"records":n,"build_seconds":build,"queries":result}
if __name__=="__main__":
    print(json.dumps({"python":platform.python_version(),"sqlite":sqlite3.sqlite_version,"median_ms":True,
                      "runs":[run(n) for n in (list(map(int,sys.argv[1:])) or [10000,100000])]},ensure_ascii=False,indent=2))
