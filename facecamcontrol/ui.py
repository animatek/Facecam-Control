"""Ventana del panel, con el aspecto del tema Animatek de Bitwig (el mismo que KA6 Control)."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from PySide6.QtCore import QRectF, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap
from PySide6.QtMultimedia import QCamera, QMediaCaptureSession, QMediaDevices, QVideoSink
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame, QGraphicsScene,
                               QGraphicsView, QGridLayout, QHBoxLayout, QInputDialog, QLabel,
                               QMainWindow, QMessageBox, QPushButton, QSlider, QVBoxLayout,
                               QWidget)

from . import camara, elgato
from .camara import MENUS, NOMBRES, OBTURACION, TARJETAS, obt_texto

AQUI = Path(__file__).parent

# Paleta del tema «Animatek» de Bitwig (Bitwig-Mods/themes/animatek/generar.py)
G0, G1, G2, G3, G4, G5 = "#0D0F13", "#14161C", "#1A1D25", "#1F232C", "#262B36", "#2E3340"
G7 = "#3D4357"
TXT, TXT_2, TXT_3, TXT_5 = "#E2E8F0", "#D0D6E0", "#9AA2B5", "#5A6375"
AZUL, AZUL_H, AZUL_C, AMBAR, VERDE = "#2C7FFF", "#1C63D9", "#5C9DFF", "#FD9A00", "#24B979"

STYLE = f"""
QWidget {{ background: {G0}; color: {TXT}; font-family: Inter; font-size: 15pt; }}
QToolTip {{ background: {G3}; color: {TXT}; border: 1px solid {G5}; }}
QFrame#card {{ background: {G2}; border: 1px solid {G0}; border-radius: 4px; }}
QFrame#card QLabel, QFrame#card QWidget {{ background: transparent; }}
QLabel#cardTitle {{ background: {G4}; color: {TXT_2}; font-weight: 700; font-size: 13pt;
                    padding: 6px 16px; border-bottom: 1px solid {G0};
                    border-top-left-radius: 4px; border-top-right-radius: 4px; }}
QLabel#key {{ color: {TXT_3}; }}
QLabel#key:disabled {{ color: {TXT_5}; }}
QLabel#val {{ color: {AZUL_C}; font-size: 13pt; font-weight: 600; }}
QLabel#val:disabled {{ color: {TXT_5}; }}
QLabel#title {{ font-size: 22pt; font-weight: 800; }}
QLabel#status {{ color: {TXT_3}; font-size: 13pt; }}
QPushButton {{ background: {G4}; color: {TXT_2}; border: 1px solid {G0}; border-radius: 3px;
               padding: 6px 14px; font-weight: 700; }}
QPushButton:hover {{ background: {G5}; }}
QPushButton:checked {{ background: {AZUL}; color: white; border-color: {AZUL_H}; }}
QPushButton#primario {{ background: {AZUL}; color: white; border-color: {AZUL_H}; padding: 9px 18px; }}
QPushButton#primario:hover {{ background: {AZUL_H}; }}
QComboBox {{ background: {G4}; color: {TXT_2}; border: 1px solid {G0}; border-radius: 3px;
             padding: 4px 10px; font-weight: 600; }}
