# NOVA privileged helper — security and deployment contract

**Status:** architecture contract for implementation; not a production service specification until the tests and deployment review below pass.  
**Date:** 2026-12-14  
**Scope:** first privileged Docker helper for explicitly registered, existing containers. This document does not authorize deployment on a user host.

## 1. Security objective and trust boundaries

NOVA has three distinct identities:

1. **Web principal:** the authenticated NOVA user (admin, operator, viewer). FastAPI derives this identity only from a validated session. A username, role, actor field, request body, or browser-supplied confirmation flag is never an identity credential.
2. **API process:** a dedicated, non-login operating-system account (nova-api). Linux SO_PEERCRED authenticates this local process identity at the helper socket. It does not identify the web user.
3. **Helper process:** a separate root-owned service. It independently validates the protocol, operation, target resource and parameters. It records the peer UID as the authenticated process identity.

**Trust assumption:** the API process is the authorization gateway for web users. A compromised API process can invoke every helper operation allowed to its OS identity. The helper reduces the blast radius through a closed operation set, a root-owned resource registry and strict parameter validation; it cannot independently prove which human clicked a button. Do not claim end-to-end user identity at the helper. Correlate API audit records (web principal + request ID) with helper audit records (peer UID + operation + resource + request ID).

The helper must never trust actor, role, permission, container name, image, or authorization claims supplied in a helper request. Only the peer credentials and helper-owned state are authoritative at that boundary.

## 2. Process and filesystem isolation

Proposed Linux service layout (exact packaging paths remain subject to installer review):

- API: dedicated nova-api user; no login shell; no membership in the docker group; no access to /var/run/docker.sock; no sudoers entry.
- Helper: separate systemd unit running as root because Docker daemon access is root-equivalent on typical installations. It is not a child process of FastAPI and must continue independently if the API restarts.
- Socket: /run/nova/helper.sock; parent directory root-owned, group nova-api, mode 0750; socket root-owned, group nova-api, mode 0660. API can traverse/connect but cannot create, replace, chmod or unlink the socket.
- Helper data: a root-owned directory such as /var/lib/nova-helper, mode 0700; registry and audit files accessible only to the helper (normally 0600). API database and helper database must be separate.
- UID allowlist: helper configuration contains the exact numeric UID of nova-api; no dynamic trust of arbitrary UIDs or group-only authentication. The service must fail closed if the configured identity is absent, ambiguous or changed.

The helper must verify the socket parent and socket inode/ownership/mode at startup and fail closed on unexpected pre-existing paths. The API must not own the socket directory. Runtime directory creation and cleanup belong to systemd/tmpfiles or the helper service, never the API.

Do not add the API user to the Docker group. Membership in that group is effectively root-equivalent on a conventional rootful Docker installation.

## 3. Protocol and operation boundary

Retain AF_UNIX + SO_PEERCRED, strict bounded JSON, exact field sets, duplicate-key rejection, protocol versioning, request IDs, bounded timeouts and generic external errors. Add explicit framing or retain one-request-per-connection with a documented half-close contract; test slow clients, early EOF, oversized input and response limits.

The helper must reject unknown fields, unknown operations, unknown resources, malformed IDs, duplicate/replayed mutation request IDs, and operation/parameter mismatches. It must not accept a shell string, executable path, Docker flag list, environment override, working directory, arbitrary filesystem path or arbitrary Compose file path from the API.

### Initial allowed scope (after implementation and review)

- Read-only inspect/details for a helper-registered container.
- Bounded logs for a helper-registered container.
- Start, stop and restart of a helper-registered container.
- Read and set the supported restart policy on a helper-registered container.

Every mutation requires a fresh API-side authorization decision, explicit user confirmation, a unique request ID, a helper-side allowlist check, precondition inspection, bounded execution, postcondition verification and audit result. The helper's confirmed field is only an API assertion; it is not cryptographic proof of a human action.

### Explicitly excluded from the first helper

- Docker create/run, image pull/update, remove, prune, exec, cp, build, plugin operations and arbitrary network/volume operations.
- Compose up/down/recreate or arbitrary Compose file execution.
- Host bind mounts, privileged containers, host PID/network namespaces, devices, added Linux capabilities, Docker socket mounts or arbitrary security options.
- systemd mutation, network configuration, firewall changes and package installation.

Creation and Compose are important product requirements, but they require a separate constrained specification and preview/approval model. Compose can grant host-level access through bind mounts, devices, capabilities and privileged settings; it must not be treated as a harmless wrapper around a YAML file.

## 4. Root-owned resource registry

The current DockerRegistry is an application-level selection registry and is writable by the process that owns its database. It is not a security boundary.

Before execution, introduce a separate helper-owned registry. Registration must be an explicit helper operation after the API has authorized an admin and the helper has queried Docker itself. The helper stores the full immutable container ID (not a mutable name or short ID), the verified creation identity, and only the metadata needed for display/audit. Each operation re-inspects the daemon and verifies that the full ID still resolves to the same container before execution. Missing, replaced, ambiguous or unregistered resources are denied.

Unregistering removes only NOVA's helper record; it never removes the Docker resource. No automatic registration of every discovered container.

## 5. Executor contract

Use a single executor module with fixed absolute executable path and fixed argv templates. No shell, no string concatenation into commands, no user-controlled flags, no inherited secrets, no interactive stdin and no unbounded output capture.

