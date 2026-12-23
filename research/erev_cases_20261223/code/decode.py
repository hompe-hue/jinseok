"""Decode CRUISE M NBF result columns to the seven component CSVs used by the frozen evaluator."""
import struct,re,sys,json
from pathlib import Path
import numpy as np,pandas as pd
U={'percent':'%','no':'-','kW.h':'kW.h'}
def nbf(p):
    b=Path(p).read_bytes();assert b[:4]==b'RIFF' and b[8:12]==b'NBF ';i=b.index(b'COLS')+4;o={}
    while i<len(b)-8:
        if b[i:i+4]!=b'COL ':break
        n=struct.unpack_from('<I',b,i+4)[0];j=i+8;end=j+n
        assert b[j:j+1]==b'@';k=b.index(b'\0',j);name=b[j+1:k].decode()
        assert b[k+1:k+2]==b'A';e=b.index(b'\0',k+1);unit=b[k+2:e].decode()
        cnt=(end-e-1-4)//8;off=end-cnt*8
        for q in range(e+1,e+4):
            if struct.unpack_from('<I',b,q)[0]*8==end-(q+4):cnt=struct.unpack_from('<I',b,q)[0];off=q+4;break
        else:raise SystemExit(('layout',name))
        o[name]=(unit,np.frombuffer(b,'<f8',cnt,off));i=end
    return o
def curves(ppd):
    s=Path(ppd).read_text(encoding='utf-8',errors='replace')
    return {m[1]:(m[2],m[3],m[4]) for m in re.finditer(r'legend = "([^"]*)"\s*(?:(?!legend =).)*?ylocation = CRUISE_BINARY "\./([^"]+)" "([^"]*)"\s*yunit = "([^"]*)"',s,re.S)}
def load(res):
    res=Path(res);c=curves(res/'results.ppd');cache={}
    def get(leg):
        f,col,yu=c[leg]
        if f not in cache:cache[f]=nbf(res/f)
        u,x=cache[f][col];return cache[f]['Time'][1],x,u,yu
    return c,get
