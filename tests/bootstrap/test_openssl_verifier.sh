#!/usr/bin/env bash
# Smoke and negative tests for the bundled OpenSSL verifier candidate.
set -Eeuo pipefail

OPENSSL_BIN="${1:?Usage: test_openssl_verifier.sh /path/to/openssl}"
[[ -x "$OPENSSL_BIN" ]] || { echo "FAIL: verifier is not executable" >&2; exit 2; }
OPENSSL_BIN="$(realpath "$OPENSSL_BIN")"
export OPENSSL_CONF=/dev/null
unset OPENSSL_MODULES || true

VERSION="$("$OPENSSL_BIN" version)"
printf '%s\n' "$VERSION"
[[ "$VERSION" == "OpenSSL 3.5.10 "* ]] || {
  echo "FAIL: unexpected OpenSSL version" >&2
  exit 3
}

DEPENDENCIES="$(ldd "$OPENSSL_BIN" 2>&1 || true)"
printf '%s\n' "$DEPENDENCIES"
if grep -Eq 'lib(crypto|ssl)\.so|not found' <<<"$DEPENDENCIES"; then
  echo "FAIL: verifier has an external OpenSSL dependency or a missing shared library" >&2
  exit 4
fi

WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/nova-openssl-test.XXXXXX")"
cleanup() { rm -rf -- "$WORK_DIR"; }
trap cleanup EXIT

"$OPENSSL_BIN" genpkey -algorithm ED25519 -out "$WORK_DIR/private.pem"
"$OPENSSL_BIN" pkey -in "$WORK_DIR/private.pem" -pubout -out "$WORK_DIR/public.pem"
printf 'NOVA signed manifest test\nrelease=0.1.0-test\n' >"$WORK_DIR/manifest.json"

"$OPENSSL_BIN" pkeyutl -sign -rawin \
  -inkey "$WORK_DIR/private.pem" \
  -in "$WORK_DIR/manifest.json" \
  -out "$WORK_DIR/manifest.sig"

"$OPENSSL_BIN" pkeyutl -verify -pubin \
  -inkey "$WORK_DIR/public.pem" \
  -rawin -in "$WORK_DIR/manifest.json" \
  -sigfile "$WORK_DIR/manifest.sig"

cp "$WORK_DIR/manifest.json" "$WORK_DIR/manifest-tampered.json"
printf 'tampered=true\n' >>"$WORK_DIR/manifest-tampered.json"
if "$OPENSSL_BIN" pkeyutl -verify -pubin \
  -inkey "$WORK_DIR/public.pem" \
  -rawin -in "$WORK_DIR/manifest-tampered.json" \
  -sigfile "$WORK_DIR/manifest.sig"; then
  echo "FAIL: modified manifest was accepted" >&2
  exit 5
fi

"$OPENSSL_BIN" genpkey -algorithm ED25519 -out "$WORK_DIR/wrong-private.pem"
"$OPENSSL_BIN" pkey -in "$WORK_DIR/wrong-private.pem" -pubout -out "$WORK_DIR/wrong-public.pem"
if "$OPENSSL_BIN" pkeyutl -verify -pubin \
  -inkey "$WORK_DIR/wrong-public.pem" \
  -rawin -in "$WORK_DIR/manifest.json" \
  -sigfile "$WORK_DIR/manifest.sig"; then
  echo "FAIL: signature verified with an unauthorized key" >&2
  exit 6
fi

printf 'abc' >"$WORK_DIR/payload"
DIGEST_LINE="$("$OPENSSL_BIN" dgst -sha256 -r "$WORK_DIR/payload")"
ACTUAL_DIGEST="$(cut -d ' ' -f 1 <<<"$DIGEST_LINE")"
EXPECTED_DIGEST="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
[[ "$ACTUAL_DIGEST" == "$EXPECTED_DIGEST" ]] || {
  printf 'FAIL: SHA-256 mismatch: %s\n' "$ACTUAL_DIGEST" >&2
  exit 7
}

echo "PASS: OpenSSL version, Ed25519 positive/negative cases, SHA-256 vector and OpenSSL linkage checks."
