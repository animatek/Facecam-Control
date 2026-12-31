"""Controles propios de la Elgato Facecam, que el driver estándar de Linux no enseña.

Sacados el 2026-12-10 mirando qué le envía Elgato Studio a la cámara (ver NOTAS.md).

- Unidad de extensión 3 (GUID a8e5782b-36e6-4fa1-87f8-83e32b323124), selector 20:
  tiempo de exposición, 4 bytes LE, pasos de 50 µs (1..5000; 400 = 1/50 s).
  Studio lo usa con auto_exposure en «Shutter Priority» (UVC 0x04).
- HID (interfaz 2, informes de 1024 bytes sin ID): «00 b3» guarda en la memoria de la
  cámara; se espera a que el estado deje de ser 0x0c y después «00 b4».
- HID «00 b7»: modo de transferencia USB del vídeo (isócrono o bulk).
"""
import ctypes, fcntl, glob, os, struct, time

UVC_SET_CUR, UVC_GET_CUR, UVC_GET_MIN, UVC_GET_MAX = 0x01, 0x81, 0x82, 0x83
XU_UNIT, XU_EXPOSICION = 3, 20

class _Q(ctypes.Structure):
    _fields_ = [("unit", ctypes.c_uint8), ("selector", ctypes.c_uint8), ("query", ctypes.c_uint8),
                ("size", ctypes.c_uint16), ("data", ctypes.POINTER(ctypes.c_uint8))]
_UVCIOC_CTRL_QUERY = (3 << 30) | (ctypes.sizeof(_Q) << 16) | (ord('u') << 8) | 0x21

def _xu(dev, query, selector, size, valor=None):
    buf = (ctypes.c_uint8 * size)(*(valor.to_bytes(size, 'little') if valor is not None else b'\0' * size))
    q = _Q(XU_UNIT, selector, query, size, buf)
    fd = os.open(dev, os.O_RDWR)
    try:
        fcntl.ioctl(fd, _UVCIOC_CTRL_QUERY, q)
    finally:
        os.close(fd)
    return int.from_bytes(bytes(buf), 'little')

def exposicion(dev):            return _xu(dev, UVC_GET_CUR, XU_EXPOSICION, 4)
def exposicion_rango(dev):      return _xu(dev, UVC_GET_MIN, XU_EXPOSICION, 4), _xu(dev, UVC_GET_MAX, XU_EXPOSICION, 4)
def fijar_exposicion(dev, v):   _xu(dev, UVC_SET_CUR, XU_EXPOSICION, 4, int(v))
def a_segundos(v):              return v * 50e-6

# --- HID: guardar en la cámara
def hidraw():
    for h in glob.glob('/sys/class/hidraw/hidraw*'):
        try:
            if 'Elgato Facecam' in open(f'{h}/device/uevent').read():
                return '/dev/' + os.path.basename(h)
        except OSError:
            pass
    return None

# --- modo de transferencia USB del vídeo
ISOCRONO, BULK = 0, 1   # lo que espera «00 b7»
FW_MODO_USB = 0x0300    # Elgato tampoco lo ofrece con un firmware anterior al 3.00

def _usb(dev):
    """Carpeta de la cámara en sysfs, solo si es la Facecam original.

    La Facecam Pro y otras usan órdenes distintas: a esas no se les escribe."""
    d = os.path.realpath(f'/sys/class/video4linux/{os.path.basename(os.path.realpath(dev))}/device/..')
    try:
        ids = [open(f'{d}/{f}').read().strip() for f in ('idVendor', 'idProduct')]
    except OSError:
        return None
    return d if ids == ['0fd9', '0078'] else None

def _tipo_video(desc):
    """Busca en los descriptores USB el tipo del endpoint de vídeo."""
    i, video = 0, False
    while i + 2 <= len(desc) and desc[i] >= 2:
        d = desc[i:i + desc[i]]
        if d[1] == 4 and len(d) >= 9:        # interfaz: ¿clase vídeo, subclase streaming?
            video = d[5:7] == b'\x0e\x02'
        elif d[1] == 5 and len(d) >= 7 and video:   # endpoint
            return {1: ISOCRONO, 2: BULK}.get(d[3] & 3)
        i += desc[i]
    return None

def modo_usb(dev):
    """ISOCRONO, BULK o None si no se sabe o no se puede cambiar. No le envía nada a la cámara."""
    usb = _usb(dev)
    if not usb:
        return None
    try:
        if int(open(f'{usb}/bcdDevice').read(), 16) < FW_MODO_USB:
            return None
        return _tipo_video(open(f'{usb}/descriptors', 'rb').read())
    except OSError:   # se está reconectando
        return None

def fijar_modo_usb(dev, modo, timeout=15.0):
    """Lo guarda en la memoria de la cámara, que se desconecta y vuelve sola en unos segundos."""
    if modo not in (ISOCRONO, BULK):
        raise ValueError(modo)
    actual = modo_usb(dev)
    if actual is None:
        raise OSError("esta cámara o su firmware no permiten cambiarlo")
    if actual == modo:
        return
    nodos = glob.glob(f'{_usb(dev)}/*:*/*/hidraw/hidraw*')
    if len(nodos) != 1:
        raise OSError("no encuentro el HID de la Facecam")
    fd = os.open('/dev/' + os.path.basename(nodos[0]), os.O_RDWR)
    try:
        os.write(fd, b'\0' + bytes([0x00, 0xb7, modo]) + b'\0' * 1021)
    finally:
        os.close(fd)
    fin = time.time() + timeout
    while time.time() < fin:
        time.sleep(0.1)
        if modo_usb(dev) == modo and os.access(dev, os.R_OK | os.W_OK):
            return
    raise OSError("la cámara no volvió con el modo nuevo")

def _hidiocginput(n): return (3 << 30) | (n << 16) | (ord('H') << 8) | 0x0A

def guardar_en_camara(timeout=5.0):
    dev = hidraw()
    if not dev:
        raise OSError("no encuentro el HID de la Facecam")
    fd = os.open(dev, os.O_RDWR)
    try:
        def orden(b):
            os.write(fd, b'\0' + bytes([0x00, b]) + b'\0' * 1022)
        def estado():
            buf = bytearray(1025)
            fcntl.ioctl(fd, _hidiocginput(1025), buf)
            return bytes(buf[1:5])   # buf[0] es el número de informe (0)
        orden(0xb3)
        fin = time.time() + timeout
        while time.time() < fin:
            time.sleep(0.05)
            e = estado()
            if e[0] == 0x02 and e[1] != 0x0c:   # 02 0c = grabando; 02 00 = listo
                break
        else:
            raise OSError("la cámara no terminó de guardar")
        orden(0xb4)
        fin = time.time() + timeout
        while time.time() < fin:
            time.sleep(0.05)
            e = estado()
            if e[0] == 0x02 and e[1] != 0x0c:
                return e
        raise OSError("la cámara no confirmó el guardado")
    finally:
        os.close(fd)
