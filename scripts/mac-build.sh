#!/bin/bash
# h2nx sur un Mac, dans le Terminal : de votre image disque de Halo 2 au
# fichier h2nx.nro. L'interface (installer/mac/app.py) lance ce programme.
#
#   bash "h2nx pour Mac.command" --terminal [options]
#
#   --disc FICHIER   l'image du disque (.iso ou .xiso) ; sinon une fenêtre la demande
#   --to CIBLE       copier aussi sur la Switch : /Volumes/NOM (carte SD) ou
#                    192.168.0.12:5000 (Wi-Fi, écran FTP de Sphaira ou ftpd)
#   --avec-image     préparer aussi l'image du disque : plus petite, et découpée
#                    pour une carte FAT32
#   --complet        le dossier de jeu complet, comme sur Linux
#   --sans-effets    sans la réverbération ni les voix radio (plus rapide)
#   --jobs N         fichiers compilés à la fois, si le Mac manque de mémoire
#   --verifier       dire ce qui est installé et ce qui manque, sans rien faire
#   --copier         seulement copier vers --to ce qui est déjà fabriqué
#   --decouper       seulement découper l'image du disque pour une carte FAT32
#
# Sans Docker ni machine virtuelle : les outils sont ceux de Homebrew et de
# devkitPro, installés une fois. Relancez-le après un arrêt ou une mise à
# jour : ce qui est fait n'est pas refait. (macOS 13 ou plus récent)
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
ROOT="$PWD"
. "$ROOT/scripts/compat.sh"

DISC="" TO="" CHECK=0 COPY=0 SPLIT=0 BUILD=(--no-container) MODE=(--on-switch)
FORMULAS="cmake ninja python shaderc spirv-tools sdl2 openssl@3 xz pkgconf"
DKP="${DEVKITPRO:-/opt/devkitpro}"
DKP_PKG="https://github.com/devkitPro/pacman/releases/latest/download/devkitpro-pacman-installer.pkg"
LAST="$ROOT/build/derniere-image.txt"
OUT="$ROOT/out/switch/h2nx"

titre() { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
bon()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
manque(){ printf '  \033[33m•\033[0m %s\n' "$*"; }
GUI="${H2NX_GUI:-}"        # l'interface : lignes @@ en plus, et des fenêtres pour les questions
step()  { [ -z "$GUI" ] || echo "@@step $1"; }
detail(){ [ -z "$GUI" ] || echo "@@detail $*"; }
fin()   {
    printf '\n\033[31mArrêt : %s\033[0m\n' "$*" >&2
    [ -z "$GUI" ] || printf '@@error %s\n' "$(printf '%s' "$*" | tr '\n' ' ')"
    exit 1
}
# sudo, avec la fenêtre de mot de passe de l'interface quand il y en a une
root()  { if [ -n "${SUDO_ASKPASS:-}" ]; then sudo -A "$@"; else sudo "$@"; fi; }
oui()   {   # question, oui par défaut
    local r
    if [ -n "$GUI" ]; then
        osascript -e 'on run argv' -e 'display dialog (item 1 of argv) with title "h2nx" buttons {"Non", "Oui"} default button "Oui" cancel button "Non"' \
            -e 'end run' "$1" >/dev/null 2>&1
        return
    fi
    [ -t 0 ] || return 1
    printf '%s [O/n] ' "$1"
    read -r r || return 1
    case "$r" in [nN]*) return 1 ;; *) return 0 ;; esac
}

while [ $# -gt 0 ]; do
    case "$1" in
    --disc)        [ $# -ge 2 ] || fin "--disc attend un fichier"; DISC="$2"; shift 2 ;;
    --to)          [ $# -ge 2 ] || fin "--to attend une carte SD ou une adresse"; TO="$2"; shift 2 ;;
    --jobs)        [ $# -ge 2 ] || fin "--jobs attend un nombre"; BUILD+=(--jobs "$2"); shift 2 ;;
    --complet)     MODE=(); shift ;;
    --avec-image)  MODE+=(--with-disc); shift ;;
    --copier)      COPY=1; shift ;;
    --decouper)    SPLIT=1; shift ;;
    --sans-effets) BUILD+=(--no-effects); shift ;;
    --verifier)    CHECK=1; shift ;;
    -h|--help)     sed -n '2,23p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)             fin "option inconnue : $1 (voir --help)" ;;
    esac
done
[ "$H2NX_OS" = Darwin ] || fin "ce programme est pour macOS ; ailleurs, utilisez build.sh"

