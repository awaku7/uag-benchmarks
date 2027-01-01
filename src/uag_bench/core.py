"""Framework-independent core of the UAG benchmark adapter.

Everything here is plain data and pure functions: install steps as
``(user, shell)`` pairs, network domains, environment variables, the run
command, the commit safety net, and usage accounting. The Pier entry
point (:mod:`uag_bench.pier_agent`) translates this data into Pier's
types; a Harbor entry point can do the same later without duplicating
the logic.
"""

from __future__ import annotations

import json
import re
import shlex
from urllib.parse import urlparse

# The UAG release installed in the sandbox unless overridden with the
# adapter's ``uag_version`` kwarg. Bump deliberately; every recorded run
# names the version it used.
DEFAULT_UAG_VERSION = "0.8.54"

# First recorded configuration (decided 2027-01-02). Both are overridable
# per run: provider/depname via agent kwargs, anything via --agent-env.
DEFAULT_PROVIDER = "openai"
DEFAULT_DEPNAME = "gpt-6-luna"

# Where the task repository lives in DeepSWE / Harbor task images.
DEFAULT_WORKDIR = "/app"

# Log files the run writes inside the environment. Pier downloads
# /logs/agent to the trial's agent log dir on the host, where
# populate_context_post_run reads them back.
STDOUT_LOG = "uag.stdout.log"
STDERR_LOG = "uag.stderr.log"
EXIT_CODE_FILE = "uag.exit-code.txt"

# Domains the install step needs. They are part of the runtime allowlist
# too, so the install also works when it runs under the network policy
# instead of at image build time.
PYPI_DOMAINS: tuple[str, ...] = ("pypi.org", "files.pythonhosted.org")

# Inference endpoint per UAG provider name (the value of
# UAGENT_PROVIDER). Only the configured provider's domains are allowed;
# a custom base URL adds its own hostname on top.
PROVIDER_DOMAINS: dict[str, tuple[str, ...]] = {
    "openai": ("api.openai.com",),
    "anthropic": ("api.anthropic.com",),
    "google": ("generativelanguage.googleapis.com",),
    "deepseek": ("api.deepseek.com",),
    "openrouter": ("openrouter.ai",),
    "xai": ("api.x.ai",),
    "groq": ("api.groq.com",),
    "mistral": ("api.mistral.ai",),
}

# List prices, USD per 1M tokens, as (input, output). Source: the
# llmcapa catalog (https://github.com/awaku7/llmcapa), checked
# 2027-01-02. Used only to estimate cost from UAG's [USAGE] totals;
# UAG's prompt counts include cached tokens, so the estimate is an
# upper bound when the provider discounts cache reads.
MODEL_PRICES_USD_PER_1M: dict[tuple[str, str], tuple[float, float]] = {
    ("openai", "gpt-6-luna"): (0.20, 0.75),
}

# UAG's bash_exec tool is disabled in non-interactive mode unless
# UAGENT_ALLOW_BASH_EXEC=1, and then a command allowlist is required.
# The list covers the executables a coding agent normally needs across
# the languages DeepSWE spans. Note that allowlist mode also rejects
# multiline commands and shell substitution in bash_exec; that is a
# property of UAG itself and the benchmark measures it as-is.
BASH_EXEC_ALLOWLIST = ",".join(
    [
        "awk", "basename", "bash", "bun", "bundle", "cargo", "cat", "cc",
        "cd", "chmod", "clang", "cmake", "composer", "cp", "curl", "cut",
        "date", "deno", "df", "diff", "dirname", "dotnet", "du", "echo",
        "env", "eslint", "export", "false", "file", "find", "g++", "gcc",
        "gem", "git", "go", "gradle", "grep", "gzip", "head", "id", "java",
        "jq", "kill", "ln", "ls", "make", "mkdir", "mvn", "node", "npm",
        "npx", "perl", "php", "pip", "pip3", "pnpm", "printf", "ps",
        "pwd", "pytest", "python", "python3", "rake", "readlink",
        "realpath", "rg", "rm", "ruby", "rustc", "sbt", "sed", "sh",
        "sort", "source", "sqlite3", "stat", "swift", "tail", "tar",
        "test", "timeout", "touch", "true", "tsc", "type", "uname",
        "uniq", "unzip", "uv", "virtualenv", "wc", "wget", "which",
        "whoami", "xargs", "yarn", "zip",
    ]
)


def base_env() -> dict[str, str]:
    """Environment the UAG process always runs with in a benchmark.

    Provider and model are deliberately not set here: they come from the
    adapter kwargs or from --agent-env, resolved by the entry point.
    """
    return {
        "UAGENT_ALLOW_BASH_EXEC": "1",
        "UAGENT_BASH_EXEC_ALLOWLIST": BASH_EXEC_ALLOWLIST,
        # Nobody can answer a confirmation prompt inside a benchmark.
        "UAGENT_CONFIRM_TOOLS": "0",
    }


