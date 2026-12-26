#!/bin/bash
# h2nx sur un Mac : ouvre l'interface (installer/mac/app.py) dans le navigateur.
# Double-cliquez ce fichier, ou dans le Terminal : bash "h2nx pour Mac.command"
#
#   --terminal [options]   sans interface, tout dans le Terminal
#                          (--terminal --help donne les options)
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
if [ "${1:-}" = --terminal ]; then
    shift
    exec bash scripts/mac-build.sh "$@"
fi
[ "$(uname -s)" = Darwin ] || { echo "Ce programme est pour macOS ; ailleurs, utilisez build.sh."; exit 1; }
# Python vient avec les outils de développement d'Apple
if ! xcode-select -p >/dev/null 2>&1; then
    echo "h2nx a besoin des outils de développement d'Apple (gratuits)."
    echo "Une fenêtre de macOS va les proposer : cliquez sur Installer. La suite est automatique."
    xcode-select --install 2>/dev/null
    until xcode-select -p >/dev/null 2>&1; do printf '.'; sleep 10; done
    echo
fi
exec /usr/bin/env python3 -I installer/mac/app.py "$@"
