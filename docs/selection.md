# Topic selection

Scores are judgments on a 1–5 scale. Equal weights.

|Candidate|Gap evidence|Use|Difficulty|Verification|Total|
|---|---:|---:|---:|---:|---:|
|All-optimal line origin sets across revisions|4|4|5|5|18|
|Near-optimal mapping sensitivity|3|2|4|5|14|
|Block-move-aware diff|1|5|5|4|15|

[Greenberg's LCS graph](https://arxiv.org/abs/cs/0211001) already enumerates all embeddings in output-sensitive time. This work builds on the standard prefix/suffix optimality characterization. [BDiff (2025)](https://arxiv.org/abs/2510.21094) explicitly models block moves, duplicates and line changes, then selects a mapping by a minimum edit script objective. [Git diff](https://raw.githubusercontent.com/git/git/v2.49.0/Documentation/diff-options.adoc) offers minimal, Myers, patience and histogram. [Similar](https://github.com/mitsuhiko/similar) provides multiple diff strategies and an interface for the selected edit script.

The practical distinction here is returning every possible origin and an explicit insertion alternative for each line, and preserving that uncertainty across a chain of revisions. No claim of new LCS theory or of recovering author intent. Near-optimal origin sensitivity was rejected before development because allowing even one fewer match makes virtually every surviving line optionally unmatched. A third candidate would largely reproduce BDiff's scope.

Early feasibility used graphlib, tokenize and functools changes between CPython v3.12.0 and v3.13.0. Graphlib had no differences. The latter two each had 8 ambiguous target lines among optimal embeddings. These files are development-only. Final comparison will use dataclasses, argparse, inspect, random and statistics from CPython and t_list, t_set, t_string, quicklist, listpack from Redis 7.2.0→7.4.0. Releases are pinned and files are fetched individually. The Redis samples are local experimental inputs and are not redistributed.

Falsifiable claim. A minimal diff can select an unsupported-as-unique origin for repeated unchanged text. Measure how often chosen matches belong to ambiguous lines and whether histogram sacrifices match count. Do not label ambiguous matches wrong without provenance. Synthetic edits carry line identities solely to demonstrate underdetermination. Evaluate all generated cases, including the ones where all lines remain certain.

Search terms and scope included 'all optimal alignments line diff ambiguity', 'LCS all embeddings' and 'BDiff'. Direct inspection used Git's diff documentation and histogram source, Similar documentation and indexed paper passages. Full article access was requested separately.
