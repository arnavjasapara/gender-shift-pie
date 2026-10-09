#!/usr/bin/env bash
# Run every language in turn (most of a day on a laptop). Each script can also be run alone.
set -euo pipefail; cd "$(dirname "$0")"
for s in sanskrit german russian romance latin greek scores; do bash $s.sh; done
