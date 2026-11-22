# Fresh Linux Development Environment Bootstrap

## 1. Purpose and support boundary

This guide rebuilds the host development environment used by the Apache Iceberg engineering playbook. It is intended for a new Ubuntu VM and records both the installation sequence and the reason for each tool.

**Validated environment:** the project has been developed and exercised on an Ubuntu Linux VMware VM with approximately 16 GB RAM. The exact Ubuntu release should be recorded with `cat /etc/os-release` when a new machine is provisioned. The commands below target Ubuntu/Debian systems using APT. They are not claimed to be tested unchanged on Fedora, RHEL, Arch, Alpine, or Linux distributions derived from Ubuntu.

The guide is a reproducible installation recipe reconstructed from the working project environment. A second clean VM has not yet been used to execute every step from beginning to end. Treat the final clean-room run as a required validation task, not as already completed evidence.

## 2. Architecture: what is installed where

Keep operating-system tools, project Python dependencies, and infrastructure separate.

```text
Ubuntu host
├── OS-managed packages
│   ├── Git, compiler/build tools, Python build libraries
│   ├── OpenJDK 17
│   └── Docker Engine + Docker Compose plugin
├── User-level tools
│   ├── pyenv -> Python 3.11.18
│   └── uv
└── Repository: iceberg-engineering-playbook
    ├── .python-version -> 3.11.18
    ├── .venv -> isolated project dependencies
    ├── pyproject.toml + uv.lock -> dependency declaration and exact resolution
    └── Docker Compose infrastructure
        ├── RustFS 1.0.4
        ├── Apache Iceberg REST fixture (pinned by image digest)
        └── Project Nessie 0.108.8 + RocksDB volume

Spark/PySpark runs locally on the host. Docker runs the infrastructure services.
```

### Why this separation matters

| Choice | Reason |
|---|---|
| Preserve Ubuntu's system Python | OS utilities may depend on the distribution-managed interpreter. Project packages must not replace or modify it. |
| pyenv for Python 3.11.18 | Selects a project-specific interpreter without changing the OS interpreter. |
| uv and repository `.venv` | Installs the declared dependencies into an isolated environment and reproduces the lockfile resolution. |
| Java 17 installed at host level | The local Spark JVM needs a compatible Java runtime and compiler toolchain. |
| Spark on the host | Keeps the initial compute environment simple and makes PySpark scripts easy to debug. |
| Docker Compose for infrastructure | Keeps RustFS and catalog services isolated from host packages and easy to start/stop. |
| RustFS instead of a paid cloud object store | Provides a local S3-compatible endpoint for repeatable POCs. |
| REST fixture and Nessie as separate experiments | Allows learning the Iceberg REST catalog protocol and Nessie versioned catalog model independently. They are not the same catalog. |
| Parquet and Iceberg format V2 | These are the approved LAB-01 table settings, not universal recommendations for every workload. |

## 3. Approved project version baseline

Do not casually upgrade one component in isolation. Check `versions/lab-01-versions.yaml` and `docs/architecture/version-matrix-and-decisions.md` before changing versions.

| Component | Project baseline |
|---|---|
| Python | 3.11.18 |
| uv | 0.13.6 observed in the working environment |
| PySpark / Spark | 3.5.9 |
| Scala binary version | 2.12 |
| Java | 17 |
| Apache Iceberg | 1.12.0 |
| RustFS | 1.0.4 |
| Project Nessie | 0.108.8 |
| REST Catalog | Apache Iceberg REST fixture, pinned by image digest in Compose |
| Iceberg format version | 2 |
| Table data format | Parquet |
| Docker Engine | 29.5.0 observed in the working environment |
| Docker Compose plugin | 5.6.1 observed in the working environment |

Some host tools (APT packages, Docker Engine, Compose, pyenv) can receive security or maintenance updates. Record the actual installed versions in the environment inventory. The application compatibility baseline above must remain unchanged unless a deliberate architecture decision is made.

## 4. Before installing anything: inspect the new VM

Run:

```bash
cat /etc/os-release
uname -a
uname -m
nproc
free -h
df -h /
```

Why:
- `/etc/os-release` identifies the distribution and release. APT instructions are intended for Ubuntu/Debian.
- `uname -m` identifies CPU architecture, which matters for downloaded binaries and container images.
- `nproc` and `free -h` show available CPU and memory.
- `df -h /` checks available disk space for Python builds, virtual environments, Docker images, and table data.

