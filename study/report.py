"""Build the research report from checked-in measurements. Requires python-docx."""
import csv
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return list(csv.DictReader((ROOT/"study"/name).open()))


def grid(doc, headings, rows):
    table = doc.add_table(rows=1, cols=len(headings))
    table.style = "Light Shading Accent 1"
    for cell, label in zip(table.rows[0].cells, headings):
        cell.text = label
    for row in rows:
        for cell, value in zip(table.add_row().cells, row):
            cell.text = str(value)


def main():
    runs, chains, timings = map(read, ("runs.csv","chains.csv","timing.csv"))
    actual = [r for r in runs if r["group"] != "synthetic"]
    methods = ("myers","minimal","histogram","patience")
    selected = [r for r in actual if r["algorithm"]=="minimal"]
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    doc.styles["Title"].font.color.rgb = RGBColor.from_string("164A58")
    doc.add_heading("Lineage Lens", 0)
    doc.add_paragraph("Exact possible line origins through optimal text alignments", "Subtitle")
    doc.add_heading("Research question", 1)
    doc.add_paragraph(
        "When a diff chooses one alignment, how many mapped lines are actually compatible "
        "with other equally short alignments, and does uncertainty survive multiple revisions? "
        "This experiment reports candidate line positions under all minimum-edit scripts. "
        "It evaluates uncertainty, rather than identifying a historical ground truth.")
    doc.add_heading("Method", 1)
    doc.add_paragraph(
        "For each pair of snapshots, build LCS prefix and suffix tables on exact UTF-8 lines, "
        "including the final newline bit. A matching line pair is eligible iff its prefix "
        "length plus one plus suffix length equals the full LCS. An insertion possibility "
        "occurs when skipping the target line leaves LCS length unchanged at some split. "
        "For a chain of snapshots, each target inherits the union of candidate parents' "
        "possible origins, plus its own position if unmatched is possible. This marginal "
        "per-line origin set is exact under independent optimal alignments at each step.")
    doc.add_paragraph(
        "The algorithm uses quadratic time and memory per adjacent pair. The cap is "
        "12 million table cells and 2 MB per input file. Counting edit paths is a "
        "separate dynamic program whose result saturates at 2^64−1. Marginal origin sets "
        "do not encode whether separate target lines' possible origins coexist in one "
        "joint alignment. A deterministic chosen path is exposed for visual comparison.")
    doc.add_heading("Verification", 1)
    doc.add_paragraph(
        "Python enumerates every optimal monotone match embedding for 210 seeded small "
        "two-file cases. It checks all parent positions and insertion alternatives against "
        "the Rust output. In 100 independently generated triples, it composes every pair "
        "of optimal embedding choices to check all final origins. Boundary cases test "
        "empty files, last-line newline state, UTF-8 validation, input limits and "
        "browser interpretation of literal script-tag text.")
    doc.add_heading("Data and design", 1)
    doc.add_paragraph(
        "Ten source pairs comprise dataclasses.py, argparse.py, inspect.py, random.py and "
        "statistics.py in CPython 3.12.0→3.13.0, and t_list.c, t_set.c, t_string.c, "
        "quicklist.c and listpack.c in Redis 7.2.0→7.4.0. Three-step chains also use "
        "CPython 3.11.0. SHA-256 pins all 25 downloaded files. Earlier development used "
        "different Python standard-library files (graphlib, tokenize and functools). "
        "There are 48 constructed repeated-code contexts across four block lengths "
        "and three edit operations with 12 fixed-seed trials per length. These are a "
        "stress test, not a sample of real repositories.")
    doc.add_heading("Git comparisons", 1)
    doc.add_paragraph(
        "Git diff --no-index -U0 with Myers, minimal, histogram and patience is parsed "
        "from unchanged hunk gaps. Every reported mapping is independently checked for "
        "byte-equal lines. An unsupported mapping means it does not occur in any globally "
        "minimum-edit alignment, which is allowed under a heuristic Git algorithm. "
        "Ambiguous means Git chose one of several optimal origins or chose a line that "
        "could be inserted instead. A match on an ambiguous line is not labeled wrong.")
    grid(doc, ["Method","Real selected ambiguous","Extra edits vs LCS","Unsupported"],[
        (method,
         sum(int(r["git_ambiguous"]) for r in actual if r["algorithm"]==method),
         sum(int(r["git_extra_edits"]) for r in actual if r["algorithm"]==method),
         sum(int(r["unsupported"]) for r in actual if r["algorithm"]==method))
        for method in methods])
    doc.add_paragraph(
        "For minimal, 143 selected matches were on ambiguous target lines. The ten "
        "file pairs contained 368 target lines with multiple origins. Minimal and "
        "histogram achieved the global LCS count on all ten pairs. Myers used "
        "20 additional edits on the five CPython pairs and two of its chosen pairs "
        "could not occur in a globally optimal embedding. The Redis results alone "
        "do not show an improvement in edit count from switching Git strategies.")
    grid(doc, ["Pair","Target lines","Ambiguous targets","Ambiguous Git matches"],[
        (r["group"]+" / "+r["name"],r["new"],r["ambiguous"],r["git_ambiguous"])
        for r in selected])
    doc.add_heading("Ablations and repeated-code cases", 1)
    doc.add_paragraph(
        "Using only Git minimal selects one permissible predecessor, hiding alternative "
        "origins for repeated text. Computing only the second release pair misses "
        "historical uncertainty inherited from the first release transition. "
        "For the five final CPython files, 261 lines had multiple origins through "
        "3.11→3.12→3.13; their 3.12→3.13 pairwise analysis alone had "
        "174 ambiguous target lines. These quantities measure related but "
        "different scopes, so their difference is not a count of known copied lines.")
    grid(doc,["Chain","Final lines","Multiple origins","Multiple source versions","Oldest possible"],[
        (r["name"],r["final_lines"],r["multiple_origins"],
         r["multiple_versions"],r["oldest_possible"]) for r in chains])
    grid(doc,["Repeated block","Trials","Git selected ambiguous","All ambiguous targets"],[
        (block,12,
         sum(int(r["git_ambiguous"]) for r in runs if r["group"]=="synthetic" and
             r["algorithm"]=="minimal" and r["name"].startswith("repeat"+str(block)+"-")),
         sum(int(r["ambiguous"]) for r in runs if r["group"]=="synthetic" and
             r["algorithm"]=="minimal" and r["name"].startswith("repeat"+str(block)+"-")))
        for block in (2,4,8,16)])
    doc.add_paragraph(
        "The synthetic cases produce 136 ambiguous Git-selected matches out of 48 "
        "instances, despite optimal edit counts across all four Git strategies. "
        "A duplicated block has two text-identical copies but different synthetic "
        "creation histories. Neither source intent nor original copy identity "
        "can be inferred from a pair of files alone.")
    doc.add_heading("Latency and engineering tradeoff", 1)
    doc.add_paragraph(
        "Nine-run median process wall times in milliseconds. Rust creates JSON on disk; "
        "Git generates textual diff to a null output stream. Timings include process "
        "startup and parsing, but no download and no browser rendering. These workflows "
        "are deliberately distinct, so the table demonstrates interactive cost, "
        "rather than isolating the algorithm's speed. Linux Xeon VM, Rust 1.100.0, "
        "git 2.56.1; no confidence interval beyond the nine observed repetitions "
        "is claimed. The exact method is substantially slower on all these files.")
    by_name=defaultdict(dict)
    for t in timings:
        by_name[t["group"]+" / "+t["name"]][t["method"]]=t["median_ms"]
    grid(doc,["Pair","Lens (ms)","Git minimal (ms)","Git histogram (ms)"],[
        (name,vals["lens"],vals["minimal"],vals["histogram"])
        for name,vals in by_name.items()])
    doc.add_heading("Viewer and reproducibility", 1)
    doc.add_paragraph(
        "The standalone HTML report supports target-line search, filters for "
        "ambiguous and possibly new lines, and origin inspection. UI checks opened "
        "the two-file and three-file reports in a browser, verified both filters "
        "and inspected a literal script-tag payload rendered as text. The following "
        "capture is from the three-file sample.")
    doc.add_picture(str(ROOT/"docs"/"viewer.png"),width=Inches(6.25))
    doc.add_paragraph(
        "To reproduce, run cargo build --release, the Python unittest suite, "
        "python3 study/run.py and python3 study/timing.py, then install python-docx "
        "and run python3 study/report.py. Source URLs and hashes are in the manifest. "
        "Input snapshots are downloaded and not redistributed in the repository.")
    doc.add_heading("Limits", 1)
    doc.add_paragraph(
        "Minimum-edit text alignment does not capture edits, moved blocks, semantic "
        "identity, renames or the developer's intention. Whitespace and line-endings "
        "affect equality. Dependencies between possible origins of different target "
        "lines are not represented by the marginal sets. The 2 MB and 12-million-cell "
        "caps exclude large files and long histories. File selection is purposive, "
        "and results do not estimate prevalence across all code.")
    doc.add_heading("Sources", 1)
    for title,url in (
        ("CPython source","https://github.com/python/cpython"),
        ("Redis source","https://github.com/redis/redis"),
        ("Git diff algorithms","https://raw.githubusercontent.com/git/git/v2.49.0/Documentation/diff-options.adoc"),
        ("Greenberg, all LCS embeddings","https://arxiv.org/abs/cs/0211001"),
        ("BDiff, block-aware differencing","https://arxiv.org/abs/2510.21094"),
        ("Similar diff library","https://github.com/mitsuhiko/similar"),
    ):
        doc.add_paragraph(f"{title}. {url}")
    doc.save(ROOT/"docs"/"study.docx")


if __name__=="__main__":
    main()
