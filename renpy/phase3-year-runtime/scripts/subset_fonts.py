"""Reproduce Korean font extraction/subsetting from a licensed Noto CJK install.
Run explicitly with the local source font directory; requires fontTools.
Never downloads fonts or changes the source installation.
"""
from pathlib import Path
from fontTools.ttLib import TTCollection
from fontTools import subset
import argparse
p=argparse.ArgumentParser();p.add_argument('source',type=Path);a=p.parse_args()
out=Path(__file__).resolve().parents[1]/'game/fonts'
ranges=[(0,0xff),(0x1100,0x11ff),(0x2000,0x206f),(0x2190,0x21ff),(0x3000,0x303f),(0x3130,0x318f),(0xac00,0xd7af),(0xff00,0xffef)]
for family in ['Sans','Serif']:
 font=TTCollection(str(a.source/f'Noto{family}CJK-Regular.ttc')).fonts[1]
 options=subset.Options();options.name_IDs=['*'];options.name_legacy=True;options.name_languages=['*']
 tool=subset.Subsetter(options);tool.populate(unicodes=[n for start,end in ranges for n in range(start,end+1)]);tool.subset(font)
 subset.save_font(font,str(out/f'Noto{family}CJKkr-Regular.otf'),options)