The reference VM has approximately 16 GB RAM. This is a practical learning target, not a formal minimum guaranteed for every future lab.

Update package indexes and apply available OS updates:

```bash
sudo apt update
sudo apt upgrade
```

Why: install from the current package index and apply distribution security/bug fixes before building the development toolchain. Review package changes before confirming the upgrade.

## 5. Install Git, compiler tools, and Python build dependencies

Install the base tools:

```bash
sudo apt install -y \
  git curl wget ca-certificates gnupg \
  build-essential make gcc \
  zlib1g-dev libssl-dev libbz2-dev libreadline-dev \
  libsqlite3-dev libncurses-dev xz-utils tk-dev \
  libxml2-dev libxmlsec1-dev libffi-dev liblzma-dev \
  libgdbm-dev libnss3-dev uuid-dev
```

What these packages do:

- `git`: obtains the project repository and supports source-control workflows.
- `curl` and `wget`: download installers, source archives, and test endpoints.
- `ca-certificates` and `gnupg`: support TLS trust and repository signing-key verification.
- `build-essential`, `gcc`, and `make`: compile Python from source and build native extensions.
- `libssl-dev`, `zlib1g-dev`, `libbz2-dev`, `libreadline-dev`, `libsqlite3-dev`, `libffi-dev`, `liblzma-dev`, and the other development headers: enable optional Python standard-library modules and extension modules when pyenv builds CPython.

pyenv normally builds CPython from source. Missing development libraries can produce a Python installation that appears successful but lacks modules such as `ssl`, `bz2`, or `sqlite3`. Installing these before `pyenv install` avoids that class of failure.

Verify:

```bash
git --version
gcc --version
make --version
curl --version
```

## 6. Install and configure pyenv

### 6.1 Install pyenv

Use the official pyenv Git repository:

```bash
git clone https://github.com/pyenv/pyenv.git ~/.pyenv
```

Why: pyenv manages multiple Python interpreters under the user's home directory. It does not replace `/usr/bin/python3`.

Add pyenv initialization to Bash. First inspect the current configuration so you do not append duplicate initialization blocks:

```bash
grep -n 'PYENV_ROOT\|pyenv init' ~/.bashrc
```

If no pyenv initialization is already present, append these lines:

```bash
printf '%s\n' \
  'export PYENV_ROOT="$HOME/.pyenv"' \
  '[[ -d "$PYENV_ROOT/bin" ]] && export PATH="$PYENV_ROOT/bin:$PATH"' \
  'eval "$(pyenv init - bash)"' >> ~/.bashrc
```

Reload Bash:

```bash
exec "$SHELL"
```

Why: pyenv adds shim executables to PATH. The shim selects the Python version specified by the current directory's `.python-version` file.

Verify:

```bash
pyenv --version
command -v pyenv
pyenv root
```

### 6.2 Install the project Python

```bash
pyenv install 3.11.18
```

Why: pyenv downloads and compiles CPython 3.11.18 using the build libraries installed earlier.

From the repository directory (after cloning it in section 10), run:

```bash
pyenv local 3.11.18
```

This writes/sets the repository's `.python-version` file. In this project that file is already tracked, so after cloning, verify it contains `3.11.18`; do not overwrite it unnecessarily.

Verify:

```bash
pyenv versions
python --version
python3 --version
/usr/bin/python3 --version
```

Expected:
- `python` and `python3` resolve through pyenv shims and report Python 3.11.18 inside the project.
- `/usr/bin/python3` remains the OS-managed Python version. Its minor version depends on the Ubuntu release.

### 6.3 Important: check shell aliases and PATH precedence

A shell alias such as `alias python=python3.13` can bypass the pyenv shim. This happened during the original environment setup.

Inspect command resolution:

```bash
type -a python
type -a python3
alias python 2>/dev/null || true
alias python3 2>/dev/null || true
printf '%s\n' "$PATH"
```

If aliases force a different interpreter, inspect the relevant shell startup file (usually `~/.bashrc`) and remove or comment out only the conflicting alias lines. Do not replace or delete Ubuntu's `/usr/bin/python3`.

Open a new shell and repeat the checks. The desired result is that the project commands resolve through `~/.pyenv/shims`.

