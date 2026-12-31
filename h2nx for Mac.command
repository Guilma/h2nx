#!/bin/bash
# h2nx on a Mac: opens the installer in your browser.
#
# In Terminal: type  bash  and a space, drag this file onto the window, press Enter.
# You can drag your .iso after it, on the same line: it is then already chosen.
#
#   --terminal [options]   without the page, all in Terminal
#                          (--terminal --help lists the options)
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 1
if [ "${1:-}" = --terminal ]; then
    shift
    exec bash "$HERE/scripts/page-build.sh" "$@"
fi
[ "$(uname -s)" = Darwin ] || { echo "This file is for macOS. On Linux, use \"h2nx for Linux.sh\"."; exit 1; }
# Python comes with Apple's developer tools
if ! xcode-select -p >/dev/null 2>&1; then
    echo "h2nx needs Apple's developer tools (free)."
    echo "macOS is about to offer them in a window: click Install. The rest is automatic."
    xcode-select --install 2>/dev/null
    until xcode-select -p >/dev/null 2>&1; do printf '.'; sleep 10; done
    echo
fi
exec /usr/bin/env python3 -I "$HERE/installer/page/app.py" "$@"
