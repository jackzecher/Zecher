"""label.py IN OUT 'text|text|text': the same picture with plain labels, sides 900 wide."""
import sys
from PIL import Image,ImageDraw,ImageFont
im=Image.open(sys.argv[1]).convert('RGB');w=[q for q in sys.argv[3].split('|')];n=len(w);pw=(im.width-10*(n-1))//n;top=24;f=None
for p in('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'):
    try:f=ImageFont.truetype(p,30);break
    except OSError:pass
if f is None:f=ImageFont.load_default(30)
body=im.crop((0,top,im.width,im.height));o=Image.new('RGB',(im.width,body.height+56),'white');o.paste(body,(0,56));d=ImageDraw.Draw(o)
for i,t in enumerate(w):d.text((i*(pw+10)+6,10),t,fill=(30,30,30),font=f)
o.save(sys.argv[2])
