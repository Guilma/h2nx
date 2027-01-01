#!/bin/bash
# h2nx's multiplayer server on a Mac.
#
# In Terminal: type  bash  and a space, drag this file onto the window, press Enter.
# With nothing after it, it asks what to do. --help lists the options.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 1
[ "$(uname -s)" = Darwin ] || { echo "This file is for macOS. On Linux, use \"h2nx server for Linux.sh\"."; exit 1; }
# Python comes with Apple's developer tools
if ! xcode-select -p >/dev/null 2>&1; then
    echo "The server needs Apple's developer tools (free)."
    echo "macOS is about to offer them in a window: click Install. The rest is automatic."
    xcode-select --install 2>/dev/null
    until xcode-select -p >/dev/null 2>&1; do printf '.'; sleep 10; done
    echo
fi
exec /usr/bin/env python3 -I "$HERE/server/h2nx_server.py" "$@"
