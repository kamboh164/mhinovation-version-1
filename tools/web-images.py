import sys,glob,os
from PIL import Image
# usage: web.py <png dirs...>  later dirs win
src={}
for d in sys.argv[1:]:
    for f in glob.glob(d+'/*.png'): src[os.path.basename(f)[:-4]]=f
for n,f in src.items():
    im=Image.open(f).convert('RGB'); W,H={'hero':(1800,1350),'wide':(2400,1125)}.get(n,(1200,900))
    for k in (1,2): im.resize((W//k,H//k),Image.LANCZOS).save(f'assets/renders/{n}-{W//k}.webp',quality=86,method=6)
im=Image.open('assets/facility-production.png').convert('RGB'); im.save('assets/renders/facility-1280.webp',quality=86,method=6)
l=Image.open('assets/mh-innovation-logo.png').convert('RGB'); l.crop((36,74,462,418)).save('assets/mh-logo-trim.png',optimize=True)
i=l.crop((36,74,300,418)); i=l.crop((40,76,420,414)); q=Image.new('RGB',(380,380),'white'); q.paste(i,(0,21)); q.resize((64,64),Image.LANCZOS).save('assets/mh-logo-icon.png',optimize=True)
