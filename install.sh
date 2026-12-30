#!/usr/bin/env bash
# =============================================================================
#  void-pro-config  —  https://github.com/VoidStudioos/void-pro-config
#
#  One link for every supported panel. It looks at this server, finds which
#  panel is installed (PasarGuard, Rebecca, or 3x-ui) and runs the matching installer with
#  all the arguments you gave.
#
#    bash <(curl -Ls https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main/install.sh)
#
#  Options (everything else is passed on to the panel installer):
#    --panel-type pasarguard|rebecca|3x-ui   skip the detection (or pick one when multiple are installed)
# =============================================================================
set -euo pipefail
RAW="https://raw.githubusercontent.com/VoidStudioos/void-pro-config/main"

# --panel-type is ours; every other argument goes to the installer untouched
TYPE="${PRO_PANEL:-}"
ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --panel-type)   TYPE="${2:-}"; shift 2 ;;
    --panel-type=*) TYPE="${1#*=}"; shift ;;
    *)              ARGS+=("$1"); shift ;;
  esac
done

have_pasarguard() { [ -f /opt/pasarguard/.env ] || [ -f /etc/opt/pasarguard/.env ] || command -v pasarguard >/dev/null 2>&1; }
have_rebecca()    { [ -f /opt/rebecca/.env ] || command -v rebecca >/dev/null 2>&1; }
have_3xui()       { command -v x-ui >/dev/null 2>&1 || [ -d /etc/x-ui ] || [ -x /usr/local/x-ui/x-ui ]; }

case "$TYPE" in
  "") ;;
  pasarguard|pg) TYPE="pasarguard" ;;
  rebecca) ;;
  3x-ui|3xui|xui) TYPE="3x-ui" ;;
  *) echo "Unknown --panel-type '$TYPE' (use pasarguard, rebecca, or 3x-ui)."; exit 1 ;;
esac

if [ -z "$TYPE" ]; then
  P=0; R=0; X=0
  have_pasarguard && P=1
  have_rebecca && R=1
  have_3xui && X=1
  if [ "$P$R$X" = "100" ]; then TYPE="pasarguard"
  elif [ "$P$R$X" = "010" ]; then TYPE="rebecca"
  elif [ "$P$R$X" = "001" ]; then TYPE="3x-ui"
  elif [ "$((P+R+X))" -gt 1 ]; then
    echo "Multiple supported panels are installed on this server."
    if [ -r /dev/tty ]; then
      printf "Which one do you want to add the configs to?  1) PasarGuard   2) Rebecca   3) 3x-ui  [1]: " > /dev/tty
      read -r a < /dev/tty || a=""
      case "$a" in
        2) TYPE="rebecca" ;;
        3) TYPE="3x-ui" ;;
        *) TYPE="pasarguard" ;;
      esac
    else
      echo "Run again with --panel-type pasarguard, --panel-type rebecca, or --panel-type 3x-ui"; exit 1
    fi
  else
    echo "No supported panel found on this server (looked for PasarGuard in /opt/pasarguard, Rebecca in /opt/rebecca, and 3x-ui)."
    echo "Install the panel first, or force one with --panel-type pasarguard|rebecca|3x-ui."
    exit 1
  fi
  echo "Detected panel: $TYPE"
fi

case "$TYPE" in
  pasarguard) FILE="install-pasarguard.sh" ;;
  rebecca)    FILE="install-rebecca.sh" ;;
  *)          FILE="install-3xui.sh" ;;
esac

# use the file next to this script when it is there, otherwise download it
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd || true)"
if [ -n "$DIR" ] && [ -f "$DIR/$FILE" ]; then
  exec bash "$DIR/$FILE" ${ARGS[@]+"${ARGS[@]}"}
fi
TMP=$(mktemp /tmp/pro-config.XXXXXX.sh)
trap 'rm -f "$TMP"' EXIT
curl -fsSL "$RAW/$FILE" -o "$TMP" || { echo "Could not download $FILE"; exit 1; }
bash "$TMP" ${ARGS[@]+"${ARGS[@]}"}
