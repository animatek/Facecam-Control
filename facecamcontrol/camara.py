"""La cámara sin interfaz: buscarla, leer y escribir sus controles, y los presets.

Los controles estándar van por `v4l2-ctl`, que dice qué ofrece la cámara (así, si
cambia el firmware, el panel se adapta solo). La obturación y el guardado en la
cámara van por los controles propios de Elgato (`elgato.py`).
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import elgato

CONF = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "facecam-control"
PRESETS = CONF / "presets"
ARRANQUE = CONF / "arranque.txt"   # nombre del preset que se aplica con --aplicar

NOMBRES = {
    "brightness": "Brillo (ISO)",
    "contrast": "Contraste",
    "saturation": "Saturación",
    "sharpness": "Nitidez",
    "white_balance_automatic": "Blancos automático",
    "white_balance_temperature": "Temperatura (K)",
    "power_line_frequency": "Frecuencia de red",
    "auto_exposure": "Modo",
    "elgato_obturacion": "Obturación",
    "zoom_absolute": "Zoom",
}
MENUS = {"Auto Mode": "Automática", "Shutter Priority Mode": "Manual (obturador)",
         "Disabled": "Desactivada"}
# Orden de escritura: primero los modos automáticos, para que los manuales se activen.
ORDEN = ["auto_exposure", "elgato_obturacion", "white_balance_automatic",
         "power_line_frequency"]
# En qué tarjeta va cada control; los que no estén aquí van a «Otros».
TARJETAS = [
    ("Exposición", ["auto_exposure", "elgato_obturacion", "brightness", "power_line_frequency"]),
    ("Color", ["white_balance_automatic", "white_balance_temperature", "saturation", "contrast"]),
    ("Imagen", ["sharpness", "zoom_absolute"]),
]
# Velocidades de obturación del deslizador, en pasos de 50 µs de la Facecam.
# 1/50 y 1/100 no parpadean con la luz de 50 Hz; más lento que 1/30 baja los fps.
OBTURACION = [(20, "1/1000"), (40, "1/500"), (80, "1/250"), (100, "1/200"),
              (160, "1/125"), (200, "1/100"), (333, "1/60"), (400, "1/50"),
              (667, "1/30"), (800, "1/25")]
OBT_DEF = 400


def migrar_config() -> None:
    """Los presets de la versión suelta (~/.config/facecam-panel) pasan aquí."""
    viejo = CONF.parent / "facecam-panel"
    if viejo.is_dir() and not CONF.exists():
        shutil.copytree(viejo, CONF)


def dispositivo() -> str | None:
    """La ruta estable de la Facecam (por-id), que no cambia entre arranques."""
    for p in sorted(glob.glob("/dev/v4l/by-id/usb-Elgato_Elgato_Facecam*-video-index0")):
        return p
    return None


def nodo(dev: str) -> str:
    """/dev/videoN real, para casarlo con lo que ve Qt Multimedia."""
    return os.path.realpath(dev)


def v4l2(dev: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["v4l2-ctl", "-d", dev, *args], capture_output=True, text=True)


def obt_texto(v: int) -> str:
    for val, txt in OBTURACION:
        if val == v:
            return f"{txt} s"
    return f"1/{round(1 / elgato.a_segundos(v))} s" if v else "?"


def leer_controles(dev: str) -> dict:
    """{nombre: {type, min, max, step, default, value, inactive, menu}}."""
    out = v4l2(dev, "--list-ctrls-menus").stdout
    ctrls, ultimo = {}, None
    for linea in out.splitlines():
        m = re.match(r"\s*(\w+) 0x[0-9a-f]+ \((\w+)\)\s*:(.*)", linea)
        if m:
            nombre, tipo, resto = m.groups()
            c = {"type": tipo, "menu": {}}
            for k, v in re.findall(r"(\w+)=(-?\d+)", resto):
                c[k] = int(v)
            c["inactive"] = "inactive" in resto
            ctrls[nombre] = ultimo = c
            continue
        m = re.match(r"\s*(\d+): (.+)", linea)
        if m and ultimo is not None:
            ultimo["menu"][int(m.group(1))] = m.group(2).strip()
    # El tiempo de exposición estándar no se deja escribir: el kernel solo lo permite
    # en modo «Manual», y la Facecam no lo tiene. Se usa el control de Elgato.
    ctrls.pop("exposure_time_absolute", None)
    try:
        obt = {"type": "obturacion", "menu": {}, "value": elgato.exposicion(dev),
               "default": OBT_DEF, "inactive": False}
    except OSError:
        obt = None
    nuevo = {}
    for k, c in ctrls.items():
        nuevo[k] = c
        if k == "auto_exposure" and obt:
            nuevo["elgato_obturacion"] = obt
    return nuevo


def cambiar(dev: str, nombre: str, valor: int) -> None:
    """Escribe un control. Mover la obturación pasa la cámara a manual, como Elgato Studio."""
    if nombre == "elgato_obturacion":
        v4l2(dev, "-c", "auto_exposure=2")
        elgato.fijar_exposicion(dev, int(valor))
    else:
        v4l2(dev, "-c", f"{nombre}={int(valor)}")


def escribir(dev: str, valores: dict) -> None:
    for k in sorted(valores, key=lambda k: ORDEN.index(k) if k in ORDEN else 99):
        try:
            if k == "elgato_obturacion":   # sin tocar el modo: lo pone su propia clave
                elgato.fijar_exposicion(dev, int(valores[k]))
            else:
                v4l2(dev, "-c", f"{k}={valores[k]}")
        except OSError:
            pass


def valores_actuales(dev: str) -> dict:
    return {k: c["value"] for k, c in leer_controles(dev).items() if not c["inactive"]}


def valores_fabrica(dev: str) -> dict:
    # la frecuencia de red no vuelve a la de fábrica: 50 Hz, la de España y Europa
    return {k: c["default"] for k, c in leer_controles(dev).items()} | {"power_line_frequency": 1}


def presets() -> list[str]:
    return sorted(p.stem for p in PRESETS.glob("*.json"))


def leer_preset(nombre: str) -> dict | None:
    p = PRESETS / f"{nombre}.json"
    return json.loads(p.read_text()) if p.exists() else None


def guardar_preset(nombre: str, valores: dict) -> None:
    PRESETS.mkdir(parents=True, exist_ok=True)
    (PRESETS / f"{nombre}.json").write_text(json.dumps(valores, indent=2))


def preset_arranque() -> str:
    return ARRANQUE.read_text().strip() if ARRANQUE.exists() else ""


def fijar_arranque(nombre: str) -> None:
    CONF.mkdir(parents=True, exist_ok=True)
    ARRANQUE.write_text(nombre)


def aplicar_arranque() -> int:
    """Para `--aplicar`: pone el preset de arranque y sale, sin ventana."""
    dev = dispositivo()
    vals = leer_preset(preset_arranque()) if preset_arranque() else None
    if dev and vals:
        escribir(dev, vals)
    return 0
