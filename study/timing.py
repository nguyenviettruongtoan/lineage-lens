"""Median wall times with cold processes, no network, current machine."""
import csv
import statistics
import subprocess
import time
from pathlib import Path
from run import ROOT,WORK,FILES

def timed(args):
    durations=[]
    for _ in range(9):
        start=time.perf_counter()
        p=subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        if p.returncode not in (0,1):
            raise ValueError(p.stderr)
        durations.append((time.perf_counter()-start)*1000)
    return round(statistics.median(durations),3)

def main():
    results=[]
    for group,name,old,new in FILES:
        a=WORK/old.replace("/","_")
        b=WORK/new.replace("/","_")
        for algo in ("lens","minimal","histogram"):
            args=[ROOT/"target/release/lineage-lens","analyze",a,b,"--json",WORK/"timed.json"] if algo=="lens" else [
                "git","diff","--no-index","--no-color","--diff-algorithm="+algo,"--",a,b]
            results.append(dict(group=group,name=name,method=algo,median_ms=timed(args)))
    with (ROOT/"study"/"timing.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(results)

if __name__=="__main__":main()
