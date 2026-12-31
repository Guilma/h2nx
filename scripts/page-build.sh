#!/bin/bash
# From your Halo 2 disc image to h2nx.nro, on a Mac or on Linux.
# The page (installer/page/app.py) runs this program. On Windows,
# installer/page/windows.py runs it inside a small Linux of its own (WSL).
#
#   bash "h2nx for Mac.command" --terminal [options]
#   bash "h2nx for Linux.sh" --terminal [options]
#
#   --disc FILE      the disc image (.iso or .xiso); on a Mac, without it, a window asks
#   --to TARGET      copy to the Switch too: the SD card's folder or
#                    192.168.0.12:5000 (Wi-Fi, the FTP screen of Sphaira or ftpd)
#   --with-disc      prepare the disc image too: smaller, and split for a
#                    FAT32 card
#   --full           the whole game folder instead of the disc image
#   --no-effects     without reverb or radio voices (quicker)
#   --jobs N         files compiled at once, if the computer runs out of memory
#   --check          say what is installed and what is missing, and do nothing
#   --setup          only install what is missing (Linux)
#   --copy           only copy what is built already to --to
#   --split          only split the disc image for a FAT32 card
#
# On a Mac the tools are Homebrew's and devkitPro's, without a virtual machine.
# On Linux they are in a container (Podman or Docker). They are installed once.
# Run it again after a stop or an update: what is done already is not done twice.
set -uo pipefail
FROM="$PWD"
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
ROOT="$PWD"
. "$ROOT/scripts/compat.sh"

DISC="" TO="" CHECK=0 SETUP=0 COPY=0 SPLIT=0 BUILD=() MODE=(--on-switch)
WSL="${H2NX_WSL:-}"        # inside Windows: root, in a Debian that is only for this
FORMULAS="cmake ninja python shaderc spirv-tools sdl2 openssl@3 xz pkgconf"
DKP="${DEVKITPRO:-/opt/devkitpro}"
DKP_PKG="https://github.com/devkitPro/pacman/releases/latest/download/devkitpro-pacman-installer.pkg"
LAST="$ROOT/build/last-disc.txt"
OUT="$ROOT/out/switch/h2nx"

title()   { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
good()    { printf '  \033[32m✓\033[0m %s\n' "$*"; }
missing() { printf '  \033[33m•\033[0m %s\n' "$*"; }
GUI="${H2NX_GUI:-}"        # the page: @@ lines as well, and windows for the questions
step()    { [ -z "$GUI" ] || echo "@@step $1"; }
detail()  { [ -z "$GUI" ] || echo "@@detail $*"; }
stop()    {
    printf '\n\033[31mStopped: %s\033[0m\n' "$*" >&2
    [ -z "$GUI" ] || printf '@@error %s\n' "$(printf '%s' "$*" | tr '\n' ' ')"
    exit 1
}
# sudo, with the page's password window when there is one
root()    { if [ -n "${SUDO_ASKPASS:-}" ]; then sudo -A "$@"; else sudo "$@"; fi; }
yes()     {   # a question, yes by default
    local r
    if [ -n "$GUI" ]; then
        [ "$H2NX_OS" = Darwin ] || return 1
        osascript -e 'on run argv' -e 'display dialog (item 1 of argv) with title "h2nx" buttons {"No", "Yes"} default button "Yes" cancel button "No"' \
            -e 'end run' "$1" >/dev/null 2>&1
        return
    fi
    [ -t 0 ] || return 1
    printf '%s [Y/n] ' "$1"
    read -r r || return 1
    case "$r" in [nN]*) return 1 ;; *) return 0 ;; esac
}

while [ $# -gt 0 ]; do
    case "$1" in
    --disc)        [ $# -ge 2 ] || stop "--disc needs a file"; DISC="$2"; shift 2 ;;
    --to)          [ $# -ge 2 ] || stop "--to needs an SD card or an address"; TO="$2"; shift 2 ;;
    --jobs)        [ $# -ge 2 ] || stop "--jobs needs a number"; BUILD+=(--jobs "$2"); shift 2 ;;
    --full)        MODE=(); shift ;;
    --with-disc)   MODE+=(--with-disc); shift ;;
    --copy)        COPY=1; shift ;;
    --split)       SPLIT=1; shift ;;
    --no-effects)  BUILD+=(--no-effects); shift ;;
    --check)       CHECK=1; shift ;;
    --setup)       SETUP=1; shift ;;
    -h|--help)     sed -n '2,29p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)             stop "unknown option: $1 (see --help)" ;;
    esac
