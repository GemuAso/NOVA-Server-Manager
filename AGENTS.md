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

## Current repository status

The repository is at version `0.1.0-dev.1`. The current installer is preliminary and read-only (`./install.sh --check`). It is not a production installer and must not be presented or used as an installation procedure yet.


## Native development mode — current work

- The user has explicitly authorized a temporary native development run on the AMD Linux Mint 22.3 server to validate NOVA functionality before finalizing the installer. This is not authorization for a production installation, persistent systemd unit, privileged operation, network modification, Docker mutation, or exposure to LAN/Internet.
- Work is isolated on branch `feature/native-dev-mode-clean`, based directly on `main`; keep PR #2 and the installer/OpenSSL work separate. Do not merge without explicit user approval.
- Read `docs/DEV_MODE.md` before changing or running this mode. The current launcher uses host Python 3.12 only to create `.venv`; production installer still must provide its own private runtime.
- The development app must run as an unprivileged user, bind to 127.0.0.1, and remain read-only until a separate authorization and safety design is approved.


## Administrative modules

- Read `docs/ADMIN_MODULES_DESIGN.md` before implementing systemd, Docker/Compose or network management. Product priority (2026-12-14): Docker/Compose administration first, then battery/power telemetry in the overview. Do not create a Git-repository management module for this request.
- Keep discovery, explicit registration and authorization as separate concepts.
- Do not expose mutation endpoints in the current unauthenticated development API.
- Never execute arbitrary shell commands or accept free-form command arguments.
- Do not grant Docker group membership, broaden sudoers, install packages, alter firewall/network profiles, or change existing services as part of module development.
- Privileged operations require a separate allow-listed helper, authentication/authorization, explicit confirmation and audit records.
- Network mutation requires a timed rollback independent of the web process and Tailscale.
- The AMD read-only dashboard smoke test was user-reported PASS on 2026-12-12; it is not evidence that administrative operations or installer behavior work.
- Develop Docker administration first with mocks and disposable test resources: start/stop/restart/logs, Compose scope, restart policy, then backup/update/rollback. Never test mutations against real AMD containers (especially Jellyfin), grant Docker group/socket permissions, or expose mutating routes in unauthenticated development mode.
- Docker image updates/recreation require a consistent restorable backup, retained prior image/digest and deployment definition, explicit approval, healthcheck and demonstrated rollback. Never prune volumes/backups automatically.
- Report subprocess output truncation explicitly; do not label a partial Docker/network inventory complete.
- Overview battery/power telemetry is read-only and optional; show unavailable when the host exposes no battery or valid power data.


## NOVA session-control commands

The following commands are project workflow shortcuts, not shell commands and not permission to bypass repository or platform safety rules. Interpret them only when the user explicitly sends the exact command or pastes the corresponding module.

### `/INICIAR_NOVA` or pasted initialization module
1. Treat the request as a NOVA-only project-context handoff; do not mix in unrelated project context.
2. Read this file, `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`, and the technical documents relevant to the active task. If a "Documento Maestro de Contexto de NOVA" is attached or pasted, ingest that complete source too.
3. Reconcile the document with the current branch, source, tests and latest CI; documentation is not proof that code exists or works.
4. Do not modify code or propose implementation in this initialization response.
5. Reply using the exact confirmation template defined in section 13 of `docs/PROJECT_CONTEXT.md`. If the master document is absent, say so rather than inventing its update date or backlog.

### `/GUARDAR_NOVA`
1. Treat this as a request to consolidate the current session into the master context.
2. Update the canonical documents on the active, authorized NOVA branch: `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`, `AGENTS.md`, and `docs/DOCUMENTATION_STANDARDS.md` when their content is affected. Update technical design documents when needed.
3. Move completed items into dated history; leave incomplete work, blockers, evidence and next actions in the backlog/current status.
4. Preserve failures and prior attempts. Distinguish implemented, CI-tested, user-reported and host-validated results.
5. Do not claim a commit, push, CI result or merge unless the corresponding operation actually succeeded. Do not merge PRs or switch branches without authorization.
6. The user-facing response to this exact command must contain only one complete Markdown code block containing the updated master context document, with no closing text. Repository documentation updates may be performed as part of the operation; report limitations only inside the requested document if possible.

### Scope and precedence
These shortcuts do not override system/developer safety requirements, explicit user constraints, branch isolation, least privilege, approval gates, or the rule that source/tests outrank documentation when determining implementation status. Pasting the module does not authorize destructive operations, production installation, privileged actions, network changes, or merging.


## Session handoff — 2026-12-12 (actualizado tras CI run #44)

