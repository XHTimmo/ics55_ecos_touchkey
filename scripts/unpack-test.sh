#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
archive="ics55_ecos_touchkey-$(<VERSION)-source.tar.gz"
(cd dist && sha256sum -c "$archive.sha256")
tar xzf "dist/$archive" -C "$work"
cd "$work/ics55_ecos_touchkey"
sha256sum -c --quiet source.sha256
[[ ! -e internal && ! -e local.mk && ! -e build ]]
make test
if [[ ${CHECK_SOC:-0} == 1 ]]; then make soc; fi
