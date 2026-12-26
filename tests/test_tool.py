import itertools
import json
import os
import random
import subprocess
import tempfile
import unittest
from pathlib import Path


BIN = Path(__file__).resolve().parents[1]/"target/release/lineage-lens"


def run(*args, code=0):
    p = subprocess.run([BIN,*map(str,args)],text=True,capture_output=True)
    assert p.returncode==code, (p.stdout,p.stderr,args)
    return p.stdout


def brute(old, new):
    # Distinct monotone matching embeddings. Equality is line equality,
    # including final newline state.
    embeddings = []
    def walk(i,j,pairs):
        if i==len(old) or j==len(new):
            embeddings.append(tuple(pairs))
            return
        walk(i+1,j,pairs)
        walk(i,j+1,pairs)
        if old[i]==new[j]:
            walk(i+1,j+1,pairs+[(i,j)])
    walk(0,0,[])
    maxlen=max(map(len,embeddings))
    return set(p for p in embeddings if len(p)==maxlen)


def write(path, lines, final=True):
    path.write_text("\n".join(lines)+("\n" if final and lines else ""))


class ToolTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a=Path(temp.name)/"a"
        self.b=Path(temp.name)/"b"
        self.c=Path(temp.name)/"c"
        self.out=Path(temp.name)/"output.json"

    def analyze(self, *paths):
        run("analyze",*paths,"--json",self.out)
        return json.loads(self.out.read_text())

    def test_oracle_all_optimal_alignments(self):
        rng=random.Random(2412)
        for _ in range(210):
            a=[rng.choice("AAB") for _ in range(rng.randrange(0,7))]
            b=[rng.choice("AAB") for _ in range(rng.randrange(0,7))]
            write(self.a,a)
            write(self.b,b)
            solution=self.analyze(self.a,self.b)
            matches=brute(a,b)
            self.assertEqual(solution["steps"][0]["lcs"],len(next(iter(matches))))
            self.assertEqual(solution["steps"][0]["edits"],len(a)+len(b)-2*len(next(iter(matches))))
            for j,line in enumerate(solution["lines"]):
                parent={i+1 for alignment in matches for i,k in alignment if j==k}
                inserted=any(j not in [k for _,k in alignment] for alignment in matches)
                expected={(0,i) for i in parent}
                if inserted:expected.add((1,j+1))
                self.assertEqual({tuple(t) for t in line["origins"]},expected)
            # Every chosen mapping must be a possible optimal embedding.
            text=run("analyze",self.a,self.b)
            self.assertIn("LCS=",text)

    def test_chain_exact_union(self):
        rng=random.Random(9001)
        for _ in range(100):
            a=[rng.choice("AAB") for _ in range(rng.randrange(0,5))]
            b=[rng.choice("AAB") for _ in range(rng.randrange(0,5))]
            c=[rng.choice("AAB") for _ in range(rng.randrange(0,5))]
            for p,lines in zip((self.a,self.b,self.c),(a,b,c)):write(p,lines)
            run("chain",self.a,self.b,self.c,"--html",self.out)
            html=self.out.read_text()
            payload=json.loads(html.split("const data = ",1)[1].split(";\n",1)[0])
            ab,bc=brute(a,b),brute(b,c)
            for j,line in enumerate(payload["lines"]):
                expected=set()
                for first in ab:
                    ancestors={v:(0,k+1) for k,v in first}
                    for second in bc:
                        intermediate={v:(ancestors.get(k,(1,k+1))) for k,v in second}
                        expected.add(intermediate.get(j,(2,j+1)))
                self.assertEqual({tuple(t) for t in line["origins"]}, expected)

    def test_escape_newline_and_empty(self):
        write(self.a,["</script>","\t\r","A"],False)
        write(self.b,["</script>","\t\r","A"],False)
        run("analyze",self.a,self.b,"--html",self.out)
        html=self.out.read_text()
        self.assertEqual(html.lower().count("</script>"),1)
        self.assertIn("\\u003c/script\\u003e",html)
        self.assertEqual(json.loads(html.split("const data = ",1)[1].split(";\n",1)[0])
                         ["lines"][-1]["newline"],False)
        self.a.write_text("")
        self.b.write_text("")
        self.assertEqual(self.analyze(self.a,self.b)["lines"],[])

    def test_limits_and_errors(self):
        self.a.write_bytes(b"\xff")
        write(self.b,["good"])
        run("analyze",self.a,self.b,code=2)
        self.a.write_bytes(b"A"*2_000_001)
        run("analyze",self.a,self.b,code=2)
        write(self.a,["A"]*4000)
        write(self.b,["A"]*4000)
        run("analyze",self.a,self.b,code=2)
        run("chain",self.a,self.b,code=2)
        run("analyze",self.a,code=2)
        write(self.b,["good"])
        run("analyze",self.b,self.b,"--json",self.out)
        self.assertEqual(self.analyze(self.b,self.b)["steps"][0]["forced"],1)


if __name__ == "__main__":
    unittest.main()