QComboBox:hover {{ background: {G5}; }}
QComboBox QAbstractItemView {{ background: {G3}; color: {TXT}; border: 1px solid {G5};
             selection-background-color: {AZUL}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QCheckBox {{ spacing: 10px; }}
QCheckBox::indicator {{ width: 34px; height: 18px; border-radius: 9px; background: {G4};
             border: 1px solid {G5}; }}
QCheckBox::indicator:checked {{ background: {AZUL}; border-color: {AZUL_H}; }}
QSlider::groove:horizontal {{ background: {G0}; height: 6px; border: 1px solid {G5}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {AZUL}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {G7}; border: 1px solid {TXT_3};
             width: 12px; height: 20px; margin: -8px 0; border-radius: 2px; }}
QSlider::groove:horizontal:disabled {{ border-color: {G4}; }}
QSlider::sub-page:horizontal:disabled {{ background: {G5}; }}
QSlider::handle:horizontal:disabled {{ background: {G4}; border-color: {G5}; }}
"""

DIALOGO = f"""
QWidget {{ background: {G2}; color: {TXT}; font-family: Inter; font-size: 14pt; }}
QLineEdit {{ background: {G0}; border: 1px solid {G5}; padding: 4px; }}
QPushButton {{ background: {G4}; color: {TXT_2}; border: 1px solid {G0}; border-radius: 3px;
               padding: 6px 14px; font-weight: 700; }}
"""

SIN_REGLA = ("Linux no deja usar el canal de la cámara para guardar.\n"
             "Falta la regla de udev: ver «Guardar en la cámara» en el README.")

DESIGN_W, DESIGN_H = 1660, 900   # tamaño del bloque sin escalar
VISTA_W, VISTA_H = 960, 540       # la vista en directo, 16:9
VISTA_RES = QSize(1280, 720)      # lo que se le pide a la cámara para la vista


def logo_label(size: int) -> QLabel:
    lab = QLabel()
    r = QSvgRenderer(str(AQUI / "logo.svg"))
    if r.isValid():
        dpr = QApplication.instance().devicePixelRatio()
        pm = QPixmap(int(size * dpr), int(size * dpr))
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        r.render(p)
        p.end()
        pm.setDevicePixelRatio(dpr)
        lab.setPixmap(pm)
    lab.setFixedSize(size, size)
    lab.setToolTip("Animatek")
    return lab


def tarjeta(titulo: str, rejilla: bool = True):
    """Panel plano de Bitwig: barra de título y cuerpo. Devuelve (marco, layout del cuerpo)."""
    c = QFrame()
    c.setObjectName("card")
    o = QVBoxLayout(c)
    o.setContentsMargins(0, 0, 0, 0)
    o.setSpacing(0)
    t = QLabel(titulo)
    t.setObjectName("cardTitle")
    o.addWidget(t)
    cuerpo = QWidget()
    o.addWidget(cuerpo, 1)
    if rejilla:
        g = QGridLayout(cuerpo)
        g.setHorizontalSpacing(18)
        g.setVerticalSpacing(12)
        g.setColumnStretch(1, 1)
    else:
        g = QVBoxLayout(cuerpo)
        g.setSpacing(10)
    g.setContentsMargins(16, 12, 16, 14)
    return c, g


# --- Vista en directo -------------------------------------------------------

class Vista(QWidget):
    """Pinta el último fotograma, con su proporción, o un aviso si no hay imagen."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(VISTA_W, VISTA_H)
        self.img: QImage | None = None
        self.aviso = ""

    def poner(self, img: QImage | None, aviso: str = "") -> None:
        self.img, self.aviso = img, aviso
        self.update()

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(G1))
        if self.img is not None and not self.img.isNull():
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            s = self.img.size().scaled(self.size(), Qt.KeepAspectRatio)
            r = QRectF((self.width() - s.width()) / 2, (self.height() - s.height()) / 2,
                       s.width(), s.height())
            p.drawImage(r, self.img)
        if self.aviso:
            p.setPen(QColor(TXT_3))
            f = QFont(self.font())
            f.setPointSize(15)
            p.setFont(f)
            p.drawText(self.rect().adjusted(40, 0, -40, 0), Qt.AlignCenter | Qt.TextWordWrap,
                       self.aviso)


def quien_la_usa(nodo: str) -> str:
    """Nombre del programa que tiene abierta la cámara (OBS, normalmente), o ''."""
    r = subprocess.run(["fuser", nodo], capture_output=True, text=True)
    nombres = []
    for pid in r.stdout.split():
        pid = pid.strip().rstrip("m")
        try:
            nombres.append(Path(f"/proc/{pid}/comm").read_text().strip())
        except OSError:
            pass
    return ", ".join(sorted(set(nombres)))


# --- Bloque escalado (como KA6 Control) --------------------------------------

class ScaledView(QGraphicsView):
    """El panel entero escalado a la ventana, manteniendo la proporción: lo que sobra
    queda en el color de fondo. Los widgets siguen siendo widgets normales."""

    def __init__(self, block: QWidget, parent=None):
        super().__init__(parent)
        self.block = block
        self.setScene(QGraphicsScene(self))
        self.scene().addWidget(block)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.NoFrame)
        self.setBackgroundBrush(QColor(G0))
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                            | QPainter.SmoothPixmapTransform)
        self.setAlignment(Qt.AlignCenter)

    def set_block_size(self) -> None:
        want = QSize(DESIGN_W, DESIGN_H).expandedTo(self.block.minimumSizeHint())
        if self.block.size() != want:
            self.block.resize(want)
            self.scene().setSceneRect(QRectF(0, 0, want.width(), want.height()))
        self.fit()

    def fit(self) -> None:
        self.fitInView(self.scene().sceneRect(), Qt.KeepAspectRatio)

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self.fit()


