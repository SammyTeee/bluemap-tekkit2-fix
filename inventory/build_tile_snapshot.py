"""Bake selected tile-entity geometry into a disposable BlueMap-only world copy.

Never point Minecraft at the resulting world: its synthetic block IDs only exist
for the matching overlay pack. Run again into fresh paths for a new snapshot.
"""
import argparse
from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import re
import struct
import time
import zlib
from zipfile import ZipFile, ZIP_DEFLATED
import nbtlib
from nbtlib import Compound, Int, String
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / 'server/mods'
NS = 'tekkit2_snapshot'
FACES = ('down','up','north','south','west','east')
ROT = ((3,4,2,5),(3,5,2,4),(1,5,0,4),(1,4,0,5),(1,2,0,3),(1,3,0,2))


def box(lo, hi):
    return {'from':lo,'to':hi,'faces':{f:{'texture':'#all'} for f in FACES}}


def branch(mask, width):
    lo,hi=8-width/2,8+width/2
    elements=[box([lo,lo,lo],[hi,hi,hi])]
    for d in range(6):
        if not mask & (1<<d): continue
        low=[lo,lo,lo]; high=[hi,hi,hi]; axis=(1,1,2,2,0,0)[d]
        if d%2==0: low[axis]=0
        else: high[axis]=16
        elements.append(box(low,high))
    return elements


def wire(parts):
    result=[]
    for side,mask in parts:
        axis=(1,1,2,2,0,0)[side]
        low=[6,6,6]; high=[10,10,10]
        low[axis],high[axis]=((0,1) if side%2==0 else (15,16))
        result.append(box(low[:],high[:]))
        for i,d in enumerate(ROT[side]):
            if not mask & (1<<i): continue
            l,h=low[:],high[:]; a=(1,1,2,2,0,0)[d]
            if d%2==0: l[a]=0
            else: h[a]=16
            result.append(box(l,h))
    return result


def signature(te):
    name=str(te.get('id',''))
    if name=='ic2:cable':
        kind=int(te.get('CableType',-1))
        if kind not in (0,1,2,3,4,7): return None
        return ('cable',kind,int(te.get('Insulation',0)),int(te.get('WireColor',0)),int(te.get('Connection',0)) & 63)
    if name=='buildcrafttransport:pipe_holder' and 'pipe' in te:
        p=te['pipe']; key=str(p.get('def','')).split(':')[-1]
        con=int(p.get('con',0)); mask=sum((1<<i) for i in range(6) if (con>>(2*i))&3)
        if re.fullmatch('[a-z0-9_]+',key): return ('pipe',key,mask)
    if name=='ccmp:saved_multipart':
        parts=te.get('parts',[])
        if parts and all(str(p.get('id',''))=='projectred-transmission:wireredalloy' for p in parts):
            wires=[]
            for p in parts:
                side=int(p.get('side',-1)); con=int(p.get('connMap',0))
                if not 0<=side<6: return None
                mask=sum(1<<i for i in range(4) if con & (0x111<<i))
                wires.append((side,mask))
            return ('wire',tuple(sorted(wires)))
    return None


def read_chunks(path):
    data=path.read_bytes()
    if len(data)<8192: return [], bytes(4096)
    chunks=[]
    for i in range(1024):
        off=int.from_bytes(data[i*4:i*4+4],'big')>>8
        if not off: continue
        pos=off*4096; length,codec=struct.unpack_from('>IB',data,pos)
        raw=data[pos+5:pos+4+length]
        if len(raw)!=length-1: raise ValueError(f'incomplete region read: {path}')
        if codec==2: raw=zlib.decompress(raw)
        elif codec==1: raw=zlib.decompress(raw,31)
        elif codec!=3: raise ValueError(f'unknown compression {codec}')
        chunks.append((i,nbtlib.File.parse(BytesIO(raw))))
    return chunks,data[4096:8192]


def write_region(path, chunks, timestamps):
    header=bytearray(4096); body=bytearray(); offset=2
    for slot,root in chunks:
        buf=BytesIO(); root.write(buf); raw=zlib.compress(buf.getvalue()); payload=struct.pack('>I',len(raw)+1)+b'\x02'+raw
        sectors=(len(payload)+4095)//4096
        if sectors>255: raise ValueError(f'oversize chunk in {path.name}')
        struct.pack_into('>I',header,slot*4,(offset<<8)|sectors); body.extend(payload.ljust(sectors*4096,b'\0')); offset+=sectors
    temporary=path.with_suffix('.tmp')
    temporary.write_bytes(header+timestamps+body)
    os.replace(temporary,path)


