#!/usr/bin/env python3
"""Vuelca las órdenes HID (interfaz 2) de la Facecam desde una captura usbmon de QEMU.
Uso: hidpcap.py captura.pcap [desde_segundos_epoch]"""
import struct, sys
d=open(sys.argv[1],'rb').read(); desde=float(sys.argv[2]) if len(sys.argv)>2 else 0
off=24; pend=None
while off+16<=len(d):
    ts,tu,incl,orig=struct.unpack('<IIII',d[off:off+16]); off+=16; p=d[off:off+incl]; off+=incl
    if p[9]!=2: continue
    typ=chr(p[8]); dlen=struct.unpack('<I',p[36:40])[0]; t=ts+tu/1e6
    if typ=='S': pend=(t,p[40:48],p[64:64+dlen]); continue
    if not pend: continue
    t1,setup,o=pend; pend=None
    bm,req,val,idx,ln=struct.unpack('<BBHHH',setup)
    if idx&0xff!=2 or bm&0x60!=0x20 or t1<desde: continue
    data=(p[64:64+dlen] if bm&0x80 else o).rstrip(b'\0')
    print(f"{t1:.3f} {'IN ' if bm&0x80 else 'OUT'} req={req:02x} {data.hex(' ')}")
