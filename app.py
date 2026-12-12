from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, Response
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
from io import BytesIO
import struct
import uvicorn

app = FastAPI()
@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))

def psd(layers):
    w,h=layers[0][1].size
    records=[]; pixels=[]
    def pack(fmt,*v): return struct.pack(">"+fmt,*v)
    for name,img in layers:
        channels=[c.tobytes() for c in img.convert("RGBA").split()]
        ids=[0,1,2,-1]
        n=name.encode("ascii","replace")[:255]
        extra=pack("II",0,0)+bytes([len(n)])+n
        extra+=b"\0"*((-len(extra))%4)
        records.append(pack("iiiiH",0,0,h,w,4)+b"".join(pack("hI",i,len(c)+2) for i,c in zip(ids,channels))+b"8BIMnorm"+bytes([255,0,0,0])+pack("I",len(extra))+extra)
        pixels.extend(b"\0\0"+c for c in channels)
    info=pack("h",len(layers))+b"".join(records)+b"".join(pixels)
    info+=b"\0"*(len(info)%2)
    section=pack("I",len(info))+info+pack("I",0)
    merged=Image.new("RGBA",(w,h))
    for _,im in reversed(layers): merged=Image.alpha_composite(merged,im)
    return b"8BPS"+pack("H",1)+b"\0"*6+pack("HIIHH",3,h,w,8,3)+pack("II",0,0)+pack("I",len(section))+section+b"\0\0"+b"".join(c.tobytes() for c in merged.convert("RGB").split())

@app.post("/export")
async def export(reference:UploadFile=File(...), width:int=Form(1200), height:int=Form(800)):
    if not (64<=width<=3000 and 64<=height<=3000): raise HTTPException(400,"Invalid dimensions")
    raw=await reference.read(15*1024*1024+1)
    if len(raw)>15*1024*1024: raise HTTPException(413,"Image too large")
    try:
        with Image.open(BytesIO(raw)) as im:
            if im.width*im.height>25000000: raise ValueError()
            ref=ImageOps.contain(ImageOps.exif_transpose(im).convert("RGBA"),(width,height))
    except Exception: raise HTTPException(400,"Invalid image")
    bg=Image.new("RGBA",(width,height),"white")
    layer=Image.new("RGBA",(width,height))
    layer.paste(ref,((width-ref.width)//2,(height-ref.height)//2))
    return Response(psd([("Reference",layer),("Background",bg)]),media_type="application/octet-stream",headers={"Content-Disposition":"attachment; filename=design.psd"})

if __name__=="__main__": uvicorn.run(app,host="127.0.0.1",port=8000)
