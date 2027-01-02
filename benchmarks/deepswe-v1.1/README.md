# DeepSWE v1.1

Japanese version: [README.ja.md](README.ja.md).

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

## Run procedure

On Windows 11 (including Home), run everything inside WSL 2; see
[docs/windows-wsl2.md](../../docs/windows-wsl2.md) for the setup.


```sh
git clone https://github.com/datacurve-ai/deep-swe
python3 -m venv .venv && .venv/bin/pip install -e /path/to/uag-benchmarks
. .venv/bin/activate   # Pier must run from this venv: it imports the
                       # adapter in-process, and installing this
                       # repository pulls Pier in as a dependency

# Smoke: a single task
pier run -p deep-swe/tasks/<task-id> \
  --agent-import-path uag_bench.pier_agent:UagAgent \
  --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54 \
  --ae UAGENT_OPENAI_API_KEY=...

# Subset: deterministic sample
pier run -p deep-swe/tasks \
  --agent-import-path uag_bench.pier_agent:UagAgent \
  --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54 \
  --ae UAGENT_OPENAI_API_KEY=... \
  --n-tasks 10 --sample-seed 0

# Full: all 113 tasks (confirm cost and time first)
pier run -p deep-swe/tasks \
  --agent-import-path uag_bench.pier_agent:UagAgent \
  --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54 \
  --ae UAGENT_OPENAI_API_KEY=...
```

Flag spellings were confirmed against `pier run --help` in
datacurve-pier 0.3.1.

## Model

Decided 2027-01-02: OpenAI direct, `gpt-6-luna`. The network allowlist
for this configuration needs only `api.openai.com` for inference, plus
PyPI for the install step.

## Status

The Pier adapter is implemented (`src/uag_bench/`) with unit tests.
The smoke run itself is still outstanding: it needs Docker on the
user's machine (the development VM has none).
