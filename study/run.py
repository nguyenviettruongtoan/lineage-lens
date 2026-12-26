"""Pinned external files and deterministic synthetic repeated-code cases."""
import csv
import hashlib
import json
import random
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"build"
BASE="https://raw.githubusercontent.com/"
FILES=[
    ("CPython","dataclasses.py","python/cpython/v3.12.0/Lib/dataclasses.py","python/cpython/v3.13.0/Lib/dataclasses.py"),
    ("CPython","argparse.py","python/cpython/v3.12.0/Lib/argparse.py","python/cpython/v3.13.0/Lib/argparse.py"),
    ("CPython","inspect.py","python/cpython/v3.12.0/Lib/inspect.py","python/cpython/v3.13.0/Lib/inspect.py"),
    ("CPython","random.py","python/cpython/v3.12.0/Lib/random.py","python/cpython/v3.13.0/Lib/random.py"),
    ("CPython","statistics.py","python/cpython/v3.12.0/Lib/statistics.py","python/cpython/v3.13.0/Lib/statistics.py"),
    ("Redis","t_list.c","redis/redis/7.2.0/src/t_list.c","redis/redis/7.4.0/src/t_list.c"),
    ("Redis","t_set.c","redis/redis/7.2.0/src/t_set.c","redis/redis/7.4.0/src/t_set.c"),
    ("Redis","t_string.c","redis/redis/7.2.0/src/t_string.c","redis/redis/7.4.0/src/t_string.c"),
    ("Redis","quicklist.c","redis/redis/7.2.0/src/quicklist.c","redis/redis/7.4.0/src/quicklist.c"),
    ("Redis","listpack.c","redis/redis/7.2.0/src/listpack.c","redis/redis/7.4.0/src/listpack.c"),
]
# A pinned digest independently verifies downloaded source material and protects
# future runs from tag movement. Populate once from confirmed observations.
DIGESTS={}
# First run records SHA-256 of the immutable upstream tags; subsequent runs
# check the committed manifest automatically.
MANIFEST=ROOT/"study"/"digests.json"
if MANIFEST.exists():
    DIGESTS=json.loads(MANIFEST.read_text())


def get(source):
    file=WORK/source.replace("/","_")
    if not file.exists():
        with urllib.request.urlopen(BASE+source,timeout=60) as response:
            file.write_bytes(response.read())
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    if source in DIGESTS and digest!=DIGESTS[source]:
        raise ValueError("digest changed for "+source)
    return file,digest


def tool(a,b):
    output=WORK/"analysis.json"
    subprocess.run([ROOT/"target/release/lineage-lens","analyze",a,b,"--json",output],check=True)
    return json.loads(output.read_text())


def git(a,b,algo):
    p=subprocess.run(["git","diff","--no-index","--no-color",
        "--diff-algorithm="+algo,"--unified=0","--",str(a),str(b)],capture_output=True,text=True)
    if p.returncode not in (0,1):
        raise RuntimeError(p.stderr)
    old_lines=a.read_text().splitlines(keepends=True)
    new_lines=b.read_text().splitlines(keepends=True)
    # Hunks describe a sequence of unchanged gaps and changed sections.
    # Count unchanged lines each tool chooses, checking the text at both endpoints.
    pairs=[]; prev_old=prev_new=0
    for match in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@",p.stdout,re.M):
        old_start=int(match.group(1))-(int(match.group(2) or 1)>0)
        new_start=int(match.group(3))-(int(match.group(4) or 1)>0)
        gap_old=old_start-prev_old;gap_new=new_start-prev_new
        if gap_old!=gap_new:
            raise ValueError("inconsistent context gap")
        pairs.extend((prev_old+i,prev_new+i) for i in range(gap_old))
        prev_old=old_start+int(match.group(2) or 1)
        prev_new=new_start+int(match.group(4) or 1)
    if len(old_lines)-prev_old!=len(new_lines)-prev_new:
        raise ValueError("inconsistent suffix")
    pairs.extend((prev_old+i,prev_new+i) for i in range(len(old_lines)-prev_old))
    if any(old_lines[i]!=new_lines[j] for i,j in pairs):
        raise ValueError("git did not preserve exact lines")
    return pairs