For each invocation:
- validate the operation and full container ID again;
- run with a minimal explicit environment and fixed working directory;
- use a hard timeout and bounded streaming stdout/stderr (terminate the child when limits are exceeded);
- return a structured result with stable error codes, never raw exception traces;
- inspect the container again to verify the requested postcondition;
- record start/end, duration, request ID, peer UID, operation, resource ID, outcome and reason code without passwords, session tokens, environment values, log contents or other secrets.

The helper must not expose a generic subprocess endpoint. Docker daemon access remains confined to the helper process.

## 6. Audit and idempotency

The API audit log records the authenticated web principal, permission decision, confirmation event, request ID and outcome. The helper audit records OS peer credentials, operation, full resource ID, request ID, precondition/postcondition and outcome. Neither log accepts arbitrary secret-bearing payloads.

Use helper-owned storage/permissions for helper audit records. SQLite triggers alone are not cryptographic tamper evidence; document this limitation. Consider journald forwarding and retention/rotation in deployment design. Never claim tamper-proof audit.

Mutation request IDs must be unique and persisted in helper-owned state to prevent accidental duplicate execution on client retries. Reuse with a different request body is rejected. A retry with the same completed request ID returns the recorded outcome without executing again. Define retention and crash-recovery behavior before enabling mutations.

## 7. API integration requirements

Before a mutating route exists:
- require a valid authenticated session and the exact permission for the operation;
- fail closed if authentication, CSRF, origin/TLS policy, helper socket, or required configuration is unavailable;
- validate and display the target and exact action before confirmation;
- do not accept actor/role/permission claims from request JSON;
- send only the minimal protocol fields to the helper;
- correlate API and helper audit by request ID;
- map helper denials/timeouts/unavailability to stable HTTP errors without leaking host details;
- never expose a mutation route when NOVA_AUTH_DB is unset.

Review TLS and reverse-proxy trust separately. Do not trust forwarded headers without an explicit trusted-proxy allowlist. A development setting that disables Secure cookies must not silently carry into production.

## 8. Required isolated verification before deployment

1. Unit tests for exact operation/field allowlists, full-ID enforcement, registration ownership, resource replacement, replay/idempotency and authorization denials.
2. Socket tests for peer UID allow/deny, socket path/parent ownership, mode, symlink and inode replacement, slow/oversized/partial requests, EOF/half-close and response cap.
3. Executor tests with mocks for fixed argv, absolute executable, minimal environment, no shell, timeout, output overflow, child termination and generic error mapping.
4. Disposable Docker daemon/container tests in an isolated CI job or disposable VM: register, inspect, logs, start/stop/restart, restart-policy change, postcondition checks and cleanup. Never point tests at a developer's or user's Docker daemon.
5. Negative tests proving no create/Compose/exec/remove/prune/image update/volume/network/host configuration action is reachable in this phase.
6. systemd unit review for dedicated identities, filesystem protections, address-family restrictions, restart behavior, resource limits and no API dependency for helper availability.
7. Full CI on Ubuntu 24.04 x86_64; later repeat on Ubuntu Server headless and ARM64 before claiming support.

Any FAIL, INCONCLUSIVE or BLOCKED result pauses this workstream pending user decision. CI does not authorize running the helper on the AMD host.

## 9. Current implementation status

- Implemented and CI-tested: strict protocol parser, Linux peer credential primitives, non-privileged helper server skeleton, and HelperRegistry with private-directory/database checks, full-ID registration from helper-side inspect data, creation-identity revalidation and unregister-without-Docker-removal.
- Not implemented: root-owned helper service/service unit, production root-owned deployment, executor, helper-side audit/idempotency store, API client, mutating routes or Docker operations. HelperRegistry defaults to the effective UID and has only been tested against private temporary directories owned by the CI runner; it has not been deployed as root.
- The current server skeleton is not production-ready and must not be installed as a privileged service.
- PR #6 remains Draft and unmerged. The AMD remains read-only; no Docker socket permissions, containers, services, network or host state were changed.


## Request ledger and helper audit primitives — CI FAIL (2026-12-14)

Added helper request-ledger and audit-table methods to HelperRegistry in commit a6f5a43bf5c3387403d0b6a21cc2b63e4bf179ea. The code persists request fingerprints before execution, rejects request-ID reuse with different content, marks duplicate pending requests as non-executable, stores terminal outcomes, and appends structured peer UID/PID audit events. SQLite triggers reject ordinary UPDATE/DELETE of audit rows.

- Push run #49330966527: FAIL. Python syntax/compile step PASS; unit-test step FAIL; HTTP smoke, JavaScript and Bash steps skipped.
- PR run #49330983616: FAIL with the same step-level result; compile step PASS, unit-test step FAIL, subsequent smoke/static steps skipped.
- The exact failing assertion/test has not been diagnosed. Do not infer the cause from the step summary.
- This workstream is paused pending user authorization to inspect logs and diagnose/correct. Do not retry or implement dependent executor/API integration before that decision.
- The earlier registry-only validation remains a separate PASS (#49330274502, #49330285327, #49330572747); it does not validate this new ledger/audit change.
- No helper service, Docker executor, real daemon operation, AMD socket or host modification exists.
