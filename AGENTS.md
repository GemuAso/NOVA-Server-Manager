# AGENTS.md — NOVA Server Manager

## Purpose

NOVA Server Manager is a modular Linux server administration system. It is designed for terminal-based installation and headless operation, with a LAN-first and offline-capable operating model. Read `docs/PROJECT_CONTEXT.md` before planning or changing project behavior; it is the canonical product context and decision record.

## Required first steps

1. Read this file and `README.md`.
2. Read `docs/PROJECT_CONTEXT.md` in full.
3. Read `docs/ROADMAP.md` and `docs/INSTALLER_DESIGN.md` before changing the installer or project scope.
4. Inspect the current repository and Git history/status. Documentation describes intent; source code and tests describe what is actually implemented.
6. Report the current stage, verified facts, open work, risks, and a proposed plan before making material changes.

## Product invariants

- Support headless servers; never require a desktop environment.
- Initial target platforms: Ubuntu Server 24.04 LTS and Linux Mint 22.x. Do not claim other platforms are certified without tests.
- Minimum private Python runtime: 3.11. NOVA provides and manages its own runtime; preflight must not require or modify the host Python installation.
- Initial target architectures: x86_64 and ARM64/aarch64, subject to validation.
- Docker, Tailscale, NetworkManager, Netplan, nftables and other integrations are optional capabilities, not installation prerequisites.
- LAN-first; do not expose services to the public Internet or require router changes.
- Daily operation should work offline after installation and dependency acquisition.
- Never assume a specific CPU, RAM amount, device model, interface name, IP address, or network topology.
- Do not overwrite existing network, firewall, Docker, systemd, or application configuration without explicit authorization.
- Network changes must have an independent, time-bounded rollback/recovery mechanism.
- NOVA must not be a runtime dependency of services it manages. If NOVA stops, Docker, systemd services, Tailscale and applications must continue operating.
- Use least privilege: unprivileged application process and a narrowly scoped privileged helper for approved system actions.
- Discover existing services separately from services explicitly registered for management.
- No automatic destructive actions, service updates, removals, or configuration changes without clear authorization and auditability.

## Engineering workflow and safety

- Make the smallest coherent change; do not refactor unrelated areas.
- Inspect actual code before asserting behavior. Mark features as planned, implemented, or tested accurately.
- Never claim a test passed unless it was actually run; record platform and scope.
- Before running a meaningful test, state its hypothesis, acceptance criteria, exact scope/platform, procedure and expected result.
- After every meaningful test, update the required documentation with its actual result, whether PASS, FAIL, INCONCLUSIVE or BLOCKED; include evidence, scope and limitations.
- PASS: once recorded, proceed to the next planned step whose prerequisites are satisfied.
- FAIL, INCONCLUSIVE or BLOCKED: stop the affected workstream immediately. Report the observed result and ask the user whether to continue diagnosis/correction or leave the work at that point. Do not perform dependent implementation or substitute a non-equivalent test until the user chooses to continue.
- A retry is a separate test record; never erase a prior failure or merge unlike test scopes into one PASS. Record the user's decision and resulting work state.
- Prefer reproducible, non-destructive checks. Do not run privileged, destructive, network-changing, or service-changing commands without explicit user approval.
- Do not install NOVA on a user's server as part of repository development unless explicitly authorized.
- Do not commit secrets, tokens, credentials, private keys, real environment files, or host-specific private data.
- Keep the installer idempotent, auditable, and safe to rerun. Git is for development; final installation packages must not require Git.
- Ask before adding significant dependencies or changing an approved product decision.

## Documentation routing

- Product goals, approved decisions, constraints, current status: `docs/PROJECT_CONTEXT.md`.
- Milestones and pending work: `docs/ROADMAP.md`.
- Installer behavior and design constraints: `docs/INSTALLER_DESIGN.md`.
- Follow `docs/DOCUMENTATION_STANDARDS.md` for all documentation updates, test records, status labels, and session handoffs.
- Update the relevant documentation in the same logical change when a decision, workflow, architecture, test result, or implementation status changes.


## Live testing on the functional Mint server

The first package installation test is planned on the user's functional physical Linux Mint 22.3 x86_64 server. Read `docs/LIVE_SERVER_TEST_PLAN.md` before any host-related work. The plan is not authorization to execute commands. Obtain explicit approval separately for read-only inventory and again before package installation, service start, removal, purge, or any other privileged/state-changing action. Never modify or restart existing Jellyfin, GameAP, Docker, Tailscale, SSH, network, firewall, or unrelated services. Build packages outside the host. Do not run system upgrades or allow APT to change unrelated packages. First functional test must bind to loopback only; remote access is a later, separately reviewed phase.

## Current repository status

The repository is at version `0.1.0-dev.1`. The current installer is preliminary and read-only (`./install.sh --check`). It is not a production installer and must not be presented or used as an installation procedure yet.


## Distribution architecture decision (2026-12-04)

The approved distribution unit is a Debian .deb. Online installation and updates use NOVA's signed APT repository hosted on GitHub Pages; offline installation uses the same signed package plus a complete local set of Debian system dependencies for the exact OS/base and architecture. The package embeds NOVA's private CPython runtime and Python dependencies.

Read docs/APT_REPOSITORY_DESIGN.md, docs/DEBIAN_PACKAGE_DESIGN.md, and docs/GITHUB_SECURITY.md before changing packaging, repository metadata, signing, GitHub Actions, or publication. The previous tar.gz/bootstrap/OpenSSL distribution design is superseded; preserve historical test records and do not report them as APT validation.

Never store the APT private signing key in the repository, on a managed server, or in public artifacts. Do not add a private key as a normal Actions secret without explicit risk approval. Do not enable unsigned/trusted repositories or trusted=yes. No production server, APT sources, GitHub Pages settings, secrets, or signing keys may be changed without explicit authorization.