def install_steps(uag_version: str) -> list[tuple[str, str]]:
    """Install recipe as (user, shell command) pairs.

    UAG goes into a dedicated virtualenv under the agent user's home so
    it never touches the task repository's own Python environment.
    """
    root_run = (
        "if ! command -v python3 >/dev/null 2>&1"
        " || ! command -v pip3 >/dev/null 2>&1"
        " || ! command -v git >/dev/null 2>&1"
        # Debian/Ubuntu split venv support into python3-venv: python3,
        # pip3 and git can all be present while `python3 -m venv` still
        # fails for lack of ensurepip. Probe for it explicitly.
        " || ! python3 -c 'import ensurepip' >/dev/null 2>&1; then"
        " if command -v apt-get >/dev/null 2>&1; then"
        " apt-get update && apt-get install -y python3 python3-pip python3-venv git ca-certificates;"
        " elif command -v apk >/dev/null 2>&1; then"
        " apk add --no-cache python3 py3-pip git ca-certificates;"
        " else echo 'no supported package manager for python3/pip3/git' >&2; exit 1; fi;"
        " fi"
    )
    agent_run = (
        'python3 -m venv "$HOME/.uag-venv"'
        ' && "$HOME/.uag-venv/bin/pip" install --quiet --upgrade pip'
        f' && "$HOME/.uag-venv/bin/pip" install "uag=={uag_version}"'
        ' && "$HOME/.uag-venv/bin/python" -c'
        ' "import importlib.metadata as m; print(m.version(\'uag\'))"'
    )
    return [("root", root_run), ("agent", agent_run)]


def version_command() -> str:
    """Shell command printing the installed UAG version."""
    return (
        '"$HOME/.uag-venv/bin/python" -c'
        ' "import importlib.metadata as m; print(m.version(\'uag\'))"'
    )


def inference_domains(
    provider: str, base_url: str | None = None
) -> list[str]:
    """Domains the agent may reach: PyPI plus the provider's endpoint.

    A custom base URL contributes its hostname. An unknown provider
    contributes nothing beyond PyPI, so a base URL is required for
    providers missing from PROVIDER_DOMAINS.
    """
    domains = set(PYPI_DOMAINS)
    domains.update(PROVIDER_DOMAINS.get(provider.strip().lower(), ()))
    if base_url:
        host = urlparse(
            base_url if "://" in base_url else f"https://{base_url}"
        ).hostname
        if host:
            domains.add(host.lower())
    return sorted(domains)


def build_run_command(instruction: str, workdir: str = DEFAULT_WORKDIR) -> str:
    """The headless UAG run, with output captured to the agent log dir.

    The command exits 0 even when UAG fails: the exit code is recorded
    to a file instead, so a failed run still reaches the commit safety
    net and grading.
    """
    agent_dir = "/logs/agent"
    return (
        f'"$HOME/.uag-venv/bin/uag" -C {shlex.quote(workdir)}'
        f" --non-interactive -M {shlex.quote(instruction)}"
        f" > {agent_dir}/{STDOUT_LOG} 2> {agent_dir}/{STDERR_LOG};"
        f" echo $? > {agent_dir}/{EXIT_CODE_FILE}"
    )


def build_commit_safety_net_command(workdir: str = DEFAULT_WORKDIR) -> str:
    """Commit whatever the agent left uncommitted, on the current HEAD.

    DeepSWE v1.1 grades only `git diff <base> HEAD`, so uncommitted work
    would score as an empty patch. This never switches branches: if the
    agent committed on its own branch, HEAD already points there and
    there is nothing to do.
    """
    git = f"git -c safe.directory={workdir}"
    return (
        f"(cd {shlex.quote(workdir)} && {git} add -A"
        f" && if ! {git} diff --cached --quiet; then"
        f' {git} -c user.name="UAG (benchmark)"'
        f' -c user.email="uag-benchmark@localhost"'
        f' commit -m "uag-benchmark: commit changes left uncommitted by the agent"'
        f" >/dev/null; fi) || true"
    )


_USAGE_RE = re.compile(r"^\[USAGE\] (\{.*\})$")


def parse_usage_lines(text: str) -> dict[str, int]:
    """Sum UAG's per-round [USAGE] lines from a non-interactive run.

    UAG prints one JSON line per LLM round to stderr:
    ``[USAGE] {"round":1,"prompt":N,"completion":M,"total":T}``.
    Returns input/output/total token sums, the round count, and the
    largest single-round prompt (the peak context size).
    """
    result = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "rounds": 0,
        "peak_input_tokens": 0,
    }
    for line in text.splitlines():
        match = _USAGE_RE.match(line.strip())
        if not match:
            continue
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        prompt = data.get("prompt") or 0
        completion = data.get("completion") or 0
        total = data.get("total")
        result["input_tokens"] += prompt
        result["output_tokens"] += completion
        result["total_tokens"] += total if total is not None else prompt + completion
        result["rounds"] += 1
        result["peak_input_tokens"] = max(result["peak_input_tokens"], prompt)
    return result


def estimate_cost_usd(
    provider: str,
    depname: str,
    input_tokens: int,
    output_tokens: int,
) -> float | None:
    """Estimated cost from list prices, or None for an unknown model."""
    prices = MODEL_PRICES_USD_PER_1M.get((provider.strip().lower(), depname))
    if prices is None:
        return None
    input_price, output_price = prices
    return (
        input_tokens * input_price + output_tokens * output_price
    ) / 1_000_000
