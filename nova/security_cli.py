"""One-time administrative account bootstrap for NOVA.

Run as the same unprivileged OS account that will own and use NOVA's
security database. This command never prints or stores the entered password.
"""
from __future__ import annotations

import argparse
import getpass
import os
from pathlib import Path
import sys

from nova.core.security import AuthStore, SecurityInputError


def bootstrap_admin(db_path: Path, username: str, password: str, confirmation: str) -> str:
    """Create the first administrator in a new, private SQLite database."""
    if password != confirmation:
        raise SecurityInputError("Password confirmation does not match")
    if db_path.exists() or db_path.is_symlink():
        raise SecurityInputError("Refusing to bootstrap into an existing database path")
    if not db_path.parent.is_dir():
        raise SecurityInputError("Database parent directory must already exist")

    previous_umask = os.umask(0o077)
    created = False
    try:
        store = AuthStore(db_path)
        created = db_path.exists()
        principal = store.create_first_admin(username, password)
        os.chmod(db_path, 0o600)
        return principal.username
    except Exception:
        if created:
            for candidate in (db_path, Path(str(db_path) + "-wal"), Path(str(db_path) + "-shm")):
                try:
                    candidate.unlink(missing_ok=True)
                except OSError:
                    pass
        raise
    finally:
        os.umask(previous_umask)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nova-security")
    subparsers = parser.add_subparsers(dest="command", required=True)
    bootstrap = subparsers.add_parser(
        "bootstrap-admin",
        help="create the first administrator in a new security database",
    )
    bootstrap.add_argument(
        "--db",
        required=True,
        type=Path,
        help="new SQLite security database path (must not already exist)",
    )
    args = parser.parse_args(argv)

    username = input("Administrator username: ").strip()
    password = getpass.getpass("Administrator password (12–1024 characters): ")
    confirmation = getpass.getpass("Confirm administrator password: ")
    try:
        created_username = bootstrap_admin(args.db.expanduser(), username, password, confirmation)
    except (OSError, SecurityInputError) as exc:
        print(f"Bootstrap failed: {exc}", file=sys.stderr)
        return 2

    print(f"Initial administrator created: {created_username}")
    print(f"Security database: {args.db.expanduser()}")
    print("Store the database securely; this bootstrap command cannot create another administrator.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