clean_card() {      # $1 : la carte. Seul le dossier h2nx est touché.
    # macOS met sur les dossiers un drapeau « archive » avec lequel la Switch
    # les prend pour des fichiers découpés, et laisse des fichiers ._nom.
    chflags -R arch "$1/switch/h2nx" 2>/dev/null || chflags arch "$1/switch/h2nx" "$1/switch/h2nx/game" 2>/dev/null
    find "$1/switch/h2nx" \( -name '._*' -o -name .DS_Store \) -delete 2>/dev/null
    chflags arch "$1/switch" 2>/dev/null
    sync
}
copy_to() {
    python3 "$ROOT/scripts/to-switch.py" --check "$1" >/dev/null || return 1
    python3 "$ROOT/scripts/to-switch.py" "$OUT" "$1" | while IFS= read -r line; do
        [ -z "$GUI" ] || { echo "$line"; continue; }
        case "$line" in "@@detail "*) printf '\r  %s        ' "${line#@@detail }" ;; esac
    done
    [ "${PIPESTATUS[0]}" = 0 ] || return 1
    echo
    if [ -d "$1" ]; then clean_card "$1"; fi
}

if [ $COPY = 1 ]; then
    { [ -f "$OUT/h2nx.nro" ] || [ -f "$OUT/halo2.xiso.00" ]; } && [ -n "$TO" ] || fin "rien à copier, ou pas de --to"
    step copy
    copy_to "$TO" || fin "la copie s'est arrêtée. Vérifiez la carte, ou l'écran FTP de la Switch, et recommencez : seul ce qui manque sera copié."
    exit 0
fi

# ---- découper l'image, sans rien fabriquer --------------------------------
if [ $SPLIT = 1 ]; then
    if [ -z "$DISC" ] && [ -f "$LAST" ]; then DISC="$(cat "$LAST")"; fi
    [ -f "$DISC" ] || fin "dites où est l'image : --disc \"Halo 2.iso\""
    step image
    need=$(($(wc -c < "$DISC") / 1073741824 + 1))
    if [ ! -f "$OUT/halo2.xiso.00" ] && [ "$(df -Pk "$ROOT" | awk 'NR == 2 { print int($4 / 1048576) }')" -lt "$need" ]; then
        fin "il faut environ $need Go libres sur ce disque pour la version découpée"
    fi
    mkdir -p "$OUT"
    H2NX_PROGRESS="${GUI:+1}" python3 "$ROOT/scripts/make-sd-image.py" --if-changed "$DISC" "$OUT" ||
        fin "l'image n'a pas pu être découpée (voir au-dessus)"
    bon "à copier dans switch/h2nx, tous les fichiers halo2.xiso ensemble :"
    for f in "$OUT"/halo2.xiso.[0-9][0-9]; do echo "      ${f##*/}"; done
    exit 0
fi

# ---- ce qu'il faut --------------------------------------------------------
has_formula() { [ -d "$(brew --prefix 2>/dev/null)/opt/$1" ]; }
missing_formulas() {
    local f
    for f in $FORMULAS; do has_formula "$f" || printf '%s ' "$f"; done
}
has_dkp() { [ -x "$DKP/portlibs/switch/bin/aarch64-none-elf-cmake" ] && [ -d "$DKP/portlibs/switch/lib/cmake/SDL2" ]; }
dkp_runs() { "$DKP/devkitA64/bin/aarch64-none-elf-gcc" --version >/dev/null 2>&1; }
free_gb() { df -Pk "$1" 2>/dev/null | awk 'NR == 2 { print int($4 / 1048576) }'; }

titre "Vérification du Mac"
bon "macOS $(sw_vers -productVersion) ($(uname -m)), $(sysctl -n hw.ncpu) cœurs, $(($(sysctl -n hw.memsize) / 1073741824)) Go de mémoire"
clt=0; xcode-select -p >/dev/null 2>&1 && clt=1
brew=0; command -v brew >/dev/null && brew=1
if [ $clt = 1 ]; then bon "outils de développement d'Apple"; else manque "outils de développement d'Apple : à installer"; fi
if [ $brew = 1 ]; then bon "Homebrew"; else manque "Homebrew : à installer"; fi
need=""
if [ $brew = 1 ]; then need="$(missing_formulas)"; else need="$FORMULAS"; fi
if [ -z "$need" ]; then bon "programmes de Homebrew"; else manque "de Homebrew : $need"; fi
if has_dkp; then bon "devkitPro (compilateur Switch)"; else manque "devkitPro (compilateur Switch) : à installer"; fi
space=20
[ -f "$ROOT/build-switch/h2nx.nro" ] && space=6
free="$(free_gb "$ROOT")"
if [ "${free:-0}" -ge $space ]; then bon "$free Go libres sur le disque"; else manque "$free Go libres : il en faut $space"; fi
[ $CHECK = 0 ] || exit 0
[ "${free:-0}" -ge $space ] || fin "il faut environ $space Go libres sur ce disque ; il y en a ${free:-0}"