def case(group,name,a,b):
    data=tool(a,b)
    step=data["steps"][0]
    entries=data["lines"]
    results=[]
    for algorithm in ("myers","minimal","histogram","patience"):
        pairs=git(a,b,algorithm)
        unsupported=sum((0,i+1) not in [tuple(x) for x in entries[j]["origins"]] for i,j in pairs)
        ambig=sum(len(entries[j]["origins"])>1 for _,j in pairs)
        optional=sum(any(origin[0]==1 for origin in entries[j]["origins"]) for _,j in pairs)
        results.append(dict(group=group,name=name,algorithm=algorithm,
            old=data["revisions"][0]["lines"],new=data["revisions"][1]["lines"],
            lcs=step["lcs"],edits=step["edits"],ambiguous=step["ambiguous"],
            optional_new=step["optionalNew"],forced=step["forced"],paths=step["paths"],
            git_matches=len(pairs),git_extra_edits=2*(step["lcs"]-len(pairs)),
            git_ambiguous=ambig,git_optionally_new=optional,unsupported=unsupported))
    return results


def synthetic():
    rng=random.Random(2205)
    for repeats in (2,4,8,16):
        for trial in range(12):
            ident=[f"function task_{k}() {{ return {k}; }}" for k in range(24)]
            anchor=rng.randrange(6,18)
            block=[f"  let v = {k};" for k in range(repeats)]
            old=ident[:anchor]+block+ident[anchor:]
            operation=trial%3
            if operation==0:
                new=ident[:anchor]+block+block+ident[anchor:]
            elif operation==1:
                new=ident[:anchor]+block[1:]+ident[anchor:]
            else:
                new=ident[:anchor]+block[::-1]+ident[anchor:]
            # Distinct line IDs are known in synthetic source creation, but
            # clones have identical text, so identity isn't inferable from snapshots.
            a,b=WORK/"synthetic-old.txt",WORK/"synthetic-new.txt"
            a.write_text("\n".join(old)+"\n");b.write_text("\n".join(new)+"\n")
            yield from case("synthetic",f"repeat{repeats}-trial{trial}",a,b)


def main():
    WORK.mkdir(exist_ok=True)
    rows=[]
    observed={}
    for group,name,old,new in FILES:
        a,hash_a=get(old); b,hash_b=get(new)
        observed[old]=hash_a;observed[new]=hash_b
        rows.extend(case(group,name,a,b))
    rows.extend(synthetic())
    chain_rows=[]
    for name in ("dataclasses.py","argparse.py","inspect.py","random.py","statistics.py"):
        paths=[]
        for tag in ("v3.11.0","v3.12.0","v3.13.0"):
            source=f"python/cpython/{tag}/Lib/{name}"
            path,digest=get(source)
            observed[source]=digest
            paths.append(path)
        subprocess.run([ROOT/"target/release/lineage-lens","chain",*paths,"--html",WORK/"chain.html"],check=True)
        html=(WORK/"chain.html").read_text()
        payload=json.loads(html.split("const data = ",1)[1].split(";\n",1)[0])
        lines=payload["lines"]
        chain_rows.append(dict(name=name,final_lines=len(lines),
            step_ambiguous=sum(s["ambiguous"] for s in payload["steps"]),
            multiple_origins=sum(len(line["origins"])>1 for line in lines),
            oldest_possible=sum(any(origin[0]==0 for origin in line["origins"]) for line in lines),
            multiple_versions=sum(len({origin[0] for origin in line["origins"]})>1 for line in lines),
            max_origins=max((len(line["origins"]) for line in lines),default=0)))
    with (ROOT/"study"/"chains.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(chain_rows[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(chain_rows)
    with (ROOT/"study"/"runs.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(rows)
    (ROOT/"study"/"digests.json").write_text(json.dumps(observed,indent=2)+"\n")
    print("cases",len(rows)//4,"rows",len(rows))


if __name__=="__main__":main()
