#!/usr/bin/env python3
"""Lee una captura usbmon (pcap de QEMU) y lista las peticiones UVC de control."""
import struct, sys
REQ = {0x01:"SET_CUR",0x81:"GET_CUR",0x82:"GET_MIN",0x83:"GET_MAX",0x84:"GET_RES",
       0x85:"GET_LEN",0x86:"GET_INFO",0x87:"GET_DEF"}
UNITS = {1:"CT(cámara)",2:"PU(proceso)",3:"XU-Elgato"}
def leer(path):
    d=open(path,'rb').read()
    magic,=struct.unpack('<I',d[:4]); end='<' if magic in (0xa1b2c3d4,0xa1b23c4d) else '>'
    lt=struct.unpack(end+'I',d[20:24])[0]
    off=24; pend={}
    while off+16<=len(d):
        ts,tu,incl,orig=struct.unpack(end+'IIII',d[off:off+16]); off+=16
        p=d[off:off+incl]; off+=incl
        hlen=64 if lt==220 else 48
        if len(p)<hlen: continue
        uid,typ,xfer,epnum,dev,bus,setup_flag,data_flag=struct.unpack('<QccBBHcc',p[:16])
        typ=typ.decode(); xfer=xfer[0]
        if xfer!=2 or (epnum&0x7f)!=0: continue   # solo control ep0
        status,length,dlen=struct.unpack('<iII',p[28:40])
        setup=p[40:48]; payload=p[hlen:hlen+dlen]
        t=ts+tu/1e6
        if typ=='S':
            bm,req,val,idx,ln=struct.unpack('<BBHHH',setup)
            pend[uid]=(t,bm,req,val,idx,ln,payload)
        elif typ=='C' and uid in pend:
            t0,bm,req,val,idx,ln,out=pend.pop(uid)
            if bm&0x60!=0x20: continue   # solo class requests
            data=out if req==0x01 else payload
            yield t0,REQ.get(req,hex(req)),idx>>8,val>>8,idx&0xff,data,status
if __name__=='__main__':
    t0=None
    for t,r,unit,sel,itf,data,st in leer(sys.argv[1]):
        if len(sys.argv)>2 and r!='SET_CUR': continue
        t0=t0 or t
        print(f"{t-t0:8.3f} {r:8} {UNITS.get(unit,unit):12} sel={sel:2} itf={itf} {data.hex(' ')} {'' if st==0 else 'st='+str(st)}")