- Rama activa: `feature/admin-modules-phase1`; commit probado `6895d1a43d441f02e8e9c7498b17854b2712058b`.
- PR #4 permanece abierto/draft, base `feature/native-dev-mode-clean`. No fusionar sin autorización explícita.
- CI run #44 **PASS**: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49005619419. Workflow `Native development mode smoke tests`, disparo manual (`workflow_dispatch`), Ubuntu GitHub-hosted x86_64, CPython 3.12.16.
- Evidencia: dependencias fijadas instaladas con `--require-hashes`; `compileall` PASS; 17/17 pruebas unitarias PASS; API Uvicorn iniciada y endpoints health, system, network, services, docker, overview, systemd units, network diagnostics y dashboard respondieron correctamente; `bash -n dev/run.sh` PASS.
- Este resultado valida CI de desarrollo read-only en Ubuntu x86_64. No valida instalador, runtime privado empaquetado, instalación offline, ARM64, Ubuntu Server headless, permisos Docker reales, host AMD ni operaciones mutantes.
- PR #5 fue fusionado mediante Merge Commit tras autorización expresa. Merge commit: `14f63088a3dc25729e1890a4788ca75adbe7b876`. Su único propósito fue incorporar el workflow a `main`; no incorporó los módulos administrativos. Los runs #39/#40 fallidos previos se conservan como historial; el run #44 posterior es una ejecución separada y exitosa sobre la rama funcional.
- No se realizaron operaciones en el servidor AMD. Mantener todas las restricciones read-only y de privilegios indicadas arriba.
### Security primitives — current implementation boundary (2026-12-14)

- `nova/core/security.py` contains SQLite user/session storage, PBKDF2 password verifiers, a default-deny role permission matrix, and structured append-only-by-trigger audit records. Unit tests are in `tests/test_security_primitives.py`.
- These primitives are not wired to FastAPI. Do not treat their presence as authorization to expose a login or mutating endpoint.
- Before API integration, design first-admin bootstrap, account lifecycle, secure HttpOnly/SameSite cookies, CSRF protection, login rate limiting, session policy and secret/config storage.
- SQLite audit triggers are not cryptographic tamper evidence. Do not describe them as immutable against a database owner. Do not place passwords, bearer tokens, environment values or secret-bearing payloads in audit fields.
- Before any Docker command execution, implement a separate Unix-socket helper that verifies peer credentials, independently validates each closed operation and resource, enforces timeouts, and records outcomes. The API must remain unprivileged and must not receive general Docker socket or sudo access.

### Initial administrator bootstrap — 2026-12-14

- The first administrator is created only through `python -m nova.security_cli bootstrap-admin --db /path/to/new/security.sqlite3`.
- Never add a default password, environment-seeded password, public registration endpoint, or bootstrap HTTP route.
- The CLI requires a new database path, hides and confirms the password, creates the fixed `admin` role atomically, and sets the new SQLite file to mode 0600.
- Run the command as the intended unprivileged NOVA service/database owner. The final database path and ownership must be settled with installer/service design.
- This CLI does not enable HTTP authentication. Do not expose mutation endpoints until login/session/cookie/CSRF/rate-limit controls and the separate peer-verified Unix-socket helper are implemented and tested.

### HTTP authentication integration — CI PASS, deployment review pending (2026-12-14)

- Optional cookie/session endpoints are implemented in nova/api/main.py and activated only when NOVA_AUTH_DB is configured. Read-only observation routes require a valid session in that mode.
- Login/logout/status/CSRF/current-session endpoints, persistent five-failure/15-minute rate limiting, and structured auth audit events are covered by CI run #49321443573 (68/68 tests; compileall, read-only HTTP smoke, JavaScript and Bash checks PASS).
- Preserve prior FAIL runs as history; do not rewrite them as PASS.
- This is not production-ready authentication. Review TLS and trusted reverse-proxy behavior, secure-cookie configuration/fail-closed startup, per-permission authorization, and API/helper database and identity separation.
- Do not expose mutating routes or connect Docker execution until the separate Unix-socket helper verifies SO_PEERCRED, independently revalidates closed operations/resources, enforces timeouts, and records audit outcomes.
- No AMD deployment or host changes were made.

### Aggregate login throttling — CI PASS (2026-12-14)

- Login throttling uses a per-user/client limit of five failures per 15 minutes plus an aggregate per-client limit of twenty failures per 15 minutes. Both buckets are hashed in SQLite; successful login clears the relevant buckets.
- CI run #49322218529 PASS: 70/70 tests, compileall, read-only HTTP smoke, JavaScript and Bash checks on Ubuntu 24.04.5 / CPython 3.12.16.
- Client identity is `request.client.host`. Do not trust forwarded headers until an explicit trusted-proxy allowlist and behavior are implemented and tested.

### FastAPI read-permission dependencies — CI PASS (2026-12-14)

