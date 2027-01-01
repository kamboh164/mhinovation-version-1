"""Checks that every local link, image and #anchor in the built pages exists."""
import os,re,glob,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad=0; n=0; ids={}
def idset(f): return ids.setdefault(f,set(re.findall(r'\bid="([^"]+)"',open(f).read())))
for f in [*glob.glob(R+'/*.html'),*glob.glob(R+'/products/*.html'),*glob.glob(R+'/work/*.html')]:
    s=open(f).read(); refs=re.findall(r'(?:href|src)="([^"]+)"',s)+[u.split()[0] for m in re.findall(r'srcset="([^"]+)"',s) for u in m.split(',')]
    if len(re.findall(r'<h1',s))!=1: print('h1 count',f); bad+=1
    for u in refs:
        u=html.unescape(u)
        if re.match(r'https?:|mailto:|tel:',u): continue
        n+=1; path,_,frag=u.partition('#'); path=path.split('?')[0]; t=os.path.normpath(os.path.join(os.path.dirname(f),path)) if path else f
        if not os.path.exists(t) or (frag and t.endswith('.html') and frag not in idset(t)): print('missing',os.path.relpath(f,R),u); bad+=1
print(n,'references checked,',bad,'problems')
