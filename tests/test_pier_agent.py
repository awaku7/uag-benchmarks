from pathlib import Path

from pier.models.agent.context import AgentContext

from uag_bench import core
from uag_bench.pier_agent import UagAgent


def make_agent(tmp_path: Path, **kwargs) -> UagAgent:
    kwargs.setdefault("logs_dir", tmp_path)
    return UagAgent(**kwargs)


def test_name_and_version(tmp_path):
    agent = make_agent(tmp_path)
    assert agent.name() == "uag"
    assert agent.version() == core.DEFAULT_UAG_VERSION
    agent = make_agent(tmp_path, uag_version="0.8.50")
    assert agent.version() == "0.8.50"


def test_install_spec(tmp_path):
    spec = make_agent(tmp_path, uag_version="0.8.54").install_spec()
    assert spec.agent_name == "uag"
    assert spec.version == "0.8.54"
    assert [step.user for step in spec.steps] == ["root", "agent"]
    assert "uag==0.8.54" in spec.steps[1].run


def test_network_allowlist_defaults_to_openai(tmp_path):
    domains = make_agent(tmp_path).network_allowlist().domains
    assert "api.openai.com" in domains
    assert "pypi.org" in domains


def test_network_allowlist_follows_agent_env_provider(tmp_path):
    agent = make_agent(tmp_path, extra_env={"UAGENT_PROVIDER": "anthropic"})
    domains = agent.network_allowlist().domains
    assert "api.anthropic.com" in domains
    assert "api.openai.com" not in domains


def test_network_allowlist_kwarg_wins_over_env(tmp_path):
    agent = make_agent(
        tmp_path,
        provider="openai",
        extra_env={"UAGENT_PROVIDER": "anthropic"},
    )
    assert "api.openai.com" in agent.network_allowlist().domains


def test_run_env_priority(tmp_path):
    agent = make_agent(
        tmp_path,
        depname="gpt-6-luna",
        extra_env={"UAGENT_DEPNAME": "other-model", "OPENAI_API_KEY": "sk-test"},
    )
    env = agent._run_env()
    assert env["UAGENT_PROVIDER"] == "openai"  # default
    assert env["UAGENT_DEPNAME"] == "gpt-6-luna"  # kwarg beats --agent-env
    assert env["OPENAI_API_KEY"] == "sk-test"  # other env passes through
    assert env["UAGENT_ALLOW_BASH_EXEC"] == "1"


def test_populate_context_post_run(tmp_path):
    (tmp_path / core.STDERR_LOG).write_text(
        '[USAGE] {"round":1,"prompt":1000,"completion":100,"total":1100}\n'
        '[USAGE] {"round":2,"prompt":3000,"completion":200,"total":3200}\n'
    )
    (tmp_path / core.EXIT_CODE_FILE).write_text("0\n")
    agent = make_agent(tmp_path)
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert context.n_input_tokens == 4000
    assert context.n_output_tokens == 300
    assert context.peak_context_tokens == 3000
    # 4000 * 0.20 + 300 * 0.75 per 1M tokens.
    assert context.cost_usd == (4000 * 0.20 + 300 * 0.75) / 1_000_000
    assert context.metadata["llm_rounds"] == 2
    assert context.metadata["uag_exit_code"] == "0"


def test_populate_context_without_log_is_a_no_op(tmp_path):
    context = AgentContext()
    make_agent(tmp_path).populate_context_post_run(context)
    assert context.is_empty()
