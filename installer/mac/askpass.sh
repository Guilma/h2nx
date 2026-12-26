#!/bin/bash
# sudo appelle ceci (SUDO_ASKPASS) quand l'interface installe Homebrew ou
# devkitPro : le mot de passe va de cette fenêtre à sudo, et nulle part ailleurs.
exec osascript -e 'activate' -e 'text returned of (display dialog "h2nx installe ses outils de compilation (Homebrew, devkitPro). Votre mot de passe de session Mac est transmis à sudo, et n’est pas conservé." with title "h2nx" default answer "" with hidden answer buttons {"Annuler", "OK"} default button "OK" cancel button "Annuler" with icon caution)'