- Read-only system/network/systemd routes require system.read; Docker requires docker.read; overview requires both. Permission failures map to HTTP 403.
- Viewer-role API coverage passed in CI run #49322604340 (71/71 tests, compileall, read-only HTTP smoke, JavaScript and Bash; Ubuntu 24.04.5 / CPython 3.12.16).
- These are read permissions only. Any future mutation must be checked independently by the privileged helper; do not expose mutation routes yet.

### Helper protocol primitives — CI PASS, no privileged service yet (2026-12-14)

- `nova/core/helper_protocol.py` validates a bounded strict JSON v1 schema, duplicate keys, exact fields, closed Docker operations, container IDs, action-specific parameters and confirmation flags.
- Linux AF_UNIX peer credentials are read via `SO_PEERCRED` and checked against an explicit non-empty UID allowlist. Tests use a real Unix socketpair and mock denied UIDs.
- CI run #49323205296 PASS: 81/81 tests, compileall, read-only HTTP smoke, JavaScript and Bash on Ubuntu 24.04.5 / CPython 3.12.16.
- This is protocol code only: no listener, privileged daemon, socket permissions, Docker executor or host changes. Do not imply otherwise.
- `SO_PEERCRED` authenticates the local API process, not the end user. The API validates web sessions/roles/confirmation; helper independently validates operation/resource. Never trust API-supplied actor identity as verified; record peer UID separately.
- The protocol confirmation boolean is not cryptographic proof of human confirmation. Keep mutation endpoints disabled until the actual helper and end-to-end authorization/confirmation design are implemented and tested.

### Helper server skeleton — CI FAIL, workstream paused (2026-12-14)

- First server-skeleton CI run #49323861322 failed because `tests/test_helper_server.py` raised `NameError: name 'os' is not defined` at import line 2. `compileall` passed; 81 other tests passed; HTTP smoke, JavaScript and Bash steps were skipped.
- Preserve this failure. Do not correct or rerun until the user authorizes diagnosis/correction.
- No privileged service, Docker dispatcher, AMD socket, host change or Docker operation was performed.

### Helper server follow-up CI failure — workstream paused (2026-12-14)

- After fixing the missing `os` import, runs #49324793290 and #49324813348 failed: 91 tests executed, 90 passed, one error in `test_unauthorized_peer_is_closed_without_response` because the client observed `ConnectionResetError` when the server closed an unauthorized peer connection with unread inbound data.
- `compileall` passed; HTTP smoke, JavaScript and Bash steps were skipped.
- Do not change the server/test contract or rerun CI until the user authorizes resolving this new failure. No privileged service or real Docker/AMD operation occurred.


### Helper server follow-up — CI PASS (2026-12-14)

- User authorized resolving the unauthorized-peer close test failure. Only `tests/test_helper_server.py` changed: `exchange_once` now treats `ConnectionResetError` as a possible Unix-stream close outcome when unread inbound bytes remain, while preserving all bytes already received.
- `test_unauthorized_peer_is_closed_without_response` still asserts an empty response, so any response bytes from the unauthorized-peer path fail the test. `nova/core/helper_server.py` was not changed.
- Commit `8bea471d43928b7fa14312a82046b972a21db3a2`; push run #49326292953 PASS and PR run #49326307675 PASS. Tests, compileall, read-only HTTP smoke, JavaScript and Bash checks completed on Ubuntu 24.04.5 / CPython 3.12.16.
- This resolves the test pause only. No privileged daemon, Docker dispatcher, mutating API, AMD socket, host change or real Docker operation was introduced.


### Privileged helper security contract

- Read docs/HELPER_SECURITY_DESIGN.md before changing helper service, protocol, registry, executor or deployment behavior.
- Treat SO_PEERCRED as process identity only, never as web-user identity. The API is the web authorization gateway; helper-side allowlist/resource validation is mandatory.
- The API service account must not access the Docker socket or belong to the docker group. Helper socket parent/data must be root-owned and non-writable by API.
- First helper scope is limited to inspect/logs/start/stop/restart/restart-policy for helper-registered existing containers. Create/run, Compose execution, exec, remove/prune, image updates and host/network/volume changes remain excluded pending separate design.
- Do not create a privileged systemd unit, root-owned registry, Docker executor, API mutating route, or deploy the helper to AMD unless each implementation/test gate is satisfied and the user explicitly authorizes host operations.


- HelperRegistry is now implemented as an isolated helper-owned storage primitive and CI-tested with private temporary directories. It is not yet wired to a real Docker inspector or privileged service; do not treat it as production root-owned state until owner/mode checks are exercised in the intended service context.


### Helper ledger/audit validation pause

- The helper request-ledger and audit primitives were added, but CI runs #49330966527 and #49330983616 failed in the unit-test step (compileall passed; later smoke/static steps were skipped).
- The exact failing test has not been diagnosed. Stop this helper workstream and ask the user before inspecting failure details, correcting or retrying. Do not implement dependent executor/API mutation work while paused.
