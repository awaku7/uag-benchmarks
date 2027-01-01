# Results

One Markdown file per recorded run, named
`<benchmark>-<date>-<model-slug>.md`.

Every file records, without exception:

- benchmark name and version, dataset pin (commit or release),
- runner and its exact version,
- UAG version (the exact PyPI version installed in the sandbox),
- provider and model (`UAGENT_PROVIDER` / `UAGENT_DEPNAME`) and the
  reasoning effort if the provider exposes one,
- environment: Docker (host description) or Modal,
- scope: full task set, or subset with `--n-tasks` and `--sample-seed`,
  or the single task id,
- pass rate (pass@1) and the raw counts behind it,
- average cost per task and total cost when the runner reports it,
- date of the run and a link to the local job directory name
  (raw job output is not committed).

Scores from different benchmark versions, runners, or task subsets are
not comparable and are never merged into one table without their
conditions.
