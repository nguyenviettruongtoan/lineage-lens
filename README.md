# Lineage Lens

A diff chooses one alignment when lines repeat. **Lineage Lens** calculates every possible origin of each exact unchanged line under *all* minimum-edit line alignments and carries those possibilities across a chain of revisions. A line may also be newly inserted in one optimal alignment and preserved in another.

![Lineage Lens viewer generated from the three sample revisions and checked in a browser](docs/viewer.png)

## Run locally

Install Rust 1.85+ and Python 3.10+ for tests and measurements. The app requires **no Rust dependencies**, web server, or account. Verified on Rust 1.100.0. A two-version report can be read in the terminal or saved as JSON/standalone HTML.

```sh
cargo run --release -- analyze examples/before.txt examples/after.txt
cargo run --release -- analyze examples/before.txt examples/after.txt --html report.html
cargo run --release -- chain examples/revision-1.txt examples/revision-2.txt examples/revision-3.txt --html report.html
cargo test
python3 -m unittest discover -s tests -v
```

Open `report.html` in any browser. The viewer has line search, origin inspection, and filters for ambiguous or possibly new lines. Switch back to *All lines* to see the entire final file. Run `--json report.json` instead of `--html` for a two-file machine-readable output. Each origin is `[revision index, one-based line number]`; revision indices start at zero. Selected Git-style alignment appears in terminal output alongside the complete candidate count. Output of the first example:

```text
before.txt -> after.txt | LCS=2 | edits=2 | forced=0 | ambiguous=3 | optionally new=3 | paths=3
   1 ambiguous chosen=   - parents=  1 | A
   2 ambiguous chosen=   1 parents=  2 | A
   3 ambiguous chosen=   2 parents=  1 | B
```

Here the first `A` can be inserted or inherited, while Git-style output picks just one of those possibilities. `paths` counts optimal edit paths, including distinct insertion/deletion orders, with saturation displayed as `at least 2^64 - 1`.

## Architecture

```text
UTF-8 snapshots ──► prefix + suffix LCS grids ──► exact possible parent pairs
        │                       │                            │
        │                  one chosen path         per-line origin union
        │                       │                            │
        └───────────────────────┴────────► terminal / JSON / standalone HTML
                                                           ▲
                             chain next snapshot ◄─────────┘
```

For old line *i* and new line *j* with identical bytes, it is a candidate precisely when `prefix[i][j] + 1 + suffix[i+1][j+1] == LCS`. The new line can be unmatched when some split `prefix[i][j] + suffix[i][j+1] == LCS`. The line-ending state is part of equality, including a missing final newline. The UI escapes untrusted text, with a regression test for `</script>` input. At each transition, union the possible ancestor sets of every candidate parent and add a fresh origin if the line could be unmatched. Exactness follows because any optimal prefix and suffix around a match or skip can be concatenated. Sets of possible origins remain exact through subsequent transitions since adjacent alignments can be chosen independently. Proof and bounds are in [the algorithm notes](docs/algorithm.md).

## Study

The experiment compares Git Myers, `--minimal`, histogram and patience on **10 pinned CPython and Redis source file pairs** and **48 seeded repeated-code cases**. Source snapshots download by release tag and are checked against the SHA-256 [manifest](study/digests.json). The 10 actual source files per version are experimental inputs, fetched on demand. They are not bundled. The 48 synthetic cases include block duplication, shortening and reversal at four lengths and 12 seeded trials. They are generated from scratch.

```sh
python3 study/run.py
python3 study/timing.py
python3 study/report.py
```

The last command requires `python-docx` to be installed in the Python environment. See [reproduction instructions](docs/experiment.md) for a normal virtual environment setup. [Paired results](study/runs.csv), [three-revision chains](study/chains.csv), [timings](study/timing.csv) and the [detailed Word report](docs/study.docx) are provided.

Across the 10 real file pairs, Git minimal chose **143 matches on ambiguous target lines**. It achieved optimal unchanged-line count in all 10. Histogram also achieved that count in these 10. On five three-release CPython chains, 261 final lines had more than one possible historical origin. Git Myers used 20 more insertions/deletions than the LCS bound across the five CPython pairs, while the exact analysis requires considerably more runtime than Git. A synthetic duplicated line can have different historical origins even with an optimal edit script; no text-only program can identify which copy an author intended to keep.

## Related work and limits

[Greenberg's all-LCS embeddings](https://arxiv.org/abs/cs/0211001) covers the underlying combinatorial task. Lineage Lens applies a direct prefix/suffix characterization to per-line ancestry and chains it across revisions; it makes no novelty claim for the LCS algorithm. [Git's diff options](https://raw.githubusercontent.com/git/git/v2.49.0/Documentation/diff-options.adoc) and [Similar](https://github.com/mitsuhiko/similar) produce a chosen edit script. [BDiff](https://arxiv.org/abs/2510.21094) models block moves and line changes and seeks developer-intent-like mappings. This project intentionally reports only exact unchanged-line ancestry, without inferring author intent.

The exact method uses O(mn) time and memory, with a hard limit of **12 million matrix cells** and a 2 MB per-file input cap. It is slower than Git on the tested files. It requires valid UTF-8 and compares full lines including whitespace and newlines. Edits, renames, block moves and semantic equivalence are treated as deletions and insertions. A multi-origin result exposes uncertainty; it does not prove which line moved or was copied. A unique origin can still disagree with human intent. For long repository histories, use a small sequence of selected snapshots.

MIT license. Experimental sources are attributed to CPython, Redis and Git in [the experiment notes](docs/experiment.md); no upstream source code is committed here.
