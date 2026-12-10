#!/bin/sh
# Instala el lanzador de Facecam Control en el menú de aplicaciones (y en el
# escritorio, si existe la carpeta). Se puede volver a ejecutar sin problema;
# si mueves el repo de sitio, vuelve a ejecutarlo.
#
#   ./instalar-lanzador.sh        lanzador en el menú y el escritorio
#
# Para «Guardar en la cámara» hace falta además la regla de udev (una vez, con sudo):
#   sudo cp 70-elgato-facecam.rules /etc/udev/rules.d/
# y desenchufar y volver a enchufar la cámara.
set -e
REPO="$(dirname "$(readlink -f "$0")")"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
ICON_DIR="$DATA/icons/hicolor/scalable/apps"
APPS="$DATA/applications"
mkdir -p "$ICON_DIR" "$APPS"
cp "$REPO/facecamcontrol/icon.svg" "$ICON_DIR/facecam-control.svg"
cat > "$APPS/facecam-control.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Facecam
GenericName=Panel de la Elgato Facecam
Comment=Vista en directo, obturación, ISO, color y presets de la Elgato Facecam
Exec="$REPO/facecam-control"
Icon=facecam-control
Terminal=false
Categories=AudioVideo;Video;
Keywords=webcam;camara;cámara;elgato;facecam;exposicion;
StartupWMClass=facecam-control
DESKTOP
chmod +x "$APPS/facecam-control.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database -q "$APPS" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$DATA/icons/hicolor" 2>/dev/null || true

DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESK" ] && [ "$DESK" != "$HOME" ]; then
    cp "$APPS/facecam-control.desktop" "$DESK/facecam-control.desktop"
    chmod +x "$DESK/facecam-control.desktop"
    # KDE y GNOME piden marcarlo como de confianza para lanzarlo sin preguntar
    command -v gio >/dev/null && gio set "$DESK/facecam-control.desktop" metadata::trusted true 2>/dev/null || true
    echo "Lanzador en el menú y en $DESK"
else
    echo "Lanzador en el menú de aplicaciones"
fi

if [ ! -e /etc/udev/rules.d/70-elgato-facecam.rules ]; then
    echo
    echo "Falta la regla de udev para «Guardar en la cámara»:"
    echo "  sudo cp \"$REPO/70-elgato-facecam.rules\" /etc/udev/rules.d/"
    echo "y desenchufa y vuelve a enchufar la cámara."
fi