def freeze(value):
    return tuple(freeze(x) for x in value) if isinstance(value,list) else value


def refresh(source, snapshot):
    saved=json.loads((snapshot/'snapshot-models.json').read_text())
    signatures={freeze(row['signature']):row['id'] for row in saved}
    seen={}
    while True:
        for path in sorted((source/'region').glob('r.*.*.mca')):
            try:
                st=path.stat(); stamp=(st.st_mtime_ns,st.st_size)
                if seen.get(path.name)==stamp: continue
                chunks,timestamps=read_chunks(path)
                if (path.stat().st_mtime_ns,path.stat().st_size)!=stamp: continue
                unmatched=0
                for _,root in chunks:
                    ch=root['Level']; sections={int(s['Y']):s for s in ch.get('Sections',[])}; writable=set()
                    for te in ch.get('TileEntities',[]):
                        sig=signature(te)
                        if sig is None: continue
                        if sig not in signatures:
                            unmatched+=1; continue
                        x,y,z=(int(te[k]) for k in ('x','y','z')); sec=sections.get(y//16)
                        if sec is None: continue
                        if y//16 not in writable:
                            for field in ('Blocks','Data','Add'):
                                if field in sec: sec[field]=nbtlib.ByteArray(sec[field].copy())
                            writable.add(y//16)
                        idx=signatures[sig]; i=(y%16)*256+(z%16)*16+x%16; shift=(i%2)*4
                        sec['Blocks'][i]=(idx&255) if (idx&255)<128 else (idx&255)-256
                        if 'Add' not in sec: sec['Add']=nbtlib.ByteArray([0]*2048)
                        a=(int(sec['Add'][i//2])&255 & ~(15<<shift)) | (((idx>>8)&15)<<shift)
                        sec['Add'][i//2]=a if a<128 else a-256
                        d=int(sec['Data'][i//2])&255 & ~(15<<shift); sec['Data'][i//2]=d if d<128 else d-256
                write_region(snapshot/'region'/path.name,chunks,timestamps); seen[path.name]=stamp
                print(f'Updated {path.name}; {unmatched} new model variants need a fresh snapshot',flush=True)
            except (OSError,ValueError,EOFError,zlib.error) as exc:
                print(f'Retrying {path.name}: {exc}',flush=True)
        time.sleep(15)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('source',type=Path); ap.add_argument('snapshot',type=Path); ap.add_argument('overlay',type=Path); ap.add_argument('--watch',action='store_true'); args=ap.parse_args()
    if args.watch:
        refresh(args.source,args.snapshot)
        return
    if args.snapshot.exists() or args.overlay.exists(): raise SystemExit('Use fresh snapshot and overlay paths')
    args.snapshot.mkdir(parents=True); (args.snapshot/'region').mkdir()
    level=nbtlib.load(args.source/'level.dat'); reg=level['FML']['Registries']['minecraft:blocks']['ids']
    used={int(x['V']) for x in reg}; free=iter(i for i in range(1,4096) if i not in used)
    signatures={}; regions=[]; totals=Counter()
    for f in sorted((args.source/'region').glob('r.*.*.mca')):
        chunks,timestamps=read_chunks(f)
        for slot,root in chunks:
            ch=root['Level']; sections={int(s['Y']):s for s in ch.get('Sections',[])}
            writable_sections=set()
            for te in ch.get('TileEntities',[]):
                sig=signature(te)
                if sig is None: continue
                x,y,z=(int(te[k]) for k in ('x','y','z')); sec=sections.get(y//16)
                if sec is None: continue
                if y//16 not in writable_sections:
                    for field in ('Blocks','Data','Add'):
                        if field in sec: sec[field]=nbtlib.ByteArray(sec[field].copy())
                    writable_sections.add(y//16)
                if sig not in signatures:
                    idx=next(free); key=f'{NS}:snapshot_{len(signatures)}'
                    signatures[sig]=(idx,key); reg.append(Compound({'V':Int(idx),'K':String(key)}))
                idx,key=signatures[sig]; i=(y%16)*256+(z%16)*16+x%16
                # NBT byte arrays are signed; preserve the other half-byte.
                sec['Blocks'][i]=(idx&255) if (idx&255)<128 else (idx&255)-256
                if 'Add' not in sec: sec['Add']=nbtlib.ByteArray([0]*2048)
                shift=(i%2)*4; a=int(sec['Add'][i//2])&255
                a=(a & ~(15<<shift)) | (((idx>>8)&15)<<shift)
                sec['Add'][i//2]=a if a<128 else a-256
                d=int(sec['Data'][i//2])&255; d &= ~(15<<shift); sec['Data'][i//2]=d if d<128 else d-256
                totals[sig[0]]+=1
        regions.append((f.name,chunks,timestamps))
    level.save(args.snapshot/'level.dat')
    for name,chunks,timestamps in regions:
        write_region(args.snapshot/'region'/name,chunks,timestamps)
    (args.snapshot/'snapshot-models.json').write_text(json.dumps([
        {'signature':sig,'id':idx,'key':key} for sig,(idx,key) in signatures.items()]))
    args.overlay.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(args.overlay,'w',ZIP_DEFLATED) as pack, ZipFile(MODS/'IC2Classic-1.12.2-1.5.11.jar') as ic2, ZipFile(MODS/'buildcraft-all-7.99.24.8.jar') as bc, ZipFile(MODS/'ProjectRed-1.12.2-4.9.4.120-integration.jar') as pr:
        def put(path,data): pack.writestr(path,json.dumps(data,separators=(',',':')))
        put('pack.mcmeta',{'pack':{'pack_format':3,'description':'Render-only snapshot tile entities'}})
        sheet=Image.open(BytesIO(ic2.read('assets/ic2/textures/sprites/block_cable.png'))).convert('RGBA')
        pack.writestr(f'assets/{NS}/textures/blocks/redalloy.png',pr.read('assets/projectred/textures/blocks/integration/redalloy.png'))
        textures={'redalloy'}; mappings={}; properties={}
        for sig,(idx,key) in signatures.items():
            name=key.split(':')[1]
            if sig[0]=='wire': tex='redalloy'; elements=wire(sig[1])
            elif sig[0]=='cable':
                _,kind,ins,color,mask=sig
                indices={0:[0,17],1:[34,51,68],2:[85,102,119,136],3:[153],4:[170],7:[221,238,255]}
                base=indices.get(kind,[0]); n=base[min(ins,len(base)-1)]+min(max(color,0),16); tex=f'cable_{n}'
                if tex not in textures:
                    im=sheet.crop(((n%17)*16,(n//17)*16,(n%17+1)*16,(n//17+1)*16)); b=BytesIO(); im.save(b,format='PNG'); pack.writestr(f'assets/{NS}/textures/blocks/{tex}.png',b.getvalue()); textures.add(tex)
                elements=branch(mask,4 if kind==3 else 6)
            else:
                _,kind,mask=sig; tex=f'pipe_{kind}'
                if tex not in textures:
                    candidates=[f'assets/buildcrafttransport/textures/pipes/{kind}.png',f'assets/buildcrafttransport/textures/pipes/{kind}_clear.png']
                    source=next((x for x in candidates if x in bc.namelist()),None)
                    if source is None: source='assets/buildcrafttransport/textures/pipes/structure.png'
                    pack.writestr(f'assets/{NS}/textures/blocks/{tex}.png',bc.read(source)); textures.add(tex)
                elements=branch(mask,8)
            put(f'assets/{NS}/models/block/{name}.json',{'textures':{'all':f'{NS}:blocks/{tex}'},'elements':elements})
            put(f'assets/{NS}/blockstates/{name}.json',{'variants':{'render=static':{'model':key}}})
            mappings[key+':0']=key+'[render=static]'; properties[key]={'culling':False,'occluding':False}
        put(f'assets/{NS}/bluemap/blockIds.json',mappings); put(f'assets/{NS}/bluemap/blockProperties.json',properties)
    print('snapshot:',dict(totals),'distinct models:',len(signatures))

if __name__=='__main__': main()