## 7. Install Java 17

Install the JDK, not only a JRE:

```bash
sudo apt install -y openjdk-17-jdk
```

Why: Spark runs on the JVM. The JDK provides the Java runtime and development tools. The LAB-01 compatibility baseline is Java 17.

Discover the actual JDK location rather than assuming every distribution uses the same directory:

```bash
readlink -f "$(command -v javac)"
```

For a standard Ubuntu OpenJDK 17 installation, the resolved path is typically under `/usr/lib/jvm/java-17-openjdk-...`. Set `JAVA_HOME` to the JDK root (the directory containing `bin/java` and `bin/javac`). For the original VM it was:

```text
/usr/lib/jvm/java-17-openjdk-amd64
```

If that is the actual path on the new machine, add it to Bash:

```bash
printf '%s\n' \
  'export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"' \
  'export PATH="$JAVA_HOME/bin:$PATH"' >> ~/.bashrc
```

If the discovered path differs, substitute the real JDK root. Do not blindly copy the example path.

Reload and verify:

```bash
source ~/.bashrc
java -version
javac -version
printf '%s\n' "$JAVA_HOME"
```

Expected major version: 17. The patch/build number can vary with Ubuntu security updates.

Why install Java on the host: Spark runs on the host in this lab. Docker images provide their own runtimes for services running inside containers; they do not satisfy the host Spark process's Java requirement.

## 8. Install Docker Engine and Docker Compose plugin

Docker is used for infrastructure services only. Spark remains a host process.

### 8.1 Install from Docker's official APT repository

Follow the current official Docker instructions for the specific Ubuntu release. The commands below reflect Docker's APT repository method.

```bash
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```

Create the repository definition without an interactive editor:

```bash
printf '%s\n' \
  'Types: deb' \
  'URIs: https://download.docker.com/linux/ubuntu' \
  "Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")" \
  'Components: stable' \
  "Architectures: $(dpkg --print-architecture)" \
  'Signed-By: /etc/apt/keyrings/docker.asc' | \
  sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null
```

Update APT and install the Docker Engine, CLI, container runtime, build plugin, and Compose plugin:

```bash
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Why use the official repository: it provides Docker's Engine and Compose plugin packages. Avoid mixing the distribution's `docker.io` package with Docker CE packages unless you have deliberately selected and documented that packaging model.

### 8.2 Start and verify Docker

```bash
sudo systemctl enable --now docker
sudo systemctl status docker --no-pager
sudo docker run hello-world
docker --version
docker compose version
```

The `hello-world` container is a smoke test: it confirms that the Docker CLI can contact the daemon, pull an image, and run a container.

### 8.3 Docker permissions and security

Initially, use `sudo docker ...` if needed. For convenience on a personal development VM, a user may be added to the `docker` group:

```bash
sudo usermod -aG docker "$USER"
```

Then log out and log back in (or start a new login session) before testing `docker ps` without sudo.

**Security warning:** membership in the `docker` group grants privileges effectively equivalent to root on the host. Do not add users to this group on a shared or production machine without understanding that trust boundary. This lab assumes a personal, controlled VM.

Use the Compose plugin syntax `docker compose` (space), not the legacy standalone `docker-compose` command.

## 9. Install uv

uv manages the project's Python virtual environment and dependency installation. The repository's `pyproject.toml` declares dependencies; `uv.lock` records the resolved versions.

Install the observed project tool version:

```bash
curl -LsSf https://astral.sh/uv/install.sh | env UV_VERSION=0.13.6 sh
```

Security note: this downloads and executes the official installer. For a security-sensitive environment, inspect the installer first and follow the official uv installation page. The installer normally places the executable under the user's local binary directory.

Start a new shell or reload the shell profile, then verify:

```bash
uv --version
command -v uv
```

Expected version for reproducing the recorded workstation: `uv 0.13.6`.

If the command is not found, check that `$HOME/.local/bin` is on PATH. Do not install uv globally into the OS Python.

## 10. Clone and prepare the repository

Choose a stable workspace path. The original VM used:

```text
~/Desktop/Test/iceberg-engineering-playbook
```

A different path is fine; the Makefile derives the repository root from its current location.

Clone:

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/AbhirupRoy/iceberg-engineering-playbook.git
cd iceberg-engineering-playbook
```

