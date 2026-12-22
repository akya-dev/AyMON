#!/usr/bin/env bash
# Python 3.11 and numpy for the examples that run a Python script (gauge, pycall): the
# engine carries a Python module per version, the runtime is the machine's. Nothing is
# installed while examples.conf publishes none of them.
#   Debian 12      the distribution's own python3.11 and python3-numpy
#   Ubuntu         has no 3.11: the deadsnakes PPA, held to the python3.11 packages alone
#                  (a pin: it can never replace a package of Ubuntu's), numpy from PyPI for
#                  that Python only. The system's python3 is not touched. NOTE: automatic
#                  security updates do not cover the PPA or PyPI -- run this step again.
set -euo pipefail
. /opt/aymon-demo/kit/lib.sh
load_env
NUMPY=2.4.6                      # what the gauge example was tried with

examples | awk '{print $4}' | grep -qxE 'PRJEDU_(gauge|pycall)' || { note "no example needs Python"; exit 0; }
export DEBIAN_FRONTEND=noninteractive
. /etc/os-release
case "$ID:$VERSION_ID" in
debian:12)
    apt-get install -y -q --no-install-recommends libpython3.11 python3-numpy
    ;;
ubuntu:*)
    # the pin first, so that no apt run ever sees the PPA without it
    cat >/etc/apt/preferences.d/aymon-demo-deadsnakes <<'PIN'
# AyMON public demo (steps/15-python.sh): from the deadsnakes PPA the python3.11 packages only
Package: *
Pin: release o=LP-PPA-deadsnakes
Pin-Priority: -1

Package: python3.11 python3.11-* libpython3.11 libpython3.11-*
Pin: release o=LP-PPA-deadsnakes
Pin-Priority: 500
PIN
    if ! ls /etc/apt/sources.list.d/deadsnakes-* >/dev/null 2>&1; then
        command -v add-apt-repository >/dev/null || \
            apt-get install -y -q --no-install-recommends software-properties-common gpg-agent
        add-apt-repository -y -n ppa:deadsnakes/ppa
    fi
    apt-get update -q
    apt-get install -y -q --no-install-recommends python3.11 libpython3.11 python3.11-venv
    site=/usr/local/lib/python3.11/dist-packages
    if [ "$(python3.11 -c 'import numpy; print(numpy.__version__)' 2>/dev/null || true)" != "$NUMPY" ]; then
        tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
        python3.11 -m venv "$tmp/venv"          # its pip, for this one install
        "$tmp/venv/bin/pip" install -q --disable-pip-version-check --only-binary :all: \
            --upgrade --target "$site" "numpy==$NUMPY"
        chmod -R go+rX "$site"
    fi
    ;;
*) die "$PRETTY_NAME: no Python 3.11 known here for the Python examples (gauge, pycall)" ;;
esac
ver=$(python3.11 -c 'import sys, numpy; print("%d.%d.%d, numpy %s" % (*sys.version_info[:3], numpy.__version__))')
# as the engine's module asks for it: by name, from the dynamic linker
python3.11 -c 'import ctypes; ctypes.CDLL("libpython3.11.so.1.0")' || die "libpython3.11.so.1.0 cannot be loaded"
note "Python $ver"
