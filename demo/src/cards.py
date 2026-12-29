import json
from PIL import Image
d=json.load(open('take2/phone/index.json')); t0=d['list'][0][1]; out=[]
for f,t in d['list']:
    im=Image.open(f'take2/phone/{f}').convert('RGB'); s=im.width/500; H=im.height/s
    # card = pure white run on the column just inside the card edge
    px=lambda x,y:im.getpixel((int(x*s),int(y*s)))
    runs=[];on=None
    y=72
    while y<H-1:
        w=min(px(30,y))>=254
        if w and on is None: on=y
        if not w and on is not None:
            if y-on>60: runs.append([on,y])
            on=None
        y+=1
    if on is not None and H-on>60: runs.append([on,int(H)])
    # note box inside the first card
    note=None
    if runs:
        for y in range(runs[0][0]+250,runs[0][1]):
            c=px(56,y)
            if max(c)<246 and min(c)>215: note=y;break
    out.append({'f':f,'t':round(t-t0,3),'cards':runs,'note':note})
json.dump(out,open('take2/phone/cards.json','w'))
last=None
for o in out:
    k=(str(o['cards']),o['note'])
    if k!=last: print(o['t'],o['cards'],o['note']); last=k
