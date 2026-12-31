#!/bin/bash
# h2nx on Linux: opens the installer in your browser.
#
# In a terminal, from this folder:   bash "h2nx for Linux.sh"
# You can put the path of your .iso after it: it is then already chosen.
#
#   --terminal [options]   without the page, all in the terminal
#                          (--terminal --help lists the options)
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 1
if [ "${1:-}" = --terminal ]; then
    shift
    exec bash "$HERE/scripts/page-build.sh" "$@"
fi
[ "$(uname -s)" = Linux ] || { echo "This file is for Linux."; exit 1; }
command -v python3 >/dev/null || { echo "Python 3 is missing: install it with your distribution's software (package python3), then start this again."; exit 1; }
# What is missing is installed here, where sudo can ask for a password; the page then needs nothing.
bash "$HERE/scripts/page-build.sh" --setup || exit 1
exec python3 -I "$HERE/installer/page/app.py" "$@"