# ---- l'image du disque : demandée d'abord, le reste se fait sans vous -----
if [ -z "$DISC" ] && [ -f "$LAST" ]; then
    DISC="$(cat "$LAST")"
    if [ -f "$DISC" ]; then bon "image du disque, comme la dernière fois : $DISC"; else DISC=""; fi
fi
if [ -z "$DISC" ]; then
    titre "Votre image disque de Halo 2"
    echo "  Choisissez-la dans la fenêtre qui s'ouvre (.iso ou .xiso, version USA/Europe)."
    DISC="$(osascript -e 'activate' -e 'POSIX path of (choose file with prompt "Votre image disque de Halo 2 (Xbox, USA/Europe)")' 2>/dev/null)" ||
        fin "aucune image choisie"
fi
[ -e "$DISC" ] || fin "ce fichier n'existe pas : $DISC"
# Pas deux heures d'installation pour une mauvaise image : la signature du
# disque, au début de sa partition de jeu.
if [ -f "$DISC" ] && command -v python3 >/dev/null && [ $clt = 1 ]; then
    python3 -I - "$DISC" <<'PY' || fin "ce n'est pas une image de disque Xbox : $DISC"
import sys
with open(sys.argv[1], "rb") as f:
    for base in (0, 0xFD90000, 0x18300000, 0x2080000):
        f.seek(base + 32 * 2048)
        if f.read(20) == b"MICROSOFT*XBOX*MEDIA":
            sys.exit(0)
sys.exit(1)
PY
    bon "c'est bien une image de disque Xbox"
fi
mkdir -p "$ROOT/build"
printf '%s\n' "$DISC" > "$LAST"

step tools
# ---- installer ce qui manque ----------------------------------------------
caffeinate -i -w $$ &      # le Mac ne s'endort pas pendant le travail

if [ $clt = 0 ]; then
    titre "Outils de développement d'Apple"
    echo "  Une fenêtre de macOS va les proposer : cliquez sur Installer."
    xcode-select --install 2>/dev/null
    printf '  En attente de la fin de leur installation'
    until xcode-select -p >/dev/null 2>&1; do printf '.'; sleep 10; done
    echo
fi

if [ $brew = 0 ]; then
    titre "Homebrew"
    echo "  Homebrew (https://brew.sh) installe les programmes libres dont la compilation a besoin."
    oui "  L'installer maintenant, avec son programme officiel ?" ||
        fin "installez Homebrew depuis https://brew.sh puis relancez"
    installer="$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" ||
        fin "Homebrew n'a pas pu être téléchargé : vérifiez la connexion à Internet"
    detail "Homebrew (macOS demande votre mot de passe)"
    if [ -n "$GUI" ]; then export NONINTERACTIVE=1; fi
    /bin/bash -c "$installer" || fin "l'installation de Homebrew n'a pas abouti"
    . "$ROOT/scripts/compat.sh"         # son dossier, dans PATH
    command -v brew >/dev/null || fin "Homebrew est installé mais introuvable : relancez"
fi

rosetta() {
    if [ -z "$GUI" ]; then softwareupdate --install-rosetta; return; fi
    oui "Le compilateur a besoin de Rosetta, la traduction Intel d'Apple. L'installer, et accepter sa licence (apple.com/legal/sla) ?" &&
        softwareupdate --install-rosetta --agree-to-license
}

need="$(missing_formulas)"
if [ -n "$need" ]; then
    titre "Programmes de Homebrew : $need"
    detail "Programmes de Homebrew : $need"
    # shellcheck disable=SC2086
    brew install $need || fin "Homebrew n'a pas pu tout installer (voir au-dessus)"
fi

