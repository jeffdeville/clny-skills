#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
dest=${1:?provide a new directory}
mkdir "$dest"
git -C "$dest" init -q
git -C "$dest" fast-import --quiet < "$src/catalog.gitstream"
git -C "$dest" switch -q trial/integrated
