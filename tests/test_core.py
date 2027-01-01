from uag_bench import core


def test_install_steps_pin_the_uag_version():
    steps = core.install_steps("0.8.54")
    assert steps[0][0] == "root"
    assert steps[1][0] == "agent"
    assert "uag==0.8.54" in steps[1][1]
    assert ".uag-venv" in steps[1][1]


def test_install_steps_check_venv_support():
    # python3-venv is a separate package on Debian/Ubuntu; without the
    # ensurepip probe the root step would skip installing it and the
    # agent step's `python3 -m venv` would fail.
    root_run = core.install_steps("0.8.54")[0][1]
    assert "ensurepip" in root_run
    assert "python3-venv" in root_run


def test_base_env_enables_bash_exec_with_allowlist():
    env = core.base_env()
    assert env["UAGENT_ALLOW_BASH_EXEC"] == "1"
    assert "git" in env["UAGENT_BASH_EXEC_ALLOWLIST"].split(",")
    assert env["UAGENT_CONFIRM_TOOLS"] == "0"
    # Provider and model are resolved by the entry point, not baked in.
    assert "UAGENT_PROVIDER" not in env
    assert "UAGENT_DEPNAME" not in env


def test_inference_domains_openai():
    domains = core.inference_domains("openai")
    assert "api.openai.com" in domains
    assert "pypi.org" in domains
    assert "files.pythonhosted.org" in domains
    # Only the configured provider's endpoint is allowed.
    assert "api.anthropic.com" not in domains


def test_inference_domains_custom_base_url():
    domains = core.inference_domains("openai", "https://proxy.example.com:8443/v1")
    assert "proxy.example.com" in domains


def test_inference_domains_unknown_provider_needs_base_url():
    assert core.inference_domains("acme") == [
        "files.pythonhosted.org",
        "pypi.org",
    ]
    assert "llm.acme.example" in core.inference_domains(
        "acme", "llm.acme.example/v1"
    )


def test_run_command_captures_output_and_exit_code():
    command = core.build_run_command("Fix the bug; it's broken")
    assert "--non-interactive" in command
    assert "-C /app" in command
    assert f"> /logs/agent/{core.STDOUT_LOG}" in command
    assert f"2> /logs/agent/{core.STDERR_LOG}" in command
    assert core.EXIT_CODE_FILE in command
    # The instruction is shell-quoted, not interpolated raw.
    assert "Fix the bug; it's broken" not in command


def test_commit_safety_net():
    command = core.build_commit_safety_net_command("/app")
    assert "safe.directory=/app" in command
    assert "add -A" in command
    assert "diff --cached --quiet" in command
    assert "commit" in command
    # Never switches or creates branches: HEAD stays where the agent left it.
    assert "checkout" not in command
    assert "switch" not in command


def test_parse_usage_lines():
    text = "\n".join(
        [
            "some output",
            '[USAGE] {"round":1,"prompt":100,"completion":10,"total":110}',
            '[USAGE] {"round":2,"prompt":250,"completion":30,"total":280}',
            "[USAGE] not-json",
            '[USAGE] {"round":3,"prompt":null,"completion":5,"total":null}',
        ]
    )
    usage = core.parse_usage_lines(text)
    assert usage["input_tokens"] == 350
    assert usage["output_tokens"] == 45
    assert usage["total_tokens"] == 110 + 280 + 5
    assert usage["rounds"] == 3
    assert usage["peak_input_tokens"] == 250


def test_parse_usage_lines_empty():
    usage = core.parse_usage_lines("nothing here")
    assert usage["rounds"] == 0
    assert usage["input_tokens"] == 0


def test_estimate_cost():
    # gpt-6-luna list prices: $0.20 input / $0.75 output per 1M tokens.
    cost = core.estimate_cost_usd("openai", "gpt-6-luna", 1_000_000, 1_000_000)
    assert cost == 0.95
    assert core.estimate_cost_usd("openai", "unknown-model", 10, 10) is None