if ! has_dkp; then
    titre "devkitPro, le compilateur pour la Switch"
    detail "devkitPro, le compilateur pour la Switch (macOS demande votre mot de passe)"
    echo "  Il s'installe dans /opt/devkitpro (environ 1,5 Go). macOS demande votre mot de passe :"
    echo "  c'est à lui que vous le donnez, il ne s'affiche pas pendant la saisie."
    pacman=""
    find_pacman() {
        local p
        for p in "$DKP/pacman/bin/dkp-pacman" /usr/local/bin/dkp-pacman; do
            if [ -x "$p" ]; then pacman="$p"; return 0; fi
        done
        return 1
    }
    if ! find_pacman; then
        tmp="$(mktemp -d)"
        curl -fL --progress-bar -o "$tmp/devkitpro.pkg" "$DKP_PKG" ||
            fin "devkitPro n'a pas pu être téléchargé : vérifiez la connexion à Internet"
        root installer -pkg "$tmp/devkitpro.pkg" -target / || fin "l'installation de devkitPro n'a pas abouti"
        rm -rf "$tmp"
        find_pacman || fin "devkitPro est installé mais dkp-pacman est introuvable"
    fi
    if ! "$pacman" --version >/dev/null 2>&1 && [ "$(uname -m)" = arm64 ] && ! /usr/bin/pgrep -q oahd; then
        echo "  devkitPro a besoin de Rosetta, la traduction Intel d'Apple."
        rosetta || fin "Rosetta n'a pas été installé"
    fi
    root "$pacman" -Sy --needed --noconfirm switch-dev switch-sdl2 switch-zlib ||
        fin "devkitPro n'a pas pu installer les outils Switch (voir au-dessus ; relancer suffit souvent)"
    has_dkp || fin "les outils Switch de devkitPro sont incomplets dans $DKP"
fi
if ! dkp_runs && [ "$(uname -m)" = arm64 ]; then
    echo "  Le compilateur de devkitPro a besoin de Rosetta, la traduction Intel d'Apple."
    rosetta || fin "Rosetta n'a pas été installé"
fi
dkp_runs || fin "le compilateur de devkitPro ne démarre pas : $DKP/devkitA64/bin/aarch64-none-elf-gcc --version"
export DEVKITPRO="$DKP"

# ---- la mise à jour 1.5, puis la compilation ------------------------------
step update
titre "Mise à jour 1.5 de Halo 2"
ZIP="$(python3 "$ROOT/scripts/get-update.py" "$ROOT/build/update")" ||
    fin "la mise à jour 1.5 n'a pas pu être téléchargée (github.com/dalves408/halo2-recomp)"
bon "$(basename "$ZIP")"

H2NX_PROGRESS="${GUI:+1}" bash "$ROOT/build.sh" "${BUILD[@]}" ${MODE[@]+"${MODE[@]}"} --disc "$DISC" --update "$ZIP" ||
    fin "la compilation s'est arrêtée. Le message est au-dessus ; relancer reprend où elle en était.
Mémoire insuffisante ? Relancez avec --jobs 2."

# ---- sur la carte SD ------------------------------------------------------
if [ -n "$GUI" ]; then exit 0; fi      # la copie : une autre fois, à la demande (--copier)
titre "C'est prêt"
du -sh "$OUT" | awk '{ print "  " $1 }'
echo "  $OUT"
if [ -z "$TO" ] && [ -t 0 ]; then
    for v in /Volumes/*; do     # une carte de Switch : elle a un dossier Nintendo ou switch
        if [ -w "$v" ] && { [ -d "$v/Nintendo" ] || [ -d "$v/atmosphere" ]; } &&
            oui "  Carte SD trouvée : $v. Y copier h2nx maintenant ?"; then
            TO="$v"
            break
        fi
    done
fi
if [ -n "$TO" ]; then
    titre "Copie vers $TO"
    copy_to "$TO" || fin "la copie s'est arrêtée. Vérifiez la carte ou l'écran FTP de la Switch, puis relancez :
seuls les fichiers qui manquent seront copiés."
    bon "copié. Éjectez la carte avant de la retirer."
else
    open "$ROOT/out/switch"
    cat <<'FIN'

  Copiez h2nx.nro dans le dossier switch/h2nx de la carte SD (créez-le s'il
  n'existe pas), et votre image .iso à côté. Ne remplacez pas le dossier switch
  entier : le Finder effacerait vos autres homebrews.
  Si la Switch ne voit pas h2nx après une copie par le Finder : dans Hekate,
  Tools > Arch bit • RCM • Touch > Fix Archive Bit.
FIN
fi
cat <<'FIN'

  Sur la Switch : maintenez R en lançant un jeu pour ouvrir le menu Homebrew,
  puis lancez h2nx. La première fois, il prépare les graphismes : laissez la
  Switch branchée.
  h2nx.nro contient le code de votre copie du jeu : gardez-le pour vous.
FIN
