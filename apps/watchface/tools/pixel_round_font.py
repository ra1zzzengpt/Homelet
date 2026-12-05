#!/usr/bin/env python3
"""Build static rounded numeric glyphs from open Google Sans Flex (fonttools)."""
from pathlib import Path
import hashlib
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset

ROOT=Path(__file__).resolve().parents[1]
source=Path(sys.argv[1])
if hashlib.sha256(source.read_bytes()).hexdigest() != '4bab8b64b2db6e648359da5bb8c4efed2056465acba7f10e1d0ec6416bc19a82':
    raise ValueError('Use the Google Sans Flex source recorded in FONT-LICENSE.md')
font=TTFont(source)
settings={'wght':650,'wdth':90,'opsz':144,'ROND':100,'GRAD':0,'slnt':0}
axes={a.axisTag:max(a.minValue,min(a.maxValue,settings.get(a.axisTag,a.defaultValue))) for a in font['fvar'].axes}
font=instantiateVariableFont(font,axes,inplace=True)
options=subset.Options();options.layout_features=['tnum'];options.hinting=False
sub=subset.Subsetter(options=options);sub.populate(text='0123456789 ');sub.subset(font)
# Give the numeric subset tight vertical metrics so WFF centers the two rows.
glyphs=font.getGlyphSet();bounds=[]
from fontTools.pens.boundsPen import BoundsPen
for name in glyphs.keys():
 p=BoundsPen(glyphs);glyphs[name].draw(p)
 if p.bounds:bounds.append(p.bounds)
top=round(max(b[3] for b in bounds));bottom=round(min(b[1] for b in bounds));pad=round(font['head'].unitsPerEm*.025)
font['hhea'].ascent=top+pad;font['hhea'].descent=bottom-pad;font['hhea'].lineGap=0
os2=font['OS/2'];os2.sTypoAscender=top+pad;os2.sTypoDescender=bottom-pad;os2.sTypoLineGap=0;os2.usWinAscent=top+pad;os2.usWinDescent=-bottom+pad;os2.fsSelection|=1<<7
for nameid,value in {1:'Homelet Round',2:'Regular',3:'HomeletRound-1.0',4:'Homelet Round',6:'HomeletRound',16:'Homelet Round',17:'Regular'}.items():
 font['name'].removeNames(nameID=nameid);font['name'].setName(value,nameid,3,1,0x409)
font.recalcTimestamp=False
font.save(ROOT/'pixel/src/main/res/font/homelet_round.ttf')
print('Source SHA256:',hashlib.sha256(source.read_bytes()).hexdigest())
print('Axes:',axes)
