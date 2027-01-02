# Design

Verified facts this design rests on (checked 2027-01-02).

## DeepSWE v1.1

- 113 original long-horizon tasks, 91 repositories, 5 languages
  (TypeScript, Go, Python, JavaScript, Rust). Tasks are unchanged from v1;
  v1.1 changed execution and grading only.
- Runner is [Pier](https://pypi.org/project/datacurve-pier/) (latest 0.3.1).
  v1.1 grading uses Harbor's separate verifier environment and requires
  Pier newer than 0.3.0. Dataset pin: `datacurve-ai/deep-swe` commit
  `0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea`.
- Grading: the agent works in its own container; a `[[verifier.collect]]`
  hook in each `task.toml` then runs
  `git diff --binary <base_commit> HEAD > /logs/artifacts/model.patch`, and
  that patch alone is applied and graded in a pristine verifier container
  (CTRF structured test report, `reward.json`).
- Consequence: **only committed work is graded.** Each task's
  `instruction.md` ends with "work on this in a new branch from main and
  commit everything when you are done", but the adapter must not rely on
  the model doing it: after the UAG run it checks for uncommitted changes
  and commits them as a safety net, so a good run never scores zero on an
  empty patch.
- Task limits from `task.toml`: agent timeout 10800 s, 2 CPUs, 8192 MB.
  `network_mode = "no-network"` for both agent and verifier; Pier's
  per-agent network allowlist is the only opening.

## Pier installed-agent contract (from datacurve-pier 0.3.1)

- Subclass `pier.agents.installed.base.BaseInstalledAgent`.
- `install_spec()` returns an `AgentInstallSpec` of `InstallStep`s
  (`user` is `"root"` or `"agent"`); steps also get inlined into
  Dockerfile builds, so they must be plain shell, no host paths.
- `network_allowlist()` returns a `NetworkAllowlist` of exact domains or
  leading-dot suffixes. `pier.agents.network.allowlist_from_urls` derives
  domains from base URLs.
- `run(instruction, environment, context)` executes inside the sandbox via
  `exec_as_agent` / `exec_as_root`; `CLI_FLAGS` / `ENV_VARS` descriptors map
  `--agent-kwarg` values to flags and environment variables.
- `populate_context_post_run(context)` fills token counts and cost after
  the run. `SUPPORTS_ATIF = True` opts into writing an ATIF trajectory
  (kept off for v0 by decision, see Open decisions).
- Custom agents are passed by import path:
  `pier run -p <tasks> --agent uag_bench.pier_agent:UagAgent ...`
  (Pier also accepts `--agent-import-path` in Harbor-compatible flows;
  the exact flag spelling is confirmed against `pier run --help` at
  implementation time.)

## Harbor differences

Harbor's installed-agent base is the same shape
(`harbor.agents.installed.base.BaseInstalledAgent`) but has no
`install_spec()` / `network_allowlist()` in the versions checked; install
is an async `install(environment)` method instead. The shared core
therefore exposes plain data (install shell steps, provider domains, the
run command) and each entry point translates it to its own framework.

## UAG side

- UAG is published on PyPI as the package `uag` (latest 0.8.54, checked
  2027-01-02); the sandbox install is `pip install uag==<version>`.
- Headless run: `uag -C <workdir> --non-interactive -M "<message>"` runs
  one injected message to completion and exits. This is the run mode
  chosen for the benchmarks (see Open decisions); `--inject-message-auto`
  (auto-pilot) is not used.
- Provider and model are server-side settings: `UAGENT_PROVIDER` and
  `UAGENT_DEPNAME`, plus the provider's own API key variable. There is no
  `UAGENT_MODEL` setting (nothing in UAG reads it).
- Non-interactive mode restricts shell tools: `bash_exec` is disabled
  unless `UAGENT_ALLOW_BASH_EXEC=1` is set, and then an allowlist is
  required unless one is configured. The adapter sets the UAG environment
  explicitly for the sandbox instead of inheriting whatever the host had.
- The sandbox container is created fresh per task, so UAG's state under
  the agent user's HOME cannot leak across tasks.
- Token counts come from UAG itself: in non-interactive mode each LLM
  round prints one `[USAGE] {"round":N,"prompt":N,"completion":M,
  "total":T}` JSON line to stderr (verified in the UAG source). The
  adapter captures stderr to `/logs/agent/uag.stderr.log` and sums the
  lines in `populate_context_post_run`. Cost is estimated from list
  prices (llmcapa catalog) because UAG does not report cost; the prompt
  count includes cached tokens, so the estimate is an upper bound when
  the provider discounts cache reads.
- One UAG property the benchmark measures as-is: in allowlist mode,
  `bash_exec` rejects multiline commands and shell substitution. The
  adapter's allowlist covers the usual development executables, but it
  cannot lift those structural limits.

## Network allowlist

Install needs `pypi.org` and `files.pythonhosted.org`. Inference needs
only the selected provider's API domain (for example `api.openai.com`,
`api.anthropic.com`, `generativelanguage.googleapis.com`,
`api.deepseek.com`, `openrouter.ai`), plus the hostname of a custom base
URL when one is configured. The allowlist is derived from the configured
provider and base URL, never a blanket list of every provider.

## Open decisions

In the order they will be asked:

1. ~~First model and provider for the smoke run.~~ Decided 2027-01-02:
   OpenAI direct, `gpt-6-luna` (`UAGENT_PROVIDER=openai`,
   `UAGENT_DEPNAME=gpt-6-luna`, `UAGENT_OPENAI_API_KEY`). In llmcapa this model
   has tool_search evidence and Responses API support, so UAG's OpenAI
   route uses server-side tool search for it.
2. ~~Run environment: local Docker or Modal.~~ Decided 2027-01-02:
   Docker first, on the user's own machine, for the smoke run and the
   10-task subset. Modal is revisited only when the full 113-task run is
   planned (per-task limit is 3 hours, so a full local run is slow).
   This VM has no Docker, so smoke runs happen on the user's machine.
3. ~~Trajectory scope for v0.~~ Decided 2027-01-02: minimal first.
   `populate_context_post_run` reports token counts and cost only;
   `SUPPORTS_ATIF` stays off. A full ATIF conversion of UAG's session
   record is added only after the smoke run passes.
4. ~~UAG version pinning.~~ Decided 2027-01-02: exact PyPI version per
   recorded run. The adapter takes the version as a kwarg
   (`uag_version`), defaulting to the current release (0.8.54 at the
   time of the decision); bumping it is a deliberate change, and every
   recorded result names the version it ran.
5. ~~Run mode.~~ Decided 2027-01-02: a single injected message
   (`--non-interactive -M`), measuring UAG as it is normally used.
   Auto-pilot is revisited only if the smoke run shows UAG stopping
   far too early.
6. Order of later benchmarks (Terminal-Bench and SWE-bench are the
   current candidates): deferred until the DeepSWE smoke run passes,
   by the one-at-a-time rule.

## Known constraints

- The development VM used to build this repository has no Docker and no
  Modal account configured, so sandbox smoke runs cannot be verified
  there. Adapter logic that does not need a sandbox (install spec,
  allowlist, command construction, usage parsing) is unit-tested;
  end-to-end smoke runs happen with Docker on the user's machine
  (decided 2027-01-02).
- The commit safety net runs at the end of the agent's `run()`. If Pier
  kills the run at the task's agent timeout, the net does not run and
  uncommitted work at that point is not graded.