done
case "$H2NX_OS" in Darwin|Linux) ;; *) stop "this program is for macOS and Linux" ;; esac

# the paths given are those of the folder this was started from
case "$DISC" in ""|/*) ;; *) DISC="$FROM/$DISC" ;; esac
case "$TO" in ""|/*) ;; *) if [ -d "$FROM/$TO" ]; then TO="$FROM/$TO"; fi ;; esac

clean_card() {      # $1: the card. Only the h2nx folder is touched.
    if [ "$H2NX_OS" != Darwin ]; then sync; return; fi
    # macOS puts an "archive" flag on folders, with which the Switch takes
    # them for split files, and leaves ._name files.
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
    { [ -f "$OUT/h2nx.nro" ] || [ -f "$OUT/halo2.xiso.00" ]; } && [ -n "$TO" ] || stop "nothing to copy, or no --to"
    step copy
    copy_to "$TO" || stop "the copy stopped. Check the card, or the Switch's FTP screen, and try again: only what is missing is copied."
    exit 0
fi

# ---- split the image, and build nothing ------------------------------------
if [ $SPLIT = 1 ]; then
    if [ -z "$DISC" ] && [ -f "$LAST" ]; then DISC="$(cat "$LAST")"; fi
    [ -f "$DISC" ] || stop "say where the image is: --disc \"Halo 2.iso\""
    step image
    need=$(($(wc -c < "$DISC") / 1073741824 + 1))
    if [ ! -f "$OUT/halo2.xiso.00" ] && [ "$(df -Pk "$ROOT" | awk 'NR == 2 { print int($4 / 1048576) }')" -lt "$need" ]; then
        stop "the parts need about $need GB free on this disk"
    fi
    mkdir -p "$OUT"
    H2NX_PROGRESS="${GUI:+1}" python3 "$ROOT/scripts/make-sd-image.py" --if-changed "$DISC" "$OUT" ||
        stop "the image couldn't be split (see above)"
    good "copy to switch/h2nx, all the halo2.xiso files together:"
    for f in "$OUT"/halo2.xiso.[0-9][0-9]; do echo "      ${f##*/}"; done
    exit 0
fi

# ---- what is needed --------------------------------------------------------
has_formula() { [ -d "$(brew --prefix 2>/dev/null)/opt/$1" ]; }
missing_formulas() {
    local f
    for f in $FORMULAS; do has_formula "$f" || printf '%s ' "$f"; done
}
has_dkp() { [ -x "$DKP/portlibs/switch/bin/aarch64-none-elf-cmake" ] && [ -d "$DKP/portlibs/switch/lib/cmake/SDL2" ]; }
dkp_runs() { "$DKP/devkitA64/bin/aarch64-none-elf-gcc" --version >/dev/null 2>&1; }
free_gb() { df -Pk "$1" 2>/dev/null | awk 'NR == 2 { print int($4 / 1048576) }'; }

# Linux: Podman or Docker, in which scripts/Containerfile puts all the tools.
# Without them, the tools of the computer itself if they are all there.
linux_engine() {
    local e
    for e in podman docker; do
        if command -v "$e" >/dev/null 2>&1; then echo "$e"; return; fi
    done
}
native_tools() {
    local t
    has_dkp || return 1
    for t in cmake ninja gcc g++ xz pkg-config glslc spirv-val; do command -v "$t" >/dev/null 2>&1 || return 1; done
    pkg-config --exists sdl2 epoxy vulkan openssl 2>/dev/null
}
install_command() {     # $1: what is missing
    if command -v apt-get >/dev/null; then echo "apt-get install -y $1"
    elif command -v dnf >/dev/null; then echo "dnf install -y $1"
    elif command -v pacman >/dev/null; then echo "pacman -S --needed --noconfirm $1"
    elif command -v zypper >/dev/null; then echo "zypper --non-interactive install $1"
    fi
}

