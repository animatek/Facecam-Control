# Facecam Control

Panel de control para Linux de la **Elgato Facecam** (USB `0fd9:0078`). Elgato solo
hace su programa (Elgato Studio, antes Camera Hub) para Windows y Mac.

No es un driver: en Linux la cámara ya funciona con el driver estándar de webcams
(`uvcvideo`). Esto es el panel que faltaba, con los dos controles que Linux no
enseña: la **obturación** y **guardar los ajustes en la memoria de la cámara**.

## Qué hace

- **Vista en directo** de la cámara dentro del panel.
- **Exposición**: modo automático o manual, **obturación** de 1/1000 a 1/25 s,
  brillo (lo que Elgato Studio llama ISO) y frecuencia de red (antiparpadeo).
- **Color**: balance de blancos automático o por temperatura, saturación y contraste.
- **Imagen**: nitidez y zoom.
- **Presets** propios (de día, de noche…), con uno que se puede aplicar al arrancar
  (`./facecam-control --aplicar`).
- **Guardar en la cámara**: los ajustes quedan en la Facecam aunque la desenchufes
  o la uses en otro ordenador, igual que con Elgato Studio.
- Aspecto oscuro inspirado en un DAW; la ventana se escala entera.

```bash
./facecam-control        # o: python3 -m facecamcontrol
```

Requiere Python 3, PySide6 (con Qt Multimedia) y `v4l-utils` (`v4l2-ctl`). Lo que se
ha averiguado de la cámara está en [NOTAS.md](NOTAS.md).

Para tenerlo en el menú de aplicaciones y en el escritorio, con su icono:

```bash
./instalar-lanzador.sh
```

### Guardar en la cámara

Ese botón usa el canal HID de la cámara, que en Linux solo puede usar el
administrador. Una regla de udev se lo da al usuario que tiene la sesión abierta
(una vez, con sudo), y luego hay que desenchufar y volver a enchufar la cámara:

```bash
sudo cp 70-elgato-facecam.rules /etc/udev/rules.d/
```

### La vista en directo y OBS

Una webcam solo la puede usar un programa a la vez. Mientras la vista del panel
está encendida, OBS no puede abrir la cámara: **apágala antes de abrir OBS**. Si OBS
ya la está usando, el panel lo dice y los controles siguen funcionando: los cambios
se ven en OBS.

## Consejos

- **1/50 o 1/100 s** de obturación: no parpadean con la luz de casa en países con
  red de 50 Hz (España y casi toda Europa). En América, 1/60 o 1/120.
- No bajes de **1/30 s** grabando a 30 fps: la cámara tendría que bajar los
  fotogramas y se notan tirones.
- Si la obturación da error al volver de una máquina virtual, desenchufa y vuelve a
  enchufar la cámara.

## Licencia

**GPL-3.0-or-later** ([LICENSE](LICENSE)). El logo de Animatek (`facecamcontrol/logo.svg`)
no entra en la licencia: es la marca del proyecto.

## Aviso

Proyecto independiente de [Animatek](https://animatek.net). No está hecho, apoyado
ni revisado por Elgato ni Corsair; «Elgato» y «Facecam» son marcas de su dueño y aquí
solo se usan para decir con qué cámara funciona. No incluye ni redistribuye software
ni firmware de Elgato. Usar los controles propios de la cámara es por tu cuenta.
