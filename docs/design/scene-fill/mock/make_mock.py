"""Static beat mock: background + present heroine portraits + placeholder line (Pillow). Not a Ren'Py run.
Usage: python3 make_mock.py <background.png> <out.jpg> <M04,M01,M08> <speaker> <line> [caption]
Portraits: /Users/yuminseog/loom_hq/storage/highlight/identity/final (loom PR #29). White backgrounds are keyed out by flood fill, so a white rim remains (H8)."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
bg_path, out = sys.argv[1], sys.argv[2]
cast = sys.argv[3].split(',')          # e.g. M04,M01,M08
speaker, line = sys.argv[4], sys.argv[5]
caption = sys.argv[6] if len(sys.argv) > 6 else ''
ROOT='/Users/yuminseog/loom_hq/storage/highlight/identity/final'
W,H=1600,900
bg=Image.open(bg_path).convert('RGB').resize((W,H),Image.LANCZOS)
def cutout(p):
    im=Image.open(p).convert('RGB')
    w,h=im.size
    # flood-fill near-white background from the edges into a mask
    mask=Image.new('L',(w,h),0)
    px=im.load(); mk=mask.load()
    from collections import deque
    q=deque([(x,0) for x in range(w)]+[(0,y) for y in range(h)]+[(w-1,y) for y in range(h)])
    seen=set()
    while q:
        x,y=q.popleft()
        if (x,y) in seen or x<0 or y<0 or x>=w or y>=h: continue
        seen.add((x,y))
        r,g,b=px[x,y]
        if min(r,g,b)>=236 and max(r,g,b)-min(r,g,b)<=14:
            mk[x,y]=255
            q.extend(((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
    alpha=Image.eval(mask.filter(ImageFilter.GaussianBlur(1.2)),lambda v:255-v)
    im.putalpha(alpha)
    return im
fig_h=int(H*0.80)
xs={1:[W//2],2:[int(W*0.33),int(W*0.67)],3:[int(W*0.2),int(W*0.5),int(W*0.8)]}[len(cast)]
canvas=bg.copy()
for m,x in zip(cast,xs):
    p=cutout(f'{ROOT}/{m}/{m}-portrait.png')
    s=fig_h/p.height; p=p.resize((int(p.width*s),fig_h),Image.LANCZOS)
    canvas.paste(p,(x-p.width//2,H-fig_h+60),p)
ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
d.rounded_rectangle((60,H-210,W-60,H-30),radius=22,fill=(255,255,255,225),outline=(150,170,210,255),width=3)
d.rounded_rectangle((90,H-250,330,H-195),radius=16,fill=(120,150,215,240))
canvas=Image.alpha_composite(canvas.convert('RGBA'),ov)
d=ImageDraw.Draw(canvas)
font='/System/Library/Fonts/AppleSDGothicNeo.ttc'
f1=ImageFont.truetype(font,30,index=6); f2=ImageFont.truetype(font,34,index=2); f3=ImageFont.truetype(font,22,index=2)
d.text((210,H-223),speaker,font=f1,fill='white',anchor='mm')
d.text((110,H-160),line,font=f2,fill=(40,40,60))
if caption:
    d.rounded_rectangle((W-560,24,W-24,70),radius=12,fill=(0,0,0,140))
    d.text((W-292,47),caption,font=f3,fill='white',anchor='mm')
canvas.convert('RGB').save(out,quality=88)
print(out)