clt=1
if [ "$H2NX_OS" = Darwin ]; then
    title "Checking the Mac"
    good "macOS $(sw_vers -productVersion) ($(uname -m)), $(sysctl -n hw.ncpu) cores, $(($(sysctl -n hw.memsize) / 1073741824)) GB of memory"
    clt=0; xcode-select -p >/dev/null 2>&1 && clt=1
    brew=0; command -v brew >/dev/null && brew=1
    if [ $clt = 1 ]; then good "Apple's developer tools"; else missing "Apple's developer tools: to install"; fi
    if [ $brew = 1 ]; then good "Homebrew"; else missing "Homebrew: to install"; fi
    need=""
    if [ $brew = 1 ]; then need="$(missing_formulas)"; else need="$FORMULAS"; fi
    if [ -z "$need" ]; then good "Homebrew's programs"; else missing "from Homebrew: $need"; fi
    if has_dkp; then good "devkitPro (Switch compiler)"; else missing "devkitPro (Switch compiler): to install"; fi
elif [ -z "$WSL" ]; then
    title "Checking the computer"
    good "$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-Linux}") ($(uname -m)), $(nproc) cores, $(awk '/MemTotal/ { printf "%.0f", $2 / 1048576 }' /proc/meminfo) GB of memory"
    [ "$(uname -m)" = x86_64 ] || missing "h2nx's tools are made for x86-64 computers: this one is not"
    engine="$(linux_engine)"
    if [ -n "$engine" ]; then good "$engine, for the build tools"
    elif native_tools; then good "devkitPro and the other build tools"
    else missing "Podman, for the build tools: to install"; fi
fi
space=20
[ -f "$ROOT/build-switch/h2nx.nro" ] && space=6
free="$(free_gb "$ROOT")"
if [ "${free:-0}" -ge $space ]; then good "$free GB free on the disk"; else missing "$free GB free: $space needed"; fi
[ $CHECK = 0 ] || exit 0
[ "$H2NX_OS" = Darwin ] || [ "$(uname -m)" = x86_64 ] || stop "h2nx's tools are made for x86-64 computers: this one is $(uname -m)"

# ---- Linux: Podman, from the distribution ----------------------------------
if [ "$H2NX_OS" = Linux ] && [ -z "$WSL" ] && [ -z "$engine" ] && ! native_tools; then
    [ -z "$GUI" ] || stop "Podman is missing. Close this page and start \"h2nx for Linux.sh\" in a terminal: it installs it there."
    cmd="$(install_command podman)"
    [ -n "$cmd" ] || stop "install Podman (podman.io), then start this again"
    title "Podman"
    echo "  h2nx is built in a container, which holds all the tools and leaves your system alone."
    echo "  This is needed, once: sudo $cmd"
    yes "  Install it now?" || stop "in a terminal, run this, then start again: sudo $cmd"
    if [ "$(id -u)" = 0 ]; then as_root=""; else as_root=sudo; fi
    case "$cmd" in apt-get*) $as_root apt-get update ;; esac
    # shellcheck disable=SC2086
    $as_root $cmd || stop "your distribution could not install Podman (see above)"
    engine="$(linux_engine)"
    [ -n "$engine" ] || stop "Podman is installed but can't be found: start this again"
fi
[ $SETUP = 0 ] || exit 0
[ "${free:-0}" -ge $space ] || stop "about $space GB must be free on this disk; there are ${free:-0}"

# ---- the disc image: asked for first, the rest goes on without you ---------
if [ -z "$DISC" ] && [ -f "$LAST" ]; then
    DISC="$(cat "$LAST")"
    if [ -f "$DISC" ]; then good "disc image, as last time: $DISC"; else DISC=""; fi
fi
if [ -z "$DISC" ]; then
    [ "$H2NX_OS" = Darwin ] || stop "say where your disc image is: --disc \"Halo 2.iso\""
    title "Your Halo 2 disc image"
    echo "  Choose it in the window that opens (.iso or .xiso, USA/Europe version)."
    DISC="$(osascript -e 'activate' -e 'POSIX path of (choose file with prompt "Your Halo 2 disc image (Xbox, USA/Europe)")' 2>/dev/null)" ||
        stop "no image chosen"
