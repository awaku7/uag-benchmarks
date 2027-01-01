# UAG Benchmarks

Adapters and recorded runs for measuring [UAG (Universal AI Gateway)](https://github.com/awaku7/agentcli) on public agent benchmarks.

UAG itself is benchmark-agnostic. This repository holds the thin adapter that
installs UAG into a benchmark sandbox and runs it headlessly, plus one folder
per benchmark with its pinned versions, run procedure, and result summaries.

## Benchmarks

| Benchmark | Runner | Status |
| --- | --- | --- |
| [DeepSWE v1.1](benchmarks/deepswe-v1.1/) | Pier (Harbor fork) | First target, in progress |
| Terminal-Bench 2.x | Harbor | Candidate, not started |
| SWE-bench (Verified / Pro) | Harbor | Candidate, not started |

Benchmarks are added one at a time. A new benchmark is only added after the
previous one's smoke run passes. See [docs/adding-a-benchmark.md](docs/adding-a-benchmark.md).

## Design in one paragraph

Most current coding-agent benchmarks share the Harbor task format. DeepSWE
v1.1 runs through Pier, a Harbor fork that lets an installed agent declare an
install recipe and a network allowlist so it can work in `allow_internet =
false` tasks. Terminal-Bench and the SWE-bench datasets run through Harbor
itself. So there is one UAG adapter core with thin entry points that
only absorb the import-path and API differences between the runners.
The Pier entry point (`uag_bench.pier_agent`) exists; the Harbor entry
point arrives with the first Harbor-native benchmark.

UAG runs inside the sandbox in its non-interactive form:

```sh
uag -C /app --non-interactive -M "<task instruction>"
```

Provider and model are UAG's own settings (`UAGENT_PROVIDER` /
`UAGENT_DEPNAME` plus that provider's API key), passed into the sandbox as
environment variables. The adapter never embeds a key.

## Results

Result summaries live under [results/](results/), one file per run. A score
is never recorded on its own: every entry carries the model, the UAG version,
the runner and dataset pins, the environment (Docker or Modal), the task
count or sample seed, and the date.

## License

Apache License 2.0. See [LICENSE](LICENSE).