Check the project interpreter pin:

```bash
cat .python-version
```

Expected: `3.11.18`.

Create the local environment file:

```bash
cp infrastructure/docker/.env.example infrastructure/docker/.env
chmod 600 infrastructure/docker/.env
```

Why:
- Compose and local validation scripts require environment values.
- `.env` is ignored by Git; `.env.example` is the safe template tracked in the repository.
- `chmod 600` restricts access to the file to its owner.

The template contains disposable local-development credentials. They are not production secrets. Change them if the VM is reachable by untrusted users or networks, and keep the file out of Git. Never paste real credentials into documentation, source code, screenshots, or commit messages.

## 11. Create the isolated Python environment

From the repository root:

```bash
make bootstrap
```

This runs:

```bash
uv sync --locked --all-groups
```

Explanation:
- `uv sync` creates or synchronizes the project's virtual environment.
- `--locked` requires the lockfile to remain consistent with the dependency declarations; it prevents silently rewriting the lock.
- `--all-groups` installs development tools as well as runtime dependencies, including pytest and Ruff.

Do not run global `pip install pyspark`, `pip install iceberg`, or install project libraries into Ubuntu's system Python.

Verify:

```bash
uv run --locked python --version
uv run --locked python -c "import sys; print(sys.executable)"
uv run --locked python -c "import pyspark; print(pyspark.__version__)"
uv run --locked pytest --version
uv run --locked ruff --version
```

Expected:
- Python 3.11.18.
- Python executable located inside the repository's `.venv`.
- PySpark 3.5.9.
- pytest and Ruff available from the locked development dependencies.

## 12. Check host ports and Docker configuration

The LAB-01 services publish these host ports:

| Service | Host port |
|---|---:|
| RustFS S3 API | 9000 |
| RustFS console | 9001 |
| Iceberg REST fixture | 8181 |
| Project Nessie | 19120 |

Check whether another process is already listening:

```bash
ss -lntp
```

If a port is occupied, identify the process before changing Compose port mappings. Do not kill an unknown process simply to make the lab start.

Validate Compose configuration:

```bash
make compose-config
```

This parses the Compose file and interpolates the local environment. It catches YAML, environment-variable, and Compose configuration problems before starting containers.

## 13. Start and validate LAB-01

Run the recommended full workflow:

```bash
make lab-01-start
```

This target:
1. Validates the Compose configuration.
2. Starts the infrastructure containers.
3. Waits for RustFS, the REST fixture, and Nessie application endpoints.
4. Loads the local environment values for host-side scripts.
5. Validates RustFS access and the `warehouse` bucket.
6. Creates or safely recovers the sample Iceberg customer table.
7. Inspects the table and its Iceberg metadata through Spark.

A container being `Running` is not sufficient evidence that its application is ready. The target checks service endpoints and then performs table-level validation.

Run code quality and tests:

```bash
make check
```

Expected baseline at the time this guide was written: Ruff passes and 14 pytest tests pass. The test count may increase as the lab evolves; compare with the current progress tracker rather than treating 14 as a permanent target.

Useful operational commands:

```bash
make ps
make logs
make lab-01-status
```

## 14. Safe shutdown and persistence

Routine shutdown:

```bash
make down
```

This removes the Compose containers and network but preserves named volumes.

Verify:

```bash
docker ps -a
docker volume ls
```

The current Compose project has used the volume names `docker_rustfs_data` and `docker_nessie_data`. Confirm actual names in the new environment because the Compose project name can change volume prefixes.

Never use `docker compose down -v` or `make destroy CONFIRM_DESTROY=YES` for routine shutdown. Those operations remove persistent volumes and their data.

Persistence boundaries:
- RustFS named volume: Iceberg table metadata, manifests, and Parquet objects.
- Nessie named volume: Nessie RocksDB state.
- REST fixture SQLite database: `/tmp/iceberg_catalog.db` inside the REST container's writable layer. A container restart preserves that layer; container recreation replaces it. The RustFS Iceberg metadata can be used by the lab recovery flow to register the table again.
- Host `.venv`: independent of Docker containers and volumes.
- Local `infrastructure/docker/.env`: host file, not stored in Docker volumes.

## 15. Fresh-machine validation checklist

Do not call the new VM ready until every applicable item has been checked.