fi
[ -e "$DISC" ] || stop "this file doesn't exist: $DISC"
# No hour of installing for a wrong image: the disc's signature, at the start
# of its game partition.
if [ -f "$DISC" ] && command -v python3 >/dev/null && [ $clt = 1 ]; then
    python3 -I - "$DISC" <<'PY' || stop "this isn't an Xbox disc image: $DISC"
import sys
with open(sys.argv[1], "rb") as f:
    for base in (0, 0xFD90000, 0x18300000, 0x2080000):
        f.seek(base + 32 * 2048)
        if f.read(20) == b"MICROSOFT*XBOX*MEDIA":
            sys.exit(0)
sys.exit(1)
PY
    good "it is an Xbox disc image"
fi
mkdir -p "$ROOT/build"
printf '%s\n' "$DISC" > "$LAST"

step tools
# ---- install what is missing -----------------------------------------------
if [ -n "$WSL" ]; then
    # as installer/windows/bootstrap.sh and scripts/setup-run.sh do
    BUILD+=(--no-container)
    export DEBIAN_FRONTEND=noninteractive
    if ! command -v python3 >/dev/null || ! command -v curl >/dev/null; then
        detail "Getting the first tools"
        dpkg --configure -a >/dev/null 2>&1 || true
        { apt-get update -q && apt-get install -y -q --no-install-recommends curl ca-certificates python3; } ||
            stop "the first tools couldn't be installed: check the Internet connection and try again"
    fi
    H2NX_PROGRESS="${GUI:+1}" bash "$ROOT/scripts/setup-tools.sh" ||
        stop "the build tools couldn't be downloaded: check the Internet connection and try again"
elif [ "$H2NX_OS" = Linux ]; then
    if [ -n "$engine" ]; then
        BUILD+=(--container)
        "$engine" info >/dev/null 2>&1 || stop "$engine doesn't answer. Is it running, and may you use it? (Try in a terminal: $engine info)"
        title "The build tools, in a container ($engine)"
        detail "Getting the build tools (about 1 GB the first time)"
        "$engine" build -t h2nx-build -f "$ROOT/scripts/Containerfile" "$ROOT/scripts" ||
            stop "the build tools couldn't be prepared: check the Internet connection and try again"
    else
        BUILD+=(--no-container)
        export DEVKITPRO="$DKP"
    fi
else
    BUILD+=(--no-container)
    caffeinate -i -w $$ &      # the Mac stays awake while it works

    if [ $clt = 0 ]; then
        title "Apple's developer tools"
        echo "  macOS is about to offer them in a window: click Install."
        xcode-select --install 2>/dev/null
        printf '  Waiting for them to be installed'
        until xcode-select -p >/dev/null 2>&1; do printf '.'; sleep 10; done
        echo
    fi

    if [ $brew = 0 ]; then
        title "Homebrew"
        echo "  Homebrew (https://brew.sh) installs the free programs the build needs."
        yes "  Install it now, with its official program?" ||
            stop "install Homebrew from https://brew.sh, then run this again"
        installer="$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" ||
            stop "Homebrew couldn't be downloaded: check the Internet connection"
        detail "Homebrew (macOS asks for your password)"
        if [ -n "$GUI" ]; then export NONINTERACTIVE=1; fi
        /bin/bash -c "$installer" || stop "Homebrew's installation didn't finish"
        . "$ROOT/scripts/compat.sh"         # its folder, in PATH
        command -v brew >/dev/null || stop "Homebrew is installed but can't be found: run this again"
    fi

    rosetta() {
        if [ -z "$GUI" ]; then softwareupdate --install-rosetta; return; fi
        yes "The compiler needs Rosetta, Apple's Intel translation. Install it, and accept its license (apple.com/legal/sla)?" &&
            softwareupdate --install-rosetta --agree-to-license
    }

    need="$(missing_formulas)"
    if [ -n "$need" ]; then
        title "Homebrew's programs: $need"
        detail "Homebrew's programs: $need"
        # shellcheck disable=SC2086
        brew install $need || stop "Homebrew couldn't install everything (see above)"
    fi

    if ! has_dkp; then
        title "devkitPro, the compiler for the Switch"
        detail "devkitPro, the compiler for the Switch (macOS asks for your password)"
        echo "  It goes in /opt/devkitpro (about 1.5 GB). macOS asks for your password:"
        echo "  you give it to macOS itself, and it doesn't show while you type."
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
                stop "devkitPro couldn't be downloaded: check the Internet connection"
            root installer -pkg "$tmp/devkitpro.pkg" -target / || stop "devkitPro's installation didn't finish"
            rm -rf "$tmp"
            find_pacman || stop "devkitPro is installed but dkp-pacman can't be found"
        fi
        if ! "$pacman" --version >/dev/null 2>&1 && [ "$(uname -m)" = arm64 ] && ! /usr/bin/pgrep -q oahd; then
            echo "  devkitPro needs Rosetta, Apple's Intel translation."
            rosetta || stop "Rosetta wasn't installed"
        fi
        root "$pacman" -Sy --needed --noconfirm switch-dev switch-sdl2 switch-zlib ||
            stop "devkitPro couldn't install the Switch tools (see above; running this again is often enough)"
        has_dkp || stop "devkitPro's Switch tools are incomplete in $DKP"
    fi
    if ! dkp_runs && [ "$(uname -m)" = arm64 ]; then
        echo "  devkitPro's compiler needs Rosetta, Apple's Intel translation."
        rosetta || stop "Rosetta wasn't installed"
    fi
    dkp_runs || stop "devkitPro's compiler doesn't start: $DKP/devkitA64/bin/aarch64-none-elf-gcc --version"
    export DEVKITPRO="$DKP"
