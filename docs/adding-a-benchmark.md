# Adding a benchmark

Benchmarks are added one at a time, and only after the previous
benchmark's smoke run passes.

1. Add a folder `benchmarks/<name>/` with a README that states:
   - what the benchmark measures and how many tasks it has,
   - the runner (Pier, Harbor, or its own harness) and the exact pinned
     versions of the runner and the dataset,
   - the run procedure: smoke (1 task), subset (fixed sample seed), full,
   - anything the UAG adapter must do differently for this benchmark
     (for example a commit safety net, or a different working directory).
2. If the benchmark is Harbor-format, reuse the shared adapter core and
   add only the thin entry point it needs. A benchmark with its own
   harness gets its own adapter module; do not bend the shared core to
   fit it.
3. Run the smoke task first and record the result, even if it fails.
4. Record every run under `results/` with its full conditions (see
   `results/README.md`). A score without its conditions is not recorded.
