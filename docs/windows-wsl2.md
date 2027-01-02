# Running the smoke run on Windows 11 Home (WSL 2)

Japanese version: [windows-wsl2.ja.md](windows-wsl2.ja.md).

Windows 11 Home has no Hyper-V, but Docker Desktop's WSL 2 backend
covers it, and every DeepSWE task is a Linux container, so Home is
enough. Run Pier itself inside WSL 2 (Ubuntu), not in PowerShell: the
runner is POSIX-oriented, and checkouts on the WSL filesystem are much
faster and free of Windows permission quirks.

## Requirements

- Windows 11 64-bit, version 23H2 (build 22631) or newer
- Hardware virtualization enabled in BIOS/UEFI
- WSL version 2.1.5 or later
- 16 GB RAM or more (a single task container asks for 8 GB)

Note on licensing: Docker Desktop is free for personal use. Professional
use in organizations with more than 250 employees or $10M in annual
revenue requires a paid Docker subscription.

## 1. Install WSL 2

In an administrator PowerShell:

```powershell
wsl --install
```

Restart Windows, let Ubuntu finish its first-run setup (it asks for a
UNIX user name and password), then update WSL itself:

```powershell
wsl --update
wsl --version
```

## 2. Install Docker Desktop

Install Docker Desktop for Windows, start it, and accept the terms.
Then open Settings → Resources → WSL Integration and enable the Ubuntu
distribution you will work in. Inside that Ubuntu, verify:

```sh
docker run hello-world
docker ps
```

If `docker` is not found or cannot reach the daemon inside Ubuntu, the
WSL integration is off or Docker Desktop is not running.

## 3. Give WSL enough memory

A DeepSWE task container requests 8 GB. Create or edit
`C:\Users\<you>\.wslconfig` from Windows:

```ini
[wsl2]
memory=12GB
processors=4
```

Adjust to the machine: leave Windows itself at least 4 GB. Apply with
`wsl --shutdown` in PowerShell, then reopen Ubuntu.

## 4. Set up inside Ubuntu

Everything from here happens in the Ubuntu terminal, with the
repositories under your WSL home (not `/mnt/c/...`):

```sh
sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip git

git clone https://github.com/datacurve-ai/deep-swe
git clone https://github.com/awaku7/uag-benchmarks
cd uag-benchmarks
python3 -m venv .venv && .venv/bin/pip install -e .
. .venv/bin/activate

export UAGENT_OPENAI_API_KEY=...   # your key; never commit it
```

Installing this repository pulls Pier in as a dependency, and Pier
imports the adapter into its own process, so `pier` must be the one
from the activated `.venv`. A separately installed `pier` (for example
via `uv tool install`) cannot import `uag_bench` and fails with a
module-not-found error.

## 5. Smoke run

Follow the run procedure in
[benchmarks/deepswe-v1.1/README.md](../benchmarks/deepswe-v1.1/README.md)
with a single task first. The job output stays in the `jobs/` directory
of the Pier working directory; its path is printed at the end of the
run. Keep the whole job folder when reporting a failure: the adapter's
own logs are `uag.stdout.log` and `uag.stderr.log` in the trial's agent
log directory.

## Troubleshooting

- **`wsl --install` says virtualization is not enabled**: turn on Intel
  VT-x / AMD-V (SVM) in the BIOS/UEFI settings.
- **The run is extremely slow**: the repositories are probably under
  `/mnt/c`. Move them under the Ubuntu home directory.
- **`pier` cannot connect to Docker**: start Docker Desktop on Windows
  and re-check step 2.