fi

# ---- the 1.5 update, then the build ----------------------------------------
step update
title "Halo 2's 1.5 update"
ZIP="$(python3 "$ROOT/scripts/get-update.py" "$ROOT/build/update")" ||
    stop "the 1.5 update couldn't be downloaded (github.com/dalves408/halo2-recomp)"
good "$(basename "$ZIP")"

H2NX_PROGRESS="${GUI:+1}" bash "$ROOT/build.sh" "${BUILD[@]}" ${MODE[@]+"${MODE[@]}"} --disc "$DISC" --update "$ZIP" ||
    stop "the build stopped. The message is above; run this again to carry on from there.
Out of memory? Run it again with --jobs 2."

# ---- to the SD card --------------------------------------------------------
if [ -n "$GUI$WSL" ]; then exit 0; fi      # the copy: another time, when asked (--copy)
title "Ready"
du -sh "$OUT" | awk '{ print "  " $1 }'
echo "  $OUT"
if [ -z "$TO" ] && [ -t 0 ]; then
    for v in /Volumes/* "/media/${USER:-}"/* "/run/media/${USER:-}"/*; do     # a Switch's card has a Nintendo or atmosphere folder
        if [ -w "$v" ] && { [ -d "$v/Nintendo" ] || [ -d "$v/atmosphere" ]; } &&
            yes "  SD card found: $v. Copy h2nx to it now?"; then
            TO="$v"
            break
        fi
    done
fi
if [ -n "$TO" ]; then
    title "Copying to $TO"
    copy_to "$TO" || stop "the copy stopped. Check the card or the Switch's FTP screen, then run this again:
only the missing files are copied."
    good "copied. Eject the card before you take it out."
else
    if [ "$H2NX_OS" = Darwin ]; then open "$ROOT/out/switch"; else xdg-open "$ROOT/out/switch" >/dev/null 2>&1 || true; fi
    cat <<'END'

  Copy h2nx.nro to the SD card's switch/h2nx folder (make it if it isn't
  there), with the vk_pipeline.cache files if you see them, and your .iso image
  beside it. Don't replace the whole switch folder: that would delete your other
  homebrew.
END
    if [ "$H2NX_OS" = Darwin ]; then cat <<'END'
  If the Switch doesn't see h2nx after a copy with Finder: in Hekate,
  Tools > Arch bit • RCM • Touch > Fix Archive Bit.
END
    fi
fi
cat <<'END'

  On the Switch: hold R while you start a game to open the Homebrew Menu, then
  start h2nx. If it prepares the graphics the first time, keep the Switch
  plugged in.
  h2nx.nro holds code from your copy of the game: keep it to yourself.
END
