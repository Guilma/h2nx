#!/bin/bash
# h2nx's multiplayer server on Linux.
#
# In a terminal, from this folder:   bash "h2nx server for Linux.sh"
# With nothing after it, it asks what to do. --help lists the options; --relay starts at once, for a rented machine.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 1
[ "$(uname -s)" = Linux ] || { echo "This file is for Linux."; exit 1; }
command -v python3 >/dev/null || { echo "Python 3 is missing: install it with your distribution's software (package python3), then start this again."; exit 1; }
exec python3 -I "$HERE/server/h2nx_server.py" "$@"
