#!/usr/bin/env bash
# Build a project-controlled OpenSSL verifier from the official upstream source.
# This script runs in CI/build environments, never on the end-user host.
set -Eeuo pipefail

OPENSSL_VERSION="3.5.10"
OPENSSL_SHA256="809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03"
OPENSSL_PRIMARY_FINGERPRINT="B146647E45A7B33947AB226B2A2C87D161692D40"

case "$(uname -m)" in
  x86_64)
    OPENSSL_TARGET="linux-x86_64"
    NOVA_ARCH="x86_64"
    ;;
  aarch64)
    OPENSSL_TARGET="linux-aarch64"
    NOVA_ARCH="aarch64"
    ;;
  *)
    printf 'ERROR: unsupported build architecture: %s\n' "$(uname -m)" >&2
    exit 2
    ;;
esac
OUTPUT_DIR="${1:?Usage: build_openssl_verifier.sh OUTPUT_DIR}"

# Resolve the output directory before changing into the temporary source tree.
mkdir -p -- "$OUTPUT_DIR"
OUTPUT_DIR="$(cd -- "$OUTPUT_DIR" && pwd -P)"

for tool in curl gpg sha256sum tar make perl gcc; do
  command -v "$tool" >/dev/null 2>&1 || {
    printf 'ERROR: build dependency not found: %s\n' "$tool" >&2
    exit 2
  }
done

WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/nova-openssl-build.XXXXXX")"
cleanup() {
  rm -rf -- "$WORK_DIR"
}
trap cleanup EXIT

SOURCE_NAME="openssl-${OPENSSL_VERSION}.tar.gz"
BASE_URL="https://github.com/openssl/openssl/releases/download/openssl-${OPENSSL_VERSION}"
SOURCE_URL="${BASE_URL}/${SOURCE_NAME}"
SIGNATURE_URL="${SOURCE_URL}.asc"
KEYS_URL="https://openssl-library.org/source/pubkeys.asc"

curl --fail --location --silent --show-error --retry 3 \
  --proto '=https' --proto-redir '=https' --tlsv1.2 --output "$WORK_DIR/$SOURCE_NAME" "$SOURCE_URL"
curl --fail --location --silent --show-error --retry 3 \
  --proto '=https' --proto-redir '=https' --tlsv1.2 --output "$WORK_DIR/$SOURCE_NAME.asc" "$SIGNATURE_URL"
curl --fail --location --silent --show-error --retry 3 \
  --proto '=https' --proto-redir '=https' --tlsv1.2 --output "$WORK_DIR/pubkeys.asc" "$KEYS_URL"

printf '%s  %s\n' "$OPENSSL_SHA256" "$WORK_DIR/$SOURCE_NAME" | sha256sum --check

export GNUPGHOME="$WORK_DIR/gnupg"
mkdir -m 700 "$GNUPGHOME"
gpg --batch --import "$WORK_DIR/pubkeys.asc"

set +e
gpg --batch --status-fd 1 --verify \
  "$WORK_DIR/$SOURCE_NAME.asc" "$WORK_DIR/$SOURCE_NAME" \
  >"$WORK_DIR/gpg-status.txt" 2>"$WORK_DIR/gpg-stderr.txt"
GPG_STATUS=$?
set -e
cat "$WORK_DIR/gpg-stderr.txt" >&2
if [[ "$GPG_STATUS" -ne 0 ]]; then
  echo "ERROR: upstream OpenSSL source signature verification failed." >&2
  exit 3
fi

VALIDSIG="$(awk '$1=="[GNUPG:]" && $2=="VALIDSIG" {print $3, $NF}' "$WORK_DIR/gpg-status.txt" | tail -n 1)"
read -r SIGNING_FINGERPRINT PRIMARY_FINGERPRINT <<<"$VALIDSIG"
if [[ "$SIGNING_FINGERPRINT" != "$OPENSSL_PRIMARY_FINGERPRINT" &&
      "$PRIMARY_FINGERPRINT" != "$OPENSSL_PRIMARY_FINGERPRINT" ]]; then
  echo "ERROR: OpenSSL source signature does not chain to the pinned upstream primary key." >&2
  printf 'Observed VALIDSIG: %s\n' "$VALIDSIG" >&2
  exit 4
fi

mkdir "$WORK_DIR/source"
tar -xzf "$WORK_DIR/$SOURCE_NAME" -C "$WORK_DIR/source" --no-same-owner
cd "$WORK_DIR/source/openssl-${OPENSSL_VERSION}"

PREFIX="/opt/nova-bootstrap/openssl-${OPENSSL_VERSION}"
./Configure "$OPENSSL_TARGET" \
  no-shared no-tests no-docs no-zlib no-engine no-async no-legacy \
  --prefix="$PREFIX" --openssldir="$PREFIX/ssl"

make -j"${BUILD_JOBS:-2}"
STAGE_DIR="$WORK_DIR/stage"
make install_sw DESTDIR="$STAGE_DIR"

BUILT_OPENSSL="$STAGE_DIR$PREFIX/bin/openssl"
[[ -x "$BUILT_OPENSSL" ]] || {
  echo "ERROR: OpenSSL executable was not produced at the expected path." >&2
  exit 5
}

mkdir -p "$OUTPUT_DIR"
install -m 0755 "$BUILT_OPENSSL" "$OUTPUT_DIR/openssl"
{
  printf 'openssl_version=%s\n' "$OPENSSL_VERSION"
  printf 'source_sha256=%s\n' "$OPENSSL_SHA256"
  printf 'source_primary_fingerprint=%s\n' "$OPENSSL_PRIMARY_FINGERPRINT"
  printf 'target=linux-%s\n' "$NOVA_ARCH"
  printf 'configure_options=no-shared no-tests no-docs no-zlib no-engine no-async no-legacy\n'
} >"$OUTPUT_DIR/build-info.txt"
sha256sum "$OUTPUT_DIR/openssl" >"$OUTPUT_DIR/openssl.sha256"

printf 'Built verifier: %s\n' "$OUTPUT_DIR/openssl"
"$OUTPUT_DIR/openssl" version