- [ ] Confirmed OS release and CPU architecture.
- [ ] Installed Git, curl, compiler/build tools, and CPython build libraries.
- [ ] Installed pyenv and initialized it in Bash.
- [ ] Installed Python 3.11.18 and confirmed the project uses pyenv shims.
- [ ] Confirmed shell aliases do not bypass pyenv.
- [ ] Installed OpenJDK 17 and verified `java`, `javac`, and `JAVA_HOME`.
- [ ] Installed Docker Engine and Compose plugin from the official repository.
- [ ] Verified Docker daemon and `hello-world`.
- [ ] Reviewed Docker group permissions and the root-equivalent security implication.
- [ ] Installed uv 0.13.6 and verified PATH.
- [ ] Cloned the repository and confirmed `.python-version`.
- [ ] Created the ignored local `.env` with restrictive permissions.
- [ ] Ran `make bootstrap` and verified the Python environment.
- [ ] Ran `make compose-config`.
- [ ] Ran `make lab-01-start` successfully.
- [ ] Ran `make check` successfully.
- [ ] Ran `make down` and confirmed persistent volumes remain.

Record the actual outputs and OS release in a dated session log. A clean-room rebuild is only validated after these checks have been executed on the new machine.

## 16. Common failures and diagnostic approach

| Symptom | Likely cause | First diagnostic |
|---|---|---|
| `pyenv: command not found` | Shell PATH/init not loaded | `grep -n pyenv ~/.bashrc`; `command -v pyenv` |
| Python version differs from 3.11.18 | Wrong directory, missing .python-version, alias, or PATH order | `pwd`; `pyenv version`; `type -a python python3` |
| Python build lacks `ssl` or `sqlite3` | Build libraries missing before pyenv installation | Install missing `-dev` package, then reinstall Python 3.11.18 |
| `uv: command not found` | User binary directory absent from PATH | `command -v uv`; inspect PATH and shell profile |
| Spark cannot find Java | JAVA_HOME or PATH incorrect | `java -version`; `javac -version`; `printf '%s\n' "$JAVA_HOME"` |
| Docker permission denied | User lacks daemon access | `sudo docker ps`; review Docker group security and login session |
| Compose command missing | Compose plugin not installed | `docker compose version`; install `docker-compose-plugin` |
| Compose reports port already allocated | Another process owns a required host port | `ss -lntp` |
| Compose cannot interpolate variables | Missing or malformed local .env | Check `infrastructure/docker/.env` and `make compose-config` |
| RustFS bucket access fails | Credentials, endpoint, or bucket mismatch | Check local .env and run the RustFS validation through `make lab-01-start` |
| REST table not registered after container recreation | Fixture SQLite catalog state was replaced | Use the documented create/recovery workflow; do not delete RustFS data |
| Nessie fails to start with RocksDB permission error | Persistent volume ownership/permissions | Inspect Compose volume-init logs and Nessie logs |

Diagnose the layer that failed before changing versions. A Python PATH problem is not fixed by reinstalling Spark; a Docker volume problem is not fixed by changing Iceberg table properties.

## 17. Official installation references

Use the upstream instructions when package repositories, installer behavior, or supported OS releases change:

- [pyenv installation and setup](https://github.com/pyenv/pyenv#installation)
- [pyenv Python build dependencies](https://github.com/pyenv/pyenv/wiki#suggested-build-environment)
- [uv installation](https://docs.astral.sh/uv/getting-started/installation/)
- [Docker Engine installation on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
- [Docker post-installation steps for Linux](https://docs.docker.com/engine/install/linux-postinstall/)
- [Docker Compose plugin installation](https://docs.docker.com/compose/install/linux/)
- [Ubuntu Java development setup](https://ubuntu.com/developers/docs/howto/java-setup/)

## 18. Related project documentation

- [Root README](../../README.md)
- [Documentation index](../README.md)
- [Learning roadmap](../learning-roadmap.md)
- [Progress tracker](../progress-tracker.md)
- [Version matrix and architecture decisions](../architecture/version-matrix-and-decisions.md)
- [LAB-01 complete guide](../labs/lab-01-complete-guide.md)
- [LAB-01 code walkthrough](../labs/lab-01-code-walkthrough.md)
- [Environment and persistence engineering notes](../engineering-notes/lab-environment-and-persistence.md)
