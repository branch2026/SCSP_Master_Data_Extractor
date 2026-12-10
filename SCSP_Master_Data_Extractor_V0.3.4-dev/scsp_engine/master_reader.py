"""SCSP Master Data structural research, phase 1. Requires original V0.2.2 engine.
Candidate schemas, not official IL2CPP definitions. No sample offsets used for locating named collections.
"""
import argparse, hashlib, json, math, struct, sys
from pathlib import Path

class Invalid(ValueError): pass

def need(ok,msg):
    if not ok: raise Invalid(msg)

class Reader:
    def __init__(self,b,p): self.b=b; self.p=p; self.rebuilt=bytearray()
    def take(self,n):
        need(0<=n<=len(self.b)-self.p, f'out of bounds at {self.p}, size {n}')
        r=self.b[self.p:self.p+n]; self.p+=n; return r
    def num(self,fmt):
        x=struct.unpack('<'+fmt,self.take(struct.calcsize('<'+fmt)))[0]
        self.rebuilt.extend(struct.pack('<'+fmt,x)); return x
    def i(self): return self.num('i')
    def flag(self):
        n=self.num('B'); need(n in (0,1),'invalid flag'); return n
    def arr(self):
        n=self.i(); need(0<=n<=min(100000,(len(self.b)-self.p)//4),'invalid array count')
        return [self.i() for _ in range(n)]
    def string(self):
        n=self.i()
        if n==-1:return None
        if n>=0:
            s=self.take(2*n).decode('utf-16-le'); self.rebuilt.extend(s.encode('utf-16-le')); return s
        c=self.i(); s=self.take(~n).decode('utf-8'); need(c==len(s.encode('utf-16-le'))//2,'UTF16 length mismatch'); self.rebuilt.extend(s.encode('utf-8'));return s
    def fbits(self):
        bits=self.num('I'); f=struct.unpack('<f',struct.pack('<I',bits))[0]
        return {'bits_hex':f'{bits:08x}','float32_candidate':f if math.isfinite(f) else None}

def string_array(r):
    n=r.i(); need(0<=n<=min(100000,(len(r.b)-r.p)//4),'invalid string array count');return [r.string() for _ in range(n)]

def fields(r,types):
    funcs={'i':r.i,'b':r.flag,'a':r.arr,'s':r.string,'q':lambda:r.num('Q'),'f':r.fbits,'S':lambda: string_array(r)}
    return [funcs[x]() for x in types]

SCHEMAS={
 'accessory_candidate':('mlAccessory_UnlockPremise','iiiiib'),
 'costume_candidate':('mlCostume_UnlockPremise','iiiibqabb'),
 'costume_set_candidate':('mlCostumeSet_Name','iii aia'.replace(' ','')),
 'hairstyle_candidate':('mlHairstyle_UnlockPremise','iii iab'.replace(' ','')),
 'character_candidate':('mlCharacterText_Name','ii'+'s'*4+'i'+'s'*13+'iii'+'fff'+'s'*4+'fis i'.replace(' ','')),
}
CHAR_NAMES=['id','group_id_candidate','given_name_code','family_name_code','given_name_kana','family_name_kana','age_candidate','blood_type','birthday_mmdd','zodiac','dominant_hand','birthplace','height','weight','hobby','special_skill','profile','color_1','color_2','color_3']

def parse(b,p,types,ids=None):
    r=Reader(b,p); count=r.i(); need(0<count<=100000 and count<=len(b)-r.p,'bad collection count')
    if ids is not None: need(count==len(ids),'count mismatch')
    rows=[]
    for j in range(count):
        start=r.p; need(r.num('B')==len(types),f'wrong member count at {start}')
        vals=fields(r,types)
        if ids is not None: need(vals[0]==ids[j],f'ID mismatch at {start}')
        rows.append({'offset':start,'end':r.p,'fields':{f'f{k:02d}':v for k,v in enumerate(vals,1)}})
    need(bytes(r.rebuilt)==b[p:r.p],'re-encoding mismatch')
    return {'collection_offset':p,'end_exclusive':r.p,'bytes':r.p-p,'count':count,'member_count':len(types),'layout':types,'roundtrip_equal':True,'rows':rows}
