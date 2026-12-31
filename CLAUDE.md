# Facecam-Control

Panel de control para Linux de la **Elgato Facecam** (USB `0fd9:0078`). Empezado el
2026-12-10 (antes fue un script suelto, `~/.local/bin/facecam-panel`).
**Repo público:** `animatek/Facecam-Control`: nada de Elgato (ni programas, ni
firmware, ni capturas USB), y nada que parezca oficial de Elgato.

## Lo que hay que saber antes de tocar nada

- **No es un driver**: la cámara va con `uvcvideo`. Este proyecto es el panel.
- **La obturación no va por el control estándar.** El kernel bloquea
  `exposure_time_absolute` porque la Facecam no tiene modo «Manual» (solo Auto y
  Shutter Priority). Se escribe en la **unidad de extensión 3, selector 20**
  (`UVCIOC_CTRL_QUERY`), como hace Elgato Studio. Detalles en `NOTAS.md`.
- **Guardar en la cámara** va por HID (`/dev/hidrawN`), que necesita la regla
  `70-elgato-facecam.rules` (`TAG+="uaccess"`). Instalada en el equipo de Javier el
  2026-12-10.
- **Antes de escribir un control nuevo de la extensión o del HID, se prueba en la
  cámara y se apunta en `NOTAS.md` qué hace.** Hay selectores sin identificar
  (26 y 27 parecen de memoria o firmware): no se escriben a ciegas. Nada de
  actualizar firmware.
- **`capturas/` y `terceros/` no entran en Git** (las capturas llevan el número de
  serie). Se estudian, no se copian.
- La vista en directo **ocupa la cámara**: OBS no puede abrirla a la vez. El panel
  mira con `fuser` si otro programa la usa y entonces no la abre.

## Cómo se arranca

```bash
./facecam-control            # o: python3 -m facecamcontrol
./facecam-control --aplicar  # pone el preset «Al arrancar» y sale, sin ventana
```

El panel es **un bloque de 1660 × 900 que se escala entero con la ventana**
(`ScaledView`, igual que KA6-Control): hoja de estilos y letra van al bloque, no a
la ventana. Abre al 85 % y recuerda el tamaño (QSettings `animatek/facecam-control`).
Una sola instancia (`QLocalServer` «facecam-control»).

Python 3 + PySide6 (Qt Multimedia para la vista) + `v4l2-ctl` y `fuser`.
Configuración y presets en `~/.config/facecam-control/` (se copian de
`~/.config/facecam-panel/` la primera vez).

## Estructura

- `facecamcontrol/camara.py`: buscar la cámara (por `/dev/v4l/by-id`, nunca
  `/dev/videoN`), leer y escribir controles, presets.
- `facecamcontrol/elgato.py`: los controles propios (obturación, guardar en la cámara y modo USB).
- `facecamcontrol/ui.py`: la ventana, con el aspecto del tema Animatek de Bitwig
  (paleta de `KA6-Control/ka6control/ui.py`) y la vista en directo (`QVideoSink`).
- `NOTAS.md`: lo que se sabe de la cámara y cómo se capturó el tráfico USB.

## Lanzador

`./instalar-lanzador.sh` pone `facecam-control.desktop` (con la ruta del repo) en
`~/.local/share/applications` y en el escritorio, y el icono en `hicolor`. Si el
repo cambia de sitio, volver a ejecutarlo. `/mnt/SPEED` es NTFS: marcar los scripts
con `git update-index --chmod=+x` antes del commit.

## Changelog

Al terminar un cambio relevante, se apunta en el changelog compartido con
`cambios apuntar "Facecam-Control" "<qué cambió, verificación, commit>" -a <agente>`.
Nunca editando el archivo a mano (se rompe el enlace).
