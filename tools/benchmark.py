"""
>>> STORY-GUIDE  US-SSA-E06-S01 - Efficiency
Purpose:       measure wall time and peak memory of one analysis on the reference hardware.
Build:         run `ssa analyze` on tests/fixtures/scripts/long-7500.txt wrapped in a request; record results in docs/benchmarks.md.
Contract:      prints elapsed seconds and peak memory; exit 1 if above T_PROC or T_MEM.
Pattern:       standalone script.
Collaborates:  ssa.cli.
Tests:         manual run, result recorded per release.
Assumptions:   Q-15.
<<< STORY-GUIDE
"""
