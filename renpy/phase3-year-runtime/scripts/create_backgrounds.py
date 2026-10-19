"""Original geometric placeholder environments. No character image is modified."""
from PIL import Image, ImageDraw
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'game/images'
W,H=1600,900
for scene in ['campus','library','dorm']:
 im=Image.new('RGB',(W,H),'#eee8e1');d=ImageDraw.Draw(im)
 if scene=='campus':
  for y in range(H):
   p=y/H; d.line((0,y,W,y),fill=(int(215+20*p),int(231-7*p),int(233-16*p)))
  d.ellipse((160,55,320,215),fill='#f9eee2')
  d.polygon([(0,520),(360,440),(850,520),(1600,440),(1600,900),(0,900)],fill='#b9c4ad')
  d.rectangle((170,280,1040,630),fill='#e8daca');d.rectangle((140,255,1065,293),fill='#bdc5c3')
  d.polygon([(90,260),(605,108),(1120,260)],fill='#657a82');d.polygon([(190,246),(605,128),(1020,246)],fill='#e8daca')
  for x in range(225,1000,115):
   for y in [325,440]:
    d.rectangle((x,y,x+64,y+78),fill='#8fa7ae');d.line((x+32,y,x+32,y+78),fill='#eae6dc',width=5);d.line((x,y+37,x+64,y+37),fill='#eae6dc',width=5)
  d.rectangle((552,450,648,630),fill='#53676d');d.rectangle((592,450,600,630),fill='#b6b9ad')
  d.polygon([(530,630),(670,630),(990,900),(225,900)],fill='#d8cfc2')
  for x,y,r in [(40,290,150),(1130,330,190),(1460,270,195)]:
   d.rectangle((x-10,y+60,x+10,720),fill='#808776');d.ellipse((x-r,y-r,x+r,y+r),fill='#95ad99');d.ellipse((x-r+25,y-r-35,x+r-30,y+r-55),fill='#b2c4b0')
 elif scene=='library':
  d.rectangle((0,0,W,H),fill='#c8b79e');d.rectangle((100,80,965,560),fill='#f6eddb')
  for x in [120,350,580,810]:
   d.rectangle((x,95,x+200,540),fill='#c4d9d7');d.ellipse((x+40,110,x+260,420),fill='#b8cbb6');d.line((x+100,95,x+100,540),fill='#f3e9d8',width=14);d.line((x,315,x+200,315),fill='#f3e9d8',width=14)
  d.rectangle((1030,40,1540,675),fill='#8b7665')
  colors=['#a6b4b2','#d6b4a0','#827f8d','#b5b8a0','#d3c6b0']
  for y in [75,220,365,510]:
   for i,x in enumerate(range(1060,1505,35)):
    d.rectangle((x,y+((i%3)*8),x+23,y+100),fill=colors[i%5])
   d.rectangle((1030,y+109,1540,y+125),fill='#d4bea0')
  d.polygon([(0,650),(1600,650),(1600,900),(0,900)],fill='#ac9980')
  d.polygon([(100,605),(850,605),(1110,870),(0,870)],fill='#dfc8a8')
  d.polygon([(310,620),(420,595),(485,670),(390,693)],fill='#f1ede0');d.polygon([(390,693),(485,670),(560,711),(450,740)],fill='#f9f4e8')
  d.rectangle((660,470,675,625),fill='#695f5f');d.polygon([(570,483),(750,483),(715,417),(610,417)],fill='#929c92')
 else:
  d.rectangle((0,0,W,H),fill='#c2bccd');d.rectangle((100,80,740,555),fill='#eee5db');d.rectangle((120,100,720,535),fill='#667991')
  d.ellipse((480,142,578,240),fill='#e8e4cb');d.ellipse((454,119,552,217),fill='#667991')
  for x,y in [(168,160),(285,310),(410,220),(635,358),(590,470)]:d.ellipse((x,y,x+5,y+5),fill='#ebe7d1')
  d.line((420,100,420,535),fill='#eee5db',width=15);d.line((120,340,720,340),fill='#eee5db',width=15)
  d.rectangle((880,70,1510,665),fill='#aaa1b2')
  d.rectangle((980,100,1450,600),fill='#e3d6c8');d.rectangle((1030,156,1390,495),fill='#c7b0b1')
  d.polygon([(0,655),(1600,655),(1600,900),(0,900)],fill='#9c8e9f')
  d.polygon([(25,630),(835,630),(1050,850),(0,850)],fill='#d5bdae')
  d.rectangle((245,580,470,630),fill='#f1e5d4');d.polygon([(315,548),(360,519),(410,548),(360,597)],fill='#ddd1dc');d.ellipse((350,560,371,580),fill='#9586a4')
  d.rectangle((675,435,687,630),fill='#686878');d.polygon([(580,450),(770,450),(730,335),(620,335)],fill='#eed8b7')
 # Intentional understated fine border and textured paper strips.
 d.rectangle((18,18,1581,881),outline='#ffffff',width=2)
 im.save(out/('bg-'+scene+'.jpg'),quality=94)
