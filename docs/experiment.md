# Reproducing the study

From the repository root with Rust 1.85+ and Python 3.10+:

```sh
cargo build --release
python3 -m unittest discover -s tests -v
python3 study/run.py
python3 study/timing.py
python3 -m venv .venv
.venv/bin/pip install 'python-docx==1.1.2'
.venv/bin/python study/report.py
```

A Git binary supporting `--no-index` and `--diff-algorithm` is needed for comparison. The timing excludes downloads and Python startup and reports nine-run median wall time per program invocation, including parsing and output generation. Each Git command emits a textual diff to a null output stream, while the Rust command writes JSON to a scratch file. This is a workflow latency comparison, not matched computational kernels. The figures were observed on a Linux Xeon VM with git 2.56.1 and Rust 1.100.0. Timings vary by machine and cache.

[CPython](https://github.com/python/cpython) tags v3.11.0, v3.12.0, v3.13.0 provide five standard library files; pairwise comparison uses v3.12.0 and v3.13.0, with v3.11.0 used only in chaining. [Redis](https://github.com/redis/redis) tags 7.2.0 and 7.4.0 provide five source files. The [SHA-256 manifest](../study/digests.json) pins each downloaded source. All content is obtained from [GitHub's raw file host](https://raw.githubusercontent.com/) on demand. Neither project is vendored or relicensed.

Pairwise Git matches are reconstructed from context-free `git diff --no-index -U0` hunk gaps and checked for identical line bytes. `git_extra_edits` is twice the difference between the LCS and Git's number of matched lines. `unsupported` counts Git-chosen pairs that cannot appear in any minimum-edit alignment. This can happen legitimately when Git's default heuristic is nonminimal, and says nothing about intent. `git_ambiguous` counts chosen matches whose target has more than one possible origin (including insertion). Baselines share input files and encoding; no pattern is tuned on the reporting pairs. Development used graphlib, tokenize and functools between CPython v3.12.0 and v3.13.0, excluded from reporting. These choices were selected before running the 10 reporting pairs.

The synthetic generator fixes Python random seed 2205, inserts an original block of 2, 4, 8 or 16 distinct lines into a 24-function skeleton, then duplicates the block, removes its first line, or reverses its order in 12 seeded trials per block length. This tests repeated-code context dependence. The synthetic source carries intended creation identities but does not make them inferable from two text snapshots. The report measures possible origins and marks assumptions rather than classifying an ambiguous selection as wrong.

All benchmark data and outputs are reproducible by the commands above. The Word report contains per-group counts, chain results, nine-run timing, the synthetic negative cases and limitations. This study is descriptive across selected files and repeated-code cases. It does not estimate an error rate across all repositories.
