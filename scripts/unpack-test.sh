#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
(cd dist && sha256sum -c ics55_ecos_touchkey-0.1.0-b7-source.tar.gz.sha256)
tar xzf dist/ics55_ecos_touchkey-0.1.0-b7-source.tar.gz -C "$work"
cd "$work/ics55_ecos_touchkey"
sha256sum -c --quiet source.sha256
[[ ! -e internal && ! -e local.mk && ! -e build ]]
make test
