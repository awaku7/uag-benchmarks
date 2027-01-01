# DeepSWE v1.1

Datacurve's contamination-free benchmark of 113 original, long-horizon
software engineering tasks across 91 repositories and 5 languages
(TypeScript, Go, Python, JavaScript, Rust).

- Site: https://deepswe.datacurve.ai/
- Dataset: https://github.com/datacurve-ai/deep-swe
  pinned at commit `0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea`
- Runner: Pier (`datacurve-pier>=0.3.1,<0.4`; v1.1 requires Pier newer
  than 0.3.0 for the separate verifier environment)

## How grading works in v1.1

The agent works in its own container and must commit its work. A
`[[verifier.collect]]` hook extracts `git diff <base_commit> HEAD` as
`model.patch`, and only that patch is graded, in a fresh verifier
container. Uncommitted changes score nothing.

## Run procedure (planned)

```sh
git clone https://github.com/datacurve-ai/deep-swe
uv tool install datacurve-pier

# Smoke: a single task
pier run -p deep-swe/tasks/<task-id> \
  --agent uag_bench.pier_agent:UagAgent \
  --ae UAGENT_PROVIDER=openai --ae UAGENT_DEPNAME=gpt-6-luna \
  --ae OPENAI_API_KEY=...

# Subset: deterministic sample
pier run -p deep-swe/tasks --agent uag_bench.pier_agent:UagAgent \
  --n-tasks 10 --sample-seed 0 ...

# Full: all 113 tasks (confirm cost and time first)
pier run -p deep-swe/tasks --agent uag_bench.pier_agent:UagAgent ...
```

The exact agent flag spelling and kwargs are confirmed against
`pier run --help` when the adapter lands.

## Model

Decided 2027-01-02: OpenAI direct, `gpt-6-luna`. The network allowlist
for this configuration needs only `api.openai.com` for inference, plus
PyPI for the install step.

## Status

Adapter not implemented yet. Remaining open decisions are listed in
[docs/design.md](../../docs/design.md).
