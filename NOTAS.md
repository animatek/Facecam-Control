# Notas de la Elgato Facecam

Lo que se sabe de la cámara (USB `0fd9:0078`, firmware compilado el «Jul 14 2022»).
Sacado el 2026-12-10 mirando el tráfico USB entre Elgato Studio (en una máquina
virtual de Windows) y la cámara. No se ha copiado nada de Elgato. Lo único que no sale del tráfico es el modo USB
(`00 b7`), ver abajo.

## Lo que ve Linux

- `uvcvideo`, UVC 1.10. En USB 3 (5 Gbps) da UYVY sin comprimir hasta 1080p60, y
  también MJPEG. Interfaces: 0 y 1 vídeo, 2 HID (solo endpoint de entrada `0x89`).
- Unidades: cámara (1) → proceso (2) → **extensión de Elgato (3)** → salida (4).
  GUID de la extensión: `a8e5782b-36e6-4fa1-87f8-83e32b323124`.
- Modos de exposición: solo **Auto** y **Shutter Priority** (no hay «Manual»). Por
  eso el kernel no deja escribir `exposure_time_absolute` (EACCES: solo lo permite en
  modo Manual), aunque Elgato Studio sí lo hace en Shutter Priority.

## Qué es cada ajuste de Elgato Studio

| Elgato Studio | En la cámara |
| --- | --- |
| Zoom | estándar: zoom absoluto (CT, selector 11) |
| Exposición automática | estándar: modo de exposición (CT 2): `02` auto, `04` shutter priority |
| **Velocidad de obturación** | **extensión 3, selector 20**: 4 bytes LE, pasos de 50 µs (1..5000; 400 = 1/50 s). Al apagar el automático Studio envía modo `04`, el tiempo estándar (CT 4) y después este selector. |
| ISO | estándar: **brillo** (PU 2) |
| Balance automático / Temperatura | estándar: PU 11 / PU 10 |
| Contraste, saturación, nitidez | estándar |
| Guardar en la cámara | **HID**, ver abajo |

Antiparpadeo: Studio no lo enseña. La cámara tiene el estándar (PU 5, 0-2) y guarda
el valor con «Guardar en la cámara».

## Otros controles de la extensión 3

Rangos que la cámara contesta (GET_MIN/MAX/DEF). Sin probar qué hacen:

| Selector | Tamaño | Rango | Def. | Idea |
| --- | --- | --- | --- | --- |
| 8 | 1 | 0-2 | 1 | ¿otro antiparpadeo? |
| 18, 19, 25 | 1 | 0-1 | 0 | interruptores |
| 21 | 2 | 0-100 | 60 | ¿porcentaje? |
| 26, 27 | 4 | 0-0 | 0 | ¿memoria / firmware? |
| 28 | 2 | 0-1 | 0 | interruptor |

**No escribir en ellos sin probar antes qué hacen.**

## Canal HID (interfaz 2)

Informes de 1024 bytes, sin ID de informe. Studio manda órdenes con SET_REPORT
(salida) y lee la respuesta con GET_REPORT (entrada). El primer byte de datos es
`00`, el segundo la orden.

- **Guardar en la cámara**: `00 b3`; la respuesta es `02 0c` mientras graba y
  `02 00` cuando acaba (medio segundo). Después `00 b4` y otra vez esperar `02 00`.
  Probado en Linux el 2026-12-10: los ajustes siguen tras desenchufarla.
- `00 bb` y `00 cc`: identificación (`cc` devuelve la fecha del firmware).
- **Modo de transferencia USB del vídeo**: `00 b7 00` isócrono, `00 b7 01` bulk,
  `00 b7 02` consulta. Respuesta a la consulta: `04 00 xx MM`, con `MM` = 0 isócrono,
  1 bulk. Se guarda en la cámara, que se desconecta y vuelve sola (unos 2 s). El modo
  también se ve sin preguntar, en el tipo del endpoint `0x83` de los descriptores USB:
  es lo que lee el panel. Probado en Linux el 2026-12-31 con el firmware 4.09, en los
  dos sentidos; se mantiene tras desenchufarla. La orden y el mínimo de firmware 3.00
  salen de un análisis estático de Camera Hub 1.5.1 (sin copiar código).
  A 1080p60 UYVY en el mismo puerto USB, 2 minutos en cada modo: en bulk, 90
  fotogramas perdidos y 13 parones de más de 83 ms; en isócrono, 10 y ninguno.
- `00 a2 03`, `00 a2 04`, `00 dd 03 0e…11`, `00 dd 06 06…07`: Studio
  las repite cada pocos segundos; parecen consultas de estado. Sin usar.

En Linux el nodo `hidraw` es solo de root: hace falta `70-elgato-facecam.rules`.

## Problemas conocidos

- Al devolver la cámara desde una máquina virtual, la extensión de Elgato contesta
  con STALL (EPIPE) a todo; los controles estándar siguen bien. Se arregla
  desenchufando y enchufando.
- La vista en directo y OBS no pueden usar la cámara a la vez (V4L2).

## Cómo se hizo la captura

QEMU graba el tráfico de un dispositivo USB pasado a la máquina virtual con la
propiedad `pcap` (en libvirt, con `<qemu:override>` sobre el `hostdev`), en formato
usbmon. Así no hace falta el módulo `usbmon` del kernel. La captura se queda en
`capturas/`, fuera de Git: lleva el número de serie de la cámara.
