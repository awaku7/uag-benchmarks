"""Pier entry point: run UAG as an installed agent.

Usage (from the repository root, after ``pip install -e .``)::

    pier run -p deep-swe/tasks/<task-id> \
      --agent-import-path uag_bench.pier_agent:UagAgent \
      --ae UAGENT_OPENAI_API_KEY=... \
      --ak provider=openai --ak depname=gpt-6-luna --ak uag_version=0.8.54

Configuration priority for provider and model, highest first:
``--agent-kwarg`` values, then ``--agent-env`` (``UAGENT_PROVIDER`` /
``UAGENT_DEPNAME``), then the defaults in :mod:`uag_bench.core`.
Any other ``--agent-env`` entries (API keys, base URLs) are passed to
the UAG process unchanged.
"""

from __future__ import annotations

from pathlib import Path

from pier.agents.installed.base import BaseInstalledAgent, with_prompt_template
from pier.agents.network import allowlist_from_urls
from pier.environments.base import BaseEnvironment
from pier.models.agent.context import AgentContext
from pier.models.agent.install import AgentInstallSpec, InstallStep
from pier.models.agent.network import NetworkAllowlist
from pier.models.trial.paths import EnvironmentPaths

from uag_bench import core


class UagAgent(BaseInstalledAgent):
    """UAG (Universal AI Gateway) as a Pier installed agent."""

    # v0 reports token counts and cost only; ATIF trajectory conversion
    # is added after the smoke run passes (decision, 2027-01-02).
    SUPPORTS_ATIF: bool = False

    def __init__(
        self,
        *args,
        uag_version: str | None = None,
        provider: str | None = None,
        depname: str | None = None,
        workdir: str = core.DEFAULT_WORKDIR,
        **kwargs,
    ):
        self._uag_version_kwarg = uag_version
        self._provider_kwarg = provider
        self._depname_kwarg = depname
        self._workdir = workdir
        super().__init__(*args, **kwargs)

    @staticmethod
    def name() -> str:
        return "uag"

    @property
    def _uag_version(self) -> str:
        # Pier's own version kwarg wins when given; otherwise the
        # adapter's uag_version kwarg, then the pinned default.
        return self._version or self._uag_version_kwarg or core.DEFAULT_UAG_VERSION

    def version(self) -> str | None:
        return self._uag_version

    def get_version_command(self) -> str | None:
        return core.version_command()

    def _effective(self, kwarg: str | None, env_name: str, default: str) -> str:
        if kwarg:
            return kwarg
        if value := self._get_env(env_name):
            return value
        return default

    def _effective_provider(self) -> str:
        return self._effective(
            self._provider_kwarg, "UAGENT_PROVIDER", core.DEFAULT_PROVIDER
        )

    def _effective_depname(self) -> str:
        return self._effective(
            self._depname_kwarg, "UAGENT_DEPNAME", core.DEFAULT_DEPNAME
        )

    def _base_url(self) -> str | None:
        # Provider-specific base URL variables, in the order a user
        # would set them for the configured provider.
        candidates = {
            "openai": ("OPENAI_BASE_URL", "OPENAI_API_BASE"),
            "anthropic": ("ANTHROPIC_BASE_URL",),
            "google": ("GOOGLE_GEMINI_BASE_URL",),
        }.get(self._effective_provider().lower(), ())
        for name in (*candidates, "UAGENT_BASE_URL"):
            if value := self._get_env(name):
                return value
        return None

    def network_allowlist(self) -> NetworkAllowlist:
        return allowlist_from_urls(
            [self._base_url()],
            default_domains=core.inference_domains(
                self._effective_provider(), self._base_url()
            ),
        )

    def install_spec(self) -> AgentInstallSpec:
        return AgentInstallSpec(
            agent_name=self.name(),
            version=self._uag_version,
            steps=[
                InstallStep(user=user, run=run)
                for user, run in core.install_steps(self._uag_version)
            ],
            verification_command=core.version_command(),
        )

    def _run_env(self) -> dict[str, str]:
        env = core.base_env()
        env.update(self._extra_env)
        env["UAGENT_PROVIDER"] = self._effective_provider()
        env["UAGENT_DEPNAME"] = self._effective_depname()
        return env

    @with_prompt_template
    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        env = self._run_env()
        agent_dir = EnvironmentPaths.agent_dir.as_posix()
        await self.exec_as_agent(
            environment, command=f"mkdir -p {agent_dir}", env=env
        )
        await self.exec_as_agent(
            environment,
            command=core.build_run_command(instruction, self._workdir),
            env=env,
        )
        # Grading takes only committed changes; pick up anything the
        # agent left uncommitted so a good run never scores zero on an
        # empty patch.
        await self.exec_as_agent(
            environment,
            command=core.build_commit_safety_net_command(self._workdir),
            env=env,
        )

    def populate_context_post_run(self, context: AgentContext) -> None:
        stderr_path = self.logs_dir / core.STDERR_LOG
        if not stderr_path.exists():
            self.logger.debug("No UAG stderr log at %s", stderr_path)
            return
        usage = core.parse_usage_lines(
            stderr_path.read_text(encoding="utf-8", errors="replace")
        )
        if usage["rounds"] == 0:
            self.logger.debug("No [USAGE] lines in UAG stderr log")
            return

        context.n_input_tokens = usage["input_tokens"]
        context.n_output_tokens = usage["output_tokens"]
        context.peak_context_tokens = usage["peak_input_tokens"] or None
        provider = self._effective_provider()
        depname = self._effective_depname()
        cost = core.estimate_cost_usd(
            provider, depname, usage["input_tokens"], usage["output_tokens"]
        )
        if cost is not None:
            context.cost_usd = cost

        metadata: dict[str, object] = {
            "uag_version": self._uag_version,
            "provider": provider,
            "depname": depname,
            "llm_rounds": usage["rounds"],
            "total_tokens": usage["total_tokens"],
            "cost_is_estimate": cost is not None,
        }
        exit_code_path = self.logs_dir / core.EXIT_CODE_FILE
        if exit_code_path.exists():
            metadata["uag_exit_code"] = exit_code_path.read_text(
                encoding="utf-8", errors="replace"
            ).strip()
        context.metadata = metadata