# --- Ventana -----------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Facecam")
        self.dev = camara.dispositivo()
        self.widgets: dict = {}   # nombre -> (fijar, [widgets que se apagan si está inactivo])
        self.camera: QCamera | None = None
        self._ultimo = 0.0

        root = QWidget()
        root.setStyleSheet(STYLE)  # va dentro de una escena: no hereda de la ventana
        f = QFont(root.font())
        f.setPointSize(15)
        root.setFont(f)
        v = QVBoxLayout(root)
        v.setContentsMargins(24, 20, 24, 24)
        v.setSpacing(18)
        self.view = ScaledView(root)
        self.setCentralWidget(self.view)
        self.setMinimumSize(320, 200)

        # cabecera
        head = QHBoxLayout()
        head.setSpacing(14)
        title = QLabel("Elgato Facecam")
        title.setObjectName("title")
        self.status = QLabel()
        self.status.setObjectName("status")
        self.status.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        head.addWidget(logo_label(40))
        head.addWidget(title)
        head.addWidget(self.status, 1)
        v.addLayout(head)

        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(18)
        v.addLayout(cuerpo, 1)
        izq = QVBoxLayout()
        izq.setSpacing(18)
        der = QVBoxLayout()
        der.setSpacing(18)
        cuerpo.addLayout(izq)
        cuerpo.addLayout(der, 1)

        # vista en directo
        c, lay = tarjeta("Vista en directo", rejilla=False)
        self.vista = Vista()
        lay.addWidget(self.vista, 0, Qt.AlignCenter)
        fila = QHBoxLayout()
        self.b_vista = QPushButton("Vista en directo")
        self.b_vista.setCheckable(True)
        self.b_vista.setCursor(Qt.PointingHandCursor)
        self.b_vista.setToolTip("Mientras la vista está encendida, la cámara es del panel:\n"
                                "OBS no puede usarla. Apágala antes de abrir OBS.")
        self.b_vista.toggled.connect(self.vista_on)
        self.info_vista = QLabel()
        self.info_vista.setObjectName("key")
        fila.addWidget(self.b_vista)
        fila.addWidget(self.info_vista, 1)
        lay.addLayout(fila)
        izq.addWidget(c)

        # presets
        c, g = tarjeta("Presets")
        self.combo = QComboBox()
        self.combo.setCursor(Qt.PointingHandCursor)
        k = QLabel("Preset")
        k.setObjectName("key")
        g.addWidget(k, 0, 0)
        g.addWidget(self.combo, 0, 1)
        self.arranque = QLabel()
        self.arranque.setObjectName("key")
        g.addWidget(self.arranque, 0, 2)
        botones = QHBoxLayout()
        botones.setSpacing(8)
        for texto, fn in (("Cargar", self.cargar), ("Guardar…", self.guardar),
                          ("Al arrancar", self.de_arranque), ("De fábrica", self.fabrica)):
            b = QPushButton(texto)
            b.clicked.connect(fn)
            b.setCursor(Qt.PointingHandCursor)
            botones.addWidget(b)
        g.addLayout(botones, 1, 0, 1, 3)
        izq.addWidget(c)
        izq.addStretch(1)

        # controles
        ctrls = camara.leer_controles(self.dev) if self.dev else {}
        otros = [k for k in ctrls if not any(k in l for _, l in TARJETAS)]
        for titulo, nombres in TARJETAS + ([("Otros", otros)] if otros else []):
            presentes = [x for x in nombres if x in ctrls]
            if not presentes:
                continue
            c, g = tarjeta(titulo)
            g.setColumnMinimumWidth(0, 200)   # deslizadores alineados entre tarjetas
            for r, nombre in enumerate(presentes):
                self.fila(g, r, nombre, ctrls[nombre])
            der.addWidget(c)
        c, g = tarjeta("Conexión USB")
        g.setColumnMinimumWidth(0, 200)
        k = QLabel("Transferencia")
        k.setObjectName("key")
        self.usb = QComboBox()
        self.usb.setCursor(Qt.PointingHandCursor)
        self.usb.addItem("Isócrona", elgato.ISOCRONO)
        self.usb.addItem("Bulk", elgato.BULK)
        self.usb.setToolTip("Si la imagen se congela un instante de vez en cuando, prueba «Isócrona».\n"
                            "Se guarda en la cámara, que se desconecta y vuelve sola en unos segundos.")
        self.usb.activated.connect(lambda i: self.cambiar_usb(self.usb.itemData(i)))
        g.addWidget(k, 0, 0)
        g.addWidget(self.usb, 0, 1)
        der.addWidget(c)
        der.addStretch(1)
        bc = QPushButton("Guardar en la cámara")
        bc.setObjectName("primario")
        bc.setCursor(Qt.PointingHandCursor)
        bc.clicked.connect(self.en_camara)
        bc.setToolTip("Graba los ajustes actuales en la memoria de la Facecam, como Elgato Studio:\n"
                      "se quedan aunque la desenchufes o la uses en otro ordenador.")
        der.addWidget(bc)

        # cámara para la vista
        self.sesion = QMediaCaptureSession()
        self.sink = QVideoSink()
        self.sesion.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self.fotograma)

        self.listar()
        self.refrescar()
        # si OBS u otro programa cambia algo, el panel lo refleja
        self.t = QTimer(self)
        self.t.timeout.connect(self.refrescar)
        self.t.start(2000)

        self.view.set_block_size()
        st = QSettings("animatek", "facecam-control")
        if st.value("tamano"):
            self.resize(st.value("tamano"))
        else:  # la primera vez, el 85 % del tamaño de diseño (sin pasarse de la pantalla)
            avail = QApplication.primaryScreen().availableGeometry()
            k = min(0.85, avail.width() / DESIGN_W, avail.height() / DESIGN_H)
            self.resize(int(DESIGN_W * k), int(DESIGN_H * k))
        QTimer.singleShot(0, lambda: self.b_vista.setChecked(True))

    # --- filas de controles

    def fila(self, g: QGridLayout, r: int, nombre: str, c: dict) -> None:
        k = QLabel(NOMBRES.get(nombre, nombre))
        k.setObjectName("key")
        g.addWidget(k, r, 0)
        if c["type"] == "bool":
            w = QCheckBox()
            w.setCursor(Qt.PointingHandCursor)
            w.toggled.connect(lambda on, n=nombre: self.cambiar(n, on))

            def fijar(v, w=w):
                w.blockSignals(True)
                w.setChecked(bool(v))
                w.blockSignals(False)
            self.widgets[nombre] = (fijar, [w, k])
            g.addWidget(w, r, 1, 1, 2)
        elif c["type"] == "menu":
            w = QComboBox()
            w.setCursor(Qt.PointingHandCursor)
            for idx, txt in c["menu"].items():
                w.addItem(MENUS.get(txt, txt), idx)
            w.currentIndexChanged.connect(lambda i, n=nombre, w=w: self.cambiar(n, w.itemData(i)))

            def fijar(v, w=w):
                w.blockSignals(True)
                w.setCurrentIndex(max(0, w.findData(v)))
                w.blockSignals(False)
            self.widgets[nombre] = (fijar, [w, k])
            g.addWidget(w, r, 1, 1, 2)
        else:
            s = QSlider(Qt.Horizontal)
            s.setMinimumWidth(260)
            s.setCursor(Qt.PointingHandCursor)
            lab = QLabel()
            lab.setObjectName("val")
            lab.setMinimumWidth(90)
            lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if c["type"] == "obturacion":
                s.setRange(0, len(OBTURACION) - 1)
                s.setPageStep(1)
                s.setToolTip("1/50 y 1/100 no parpadean con la luz de casa (50 Hz).\n"
                             "Más lento que 1/30 baja los fotogramas.")

                def mover(i, lab=lab):
                    lab.setText(f"{OBTURACION[i][1]} s")
                    self.cambiar("elgato_obturacion", OBTURACION[i][0])

                def fijar(v, s=s, lab=lab):
                    lab.setText(obt_texto(v))
                    if s.isSliderDown():
                        return
                    i = min(range(len(OBTURACION)), key=lambda j: abs(OBTURACION[j][0] - v))
                    s.blockSignals(True)
                    s.setValue(i)
                    s.blockSignals(False)
            else:
                paso = c.get("step", 1)
                s.setRange(c["min"], c["max"])
                s.setSingleStep(paso)
                s.setPageStep(paso)

                def mover(v, nm=nombre, paso=paso, lab=lab):
                    v = round(v / paso) * paso
                    lab.setText(str(v))
                    self.cambiar(nm, v)

                def fijar(v, s=s, lab=lab):
                    lab.setText(str(v))
                    if s.isSliderDown():
                        return
                    s.blockSignals(True)
                    s.setValue(v)
                    s.blockSignals(False)
            s.valueChanged.connect(mover)
            self.widgets[nombre] = (fijar, [s, lab, k])
            g.addWidget(s, r, 1)
            g.addWidget(lab, r, 2)

    def cambiar(self, nombre: str, valor) -> None:
        if not self.dev:
            return
        try:
            camara.cambiar(self.dev, nombre, int(valor))
        except OSError as e:
            self.aviso(f"La cámara no acepta el cambio: {e}\n"
                       "Prueba a desenchufarla y volver a enchufarla.")
        QTimer.singleShot(50, self.refrescar)

    def cambiar_usb(self, modo: int) -> None:
        if not self.dev or modo == elgato.modo_usb(self.dev):
            return
        vista = self.b_vista.isChecked()
        otro = "" if vista else quien_la_usa(camara.nodo(self.dev))
        if otro and not self.pregunta(f"La cámara la está usando {otro} y se va a desconectar "
                                      "unos segundos.\n¿Cambiar el modo USB ahora?"):
            return self.refrescar()
        if vista:
            self.vista_on(False)
        try:
            elgato.fijar_modo_usb(self.dev, modo)
        except PermissionError:
            self.aviso(SIN_REGLA)
        except OSError as e:
            self.aviso(f"No se pudo cambiar el modo USB: {e}")
        self.refrescar()
        if vista:   # Qt tarda un momento en volver a ver la cámara
            QTimer.singleShot(1000, lambda: self.b_vista.setChecked(True))

    def refrescar(self) -> None:
        nuevo = camara.dispositivo()
        if nuevo != self.dev:   # se ha desenchufado o enchufado
            self.dev = nuevo
            if self.b_vista.isChecked():
                self.vista_on(False)
                self.vista_on(True)
        modo = elgato.modo_usb(self.dev) if self.dev else None
        self.usb.setEnabled(modo is not None)
        self.usb.setCurrentIndex(self.usb.findData(modo))
        if not self.dev:
            self.status.setText(f"<span style='color:{AMBAR}'>●</span> Cámara desconectada")
            return
        self.status.setText(f"<span style='color:{VERDE}'>●</span> Conectada")
        for nombre, c in camara.leer_controles(self.dev).items():
            if nombre in self.widgets:
                fijar, apagables = self.widgets[nombre]
                fijar(c["value"])
                for w in apagables:
                    w.setEnabled(not c["inactive"])

    # --- vista en directo

    def vista_on(self, on: bool) -> None:
        if self.camera:
            self.camera.stop()
            self.camera = None
        if not on:
            self.vista.poner(None, "Vista apagada. La cámara queda libre para OBS.")
            self.info_vista.setText("")
            if self.b_vista.isChecked():
                self.b_vista.blockSignals(True)
                self.b_vista.setChecked(False)
                self.b_vista.blockSignals(False)
            return
        if not self.dev:
            self.vista.poner(None, "No encuentro la Facecam conectada.")
            return self._desmarcar()
        nodo = camara.nodo(self.dev)
        otro = quien_la_usa(nodo)
        if otro:
            self.vista.poner(None, f"La cámara la está usando {otro}.\n"
                                   "Los controles funcionan igual: mira la imagen allí.")
            return self._desmarcar()
        disp = next((d for d in QMediaDevices.videoInputs()
                     if bytes(d.id()).decode(errors="replace") == nodo), None)
        if disp is None:
            self.vista.poner(None, "Qt no ve la cámara todavía. Vuelve a probar en un momento.")
            return self._desmarcar()
        cam = QCamera(disp)
        formatos = [f for f in disp.videoFormats() if f.resolution() == VISTA_RES]
        if formatos:
            cam.setCameraFormat(max(formatos, key=lambda f: f.maxFrameRate()))
        cam.errorOccurred.connect(lambda _e, txt: self.vista.poner(None, f"Sin imagen: {txt}"))
        self.sesion.setCamera(cam)
        self.camera = cam
        cam.start()
        self.vista.poner(None, "Abriendo la cámara…")
        r = cam.cameraFormat().resolution()
        self.info_vista.setText(f"{r.width()}×{r.height()} · apágala antes de abrir OBS")

    def _desmarcar(self) -> None:
        self.b_vista.blockSignals(True)
        self.b_vista.setChecked(False)
        self.b_vista.blockSignals(False)
        self.info_vista.setText("")

    def fotograma(self, frame) -> None:
        ahora = time.monotonic()
        if ahora - self._ultimo < 1 / 30:   # no hace falta pintar más de 30 por segundo
            return
        self._ultimo = ahora
        self.vista.poner(frame.toImage())

    # --- presets y guardar en la cámara

    def aviso(self, txt: str) -> None:
        m = QMessageBox(QMessageBox.Warning, "Facecam", txt, parent=self)
        m.setStyleSheet(DIALOGO)
        m.exec()

    def pregunta(self, txt: str) -> bool:
        m = QMessageBox(QMessageBox.Question, "Facecam", txt, QMessageBox.Yes | QMessageBox.No, self)
        m.setStyleSheet(DIALOGO)
        return m.exec() == QMessageBox.Yes

    def listar(self) -> None:
        self.combo.clear()
        self.combo.addItems(camara.presets())
        arr = camara.preset_arranque()
        self.arranque.setText(f"Al arrancar: {arr or '—'}")

    def guardar(self) -> None:
        if not self.dev:
            return
        d = QInputDialog(self)
        d.setStyleSheet(DIALOGO)
        d.setWindowTitle("Guardar preset")
        d.setLabelText("Nombre:")
        d.setTextValue(self.combo.currentText())
        if not d.exec() or not d.textValue().strip():
            return
        nombre = d.textValue().strip()
        camara.guardar_preset(nombre, camara.valores_actuales(self.dev))
        self.listar()
        self.combo.setCurrentText(nombre)

    def cargar(self) -> None:
        vals = camara.leer_preset(self.combo.currentText())
        if vals and self.dev:
            camara.escribir(self.dev, vals)
            self.refrescar()

    def de_arranque(self) -> None:
        if self.combo.currentText():
            camara.fijar_arranque(self.combo.currentText())
            self.listar()

    def fabrica(self) -> None:
        if self.dev:
            camara.escribir(self.dev, camara.valores_fabrica(self.dev))
            self.refrescar()

    def en_camara(self) -> None:
        try:
            elgato.guardar_en_camara()
        except PermissionError:
            self.aviso(SIN_REGLA)
            return
        except OSError as e:
            self.aviso(f"No se pudo guardar: {e}")
            return
        self.status.setText(f"<span style='color:{VERDE}'>●</span> Guardado en la cámara")

    def closeEvent(self, ev) -> None:
        QSettings("animatek", "facecam-control").setValue("tamano", self.size())
        if self.camera:
            self.camera.stop()
        super().closeEvent(ev)
