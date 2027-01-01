#!/usr/bin/env python3
"""Builds every HTML page from tools/site_content.py and tools/partials. Run from anywhere: python3 tools/build-site.py"""
import os, sys, html
from urllib.parse import urlencode
T = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(T); sys.path.insert(0, T); sys.dont_write_bytecode = True
from site_content import *
e = html.escape
part = lambda n, r="": open(f"{T}/partials/{n}.html").read().strip().replace("{r}", r)
ALT = {"hero":"Custom printed mailer box, coffee carton and skincare cartons on a yellow backdrop","wide":"Open mailer box stacked on a printed box, beside coffee and skincare cartons on a yellow backdrop","craft":"Stack of corrugated board with a CMYK color test printed on the top sheet",
 "mailer":"Open kraft mailer with a cyan printed interior","rigid":"Black rigid gift boxes with a gold foil emblem","food":"Coffee carton, bakery box and slide-out sleeve","beauty":"Skincare cartons with dropper bottles and a cream jar","retail":"Countertop display filled with snack cartons","insert":"Corrugated carrier protecting glass bottles",
 "mailer_b":"Jar and dropper bottle nested in an open mailer","rigid_b":"Close view of a gold foil emblem on a black lid","food_b":"Sleeve box sliding open on top of a bakery box","beauty_b":"Close view of a serum carton and bottles","retail_b":"Rows of snack cartons in a countertop display","insert_b":"Six-cell divided carton seen from above with five bottles in place",
 "aurora":"Two Aurora mailers, one open with a magenta interior","onyx":"Onyx gift box with three jars and its lid beside it","forge":"Forge coffee cartons with a slide-out sleeve box","lumen":"Lumen serum cartons in pink and coral with a dropper bottle","apex":"Two stacked Apex shoe boxes","reserve":"Reserve bottle carrier beside a tonic bottle",
 "aurora_b":"Two candles in an open Aurora mailer","aurora_c":"Closed Aurora mailer with colored rings","onyx_b":"Onyx lid with a gold foil emblem","onyx_c":"Three jars seated in a black foam insert","forge_b":"Forge coffee carton showing its side panel","forge_c":"Forge sleeve sliding off a red tray","lumen_b":"Open Lumen carton behind a serum bottle","lumen_c":"Lumen carton in pale pink","apex_b":"Apex shoe box lid with diagonal stripes","apex_c":"Side view of two stacked Apex boxes","reserve_b":"Carrier handle and divider","reserve_c":"Reserve carrier front seen from above"}
def img(n, r, sizes="(max-width:600px) 100vw, 50vw", eager=False, alt=None):
    w, h = {"hero":(1800,1350),"wide":(2400,1125)}.get(n,(1200,900)); p = f"{r}assets/renders/{n}"
    return f'<img src="{p}-{w}.webp" srcset="{p}-{w//2}.webp {w//2}w, {p}-{w}.webp {w}w" sizes="{sizes}" width="{w}" height="{h}" alt="{e(ALT[n] if alt is None else alt)}" {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">'

# ------------------------------------------------------------- dielines
def dieline(kind):
    """Flat patterns drawn from panel rectangles; shared edges become fold lines. Units: 10 cm."""
    P, holes = [], []; a = lambda x,y,w,h,l="": P.append((x,y,w,h,l))
    def cross(x,y,w,d,h,l): a(x+h,y+h,w,d,l); a(x+h,y,w,h); a(x+h,y+h+d,w,h); a(x,y+h,h,d); a(x+h+w,y+h,h,d)
    if kind=="mailer":
        W,D,H=2.4,1.7,.7; y=.5
        a(.1,0,W-.2,.5,"Tuck"); a(0,y,W,D,"Lid"); a(-.42,y+.15,.42,D-.3); a(W,y+.15,.42,D-.3); y+=D
        a(0,y,W,H,"Back"); a(-.55,y+.06,.55,H-.12); a(W,y+.06,.55,H-.12); y+=H
        a(0,y,W,D,"Base"); a(-H,y,H,D,"Side"); a(W,y,H,D,"Side"); y+=D; a(0,y,W,H,"Front"); a(0,y+H,W,H-.05,"Roll-in")
    elif kind=="tuck":
        W,D,H=1.2,.85,1.8; x=.22; a(0,.08,.22,H-.16)
        for i,(w,l) in enumerate([(W,"Front"),(D,"Side"),(W,"Back"),(D,"Side")]):
            a(x,0,w,H,l)
            if i%2: a(x+.05,-.5,w-.1,.5); a(x+.05,H,w-.1,.5)
            elif i==2: a(x,-D,w,D,"Top"); a(x+.06,-D-.3,w-.12,.3); a(x,H,w,D,"Base"); a(x+.06,H+D,w-.12,.3)
            x+=w
    elif kind=="rigid": cross(0,0,1.9,1.9,.4,"Lid"); cross(3.0,-.35,1.8,1.8,.8,"Base")
    elif kind=="sleeve":
        y=0
        for h,l in ((1.5,"Top"),(.6,"Side"),(1.5,"Base"),(.6,"Side")): a(0,y,2.3,h,l); y+=h
        a(.08,y,2.14,.22); cross(3.0,.75,2.2,1.4,.55,"Tray")
    elif kind=="carrier":
        W,D,H=1.5,.85,1.22; a(D,0,W,H,"Front"); a(0,0,D,H,"Side"); a(D+W,0,D,H,"Side"); a(D,H,W,D,"Base"); a(D,H+D,W,H,"Back")
        a(4.1,.2,W,2.5,"Divider"); holes.append((4.52,.5,.66,.4))
    elif kind=="display":
        W,D=2.5,1.5; a(0,0,W,1.0,"Header"); a(0,1,W,1.25,"Back"); a(0,2.25,W,D,"Base"); a(0,3.75,W,.46,"Front"); a(-.62,2.25,.62,D,"Side"); a(W,2.25,.62,D,"Side")
    elif kind=="shipper":
        W,D,H=2.0,1.4,1.2; x=.2; a(0,.05,.2,H-.1)
        for w,l in ((W,"Front"),(D,"Side"),(W,"Back"),(D,"Side")): a(x,0,w,H,l); a(x+.02,-.7,w-.04,.7); a(x+.02,H,w-.04,.7); x+=w
    k=100; m=14; x0=min(p[0] for p in P); y0=min(p[1] for p in P); x1=max(p[0]+p[2] for p in P); y1=max(p[1]+p[3] for p in P)
    f=lambda v:f"{v*k:.0f}"; o=[f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"/>' for x,y,w,h,_ in P]; folds=[]
    for i,(x,y,w,h,_) in enumerate(P):
        for X,Y,Wd,Hd,_ in P[i+1:]:
            for yy,YY in ((y,Y+Hd),(y+h,Y)):
                lo,hi=max(x,X),min(x+w,X+Wd)
                if abs(yy-YY)<.005 and hi-lo>.02: folds.append(f"M{f(lo)} {f(yy)}H{f(hi)}")
            for xx,XX in ((x,X+Wd),(x+w,X)):
                lo,hi=max(y,Y),min(y+h,Y+Hd)
                if abs(xx-XX)<.005 and hi-lo>.02: folds.append(f"M{f(xx)} {f(lo)}V{f(hi)}")
    d="".join(folds); hs="".join(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="18" class="hole"/>' for x,y,w,h in holes)
    tx="".join(f'<text x="{f(x+w/2)}" y="{(y+h/2)*k+7:.0f}">{l}</text>' for x,y,w,h,l in P if l)
    return f'<svg class="dieline" viewBox="{x0*k-m:.0f} {y0*k-m:.0f} {(x1-x0)*k+2*m:.0f} {(y1-y0)*k+2*m:.0f}" role="img" aria-label="Flat dieline drawing"><g class="cut">{"".join(o)}{hs}</g><path class="clear" d="{d}"/><path class="fold" d="{d}"/><g class="names">{tx}</g></svg>'
LEGEND = '<p class="legend"><span class="l-cut">Cut</span><span class="l-fold">Fold</span></p>'

# ------------------------------------------------------------- shell
NAV = [("products.html","Products"),("services.html","Services"),("work.html","Work"),("studio.html","Box Studio"),("about.html","About")]
UTIL = '<div class="utility"><div class="wrap utility-row"><span>Packaging that performs, built around your brand</span><span>Free shipping on qualifying orders</span></div></div>'
def page(path, title, desc, body, active=None, cta=True, cls=""):
    r = "../"*path.count("/")
    nav = "".join(f'<a href="{r}{h}"{" aria-current=page" if h==active else ""}>{n}</a>' for h,n in NAV)
    band = f'<section class="cta"><div class="wrap"><h2>Tell us what goes in the box</h2><div><p>Send your sizes and quantity. We reply with a detailed quote within 24 hours.</p><a class="btn dark" href="{r}contact.html">Get a quote</a></div></div></section>' if cta else ""
    logo = f'<img src="{r}assets/mh-logo-trim.png" width="426" height="344" alt="MH Inovation">'
    links = lambda L: "".join(f'<a href="{r}{h}">{e(n)}</a>' for h,n in L)
    out = f'''<!doctype html>
<html lang="en" data-root="{r}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#ffffff">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website">
<link rel="icon" type="image/png" href="{r}assets/mh-logo-icon.png"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600;700&family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{r}styles.css"><script defer src="{r}app.js"></script>
</head>
<body{f' class="{cls}"' if cls else ""}><a class="skip" href="#top">Skip to content</a><div class="topline"></div>{UTIL}
<header class="header"><div class="wrap nav"><a href="{r}index.html" class="brand" aria-label="MH Inovation home">{logo}</a><nav class="navlinks" id="navlinks" aria-label="Main navigation">{nav}</nav><a class="btn small" href="{r}contact.html">Get a quote</a><button class="menu-toggle" aria-label="Open menu" aria-expanded="false" aria-controls="navlinks"><i></i><i></i></button></div></header>
<main id="top">
{body}
{band}</main>
<footer class="footer"><div class="wrap"><div class="footer-top"><div class="footer-brand"><a href="{r}index.html" class="brand" aria-label="MH Inovation home">{logo}</a><p>Custom packaging engineered for your brand, your product, and the moment it arrives.</p><small>Mon–Fri, 8:00 AM–5:00 PM MST<br><a href="tel:{TEL}">{PHONE}</a><br><a href="mailto:{EMAIL}">{EMAIL}</a><br>Commerce City, Colorado, USA</small></div><div><h2>Products</h2><div class="footer-links">{links([(f"products/{p['slug']}.html",p['short']) for p in PRODUCTS])}</div></div><div><h2>Company</h2><div class="footer-links">{links([("services.html","Services"),("work.html","Work"),("studio.html","Box Studio"),("about.html","About"),("faq.html","FAQ"),("contact.html","Contact")])}</div></div><div><h2>Packaging tips &amp; offers</h2><p>Get product updates, box design tips, and special offers in your inbox.</p><form class="newsletter" id="newsletterForm"><label class="sr-only" for="newsletterEmail">Your email address</label><input id="newsletterEmail" type="email" placeholder="you@company.com" autocomplete="email" required><button type="submit">Subscribe</button></form></div></div><div class="footer-bottom"><span>© <span id="year">2027</span> MH Inovation. All rights reserved.</span><a href="{r}privacy.html">Privacy</a></div></div></footer><div class="toast" role="status" aria-live="polite"></div>
</body></html>
'''
    open(os.path.join(ROOT, path), "w").write(out); PAGES.append(path)
PAGES = []
def head(title, text, cls="", extra=""): return f'<section class="page-head {cls}"><div class="wrap"><h1>{title}</h1><div><p>{text}</p>{extra}</div></div></section>'
def crumbs(r, href, name, here): return f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{r}{href}">{name}</a><span aria-hidden="true">/</span><span aria-current="page">{e(here)}</span></nav>'
def specs(L): return '<dl class="specs">'+"".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a,b in L)+"</dl>"
def pcard(p, r): return f'<a class="category-card" href="{r}products/{p["slug"]}.html"><div class="category-image">{img(p["img"],r,"(max-width:600px) 100vw, (max-width:900px) 50vw, 33vw")}</div><div class="category-meta"><h3>{e(p["name"])}</h3><small>{p["tag"]}</small></div><p>{e(p["line"])}</p></a>'
def wcard(p, r, sizes="(max-width:600px) 100vw, 50vw"): return f'<a class="showcase-card" href="{r}work/{p["slug"]}.html" data-category="{p["cat"]}"><div class="shot">{img(p["key"],r,sizes)}</div><div class="showcase-meta"><h3>{e(p["name"])}</h3><small>{e(p["type"])}</small></div><p>{e(p["line"])}</p></a>'
def canvas(style, label): return f'<div class="preview" data-style="{style}"><img class="preview-fallback" alt="" hidden><canvas id="boxCanvas" tabindex="0" role="img" aria-label="Interactive 3D box preview. Drag or use the arrow keys to rotate."></canvas><p class="preview-status" role="status">Loading 3D preview</p><div class="preview-bar"><span id="finishSummary">{label}</span><button type="button" id="toggleOpen" aria-pressed="true">Close box</button></div></div>'
SW = [("#c8a574","Kraft"),("#00a3da","Cyan"),("#e5007d","Magenta"),("#ffc61e","Yellow"),("#171717","Key black")]
def mini(r, style, title, text, cls=""):
    sw = "".join(f'<button type="button" class="swatch{" active" if n=="Cyan" else ""}" data-color="{c}" style="--sw:{c}" aria-label="{n}" title="{n}" aria-pressed="{str(n=="Cyan").lower()}"></button>' for c,n in SW)
    return f'<section class="mini {cls}"><div class="mini-copy"><h2>{title}</h2><p>{text}</p><div class="config-control"><span class="label" id="lColor">Color</span><div class="swatches" role="group" aria-labelledby="lColor">{sw}</div></div><div class="config-control"><label class="label" for="brandText">Name on the box</label><input id="brandText" type="text" maxlength="14" value="Your brand" autocomplete="off"></div><a class="btn" id="openStudio" href="{r}studio.html">Open the full studio</a></div>{canvas(style,"")}</section>'

# ------------------------------------------------------------- pages
proj = {p["key"]:p for p in PROJECTS}; prod = {p["slug"]:p for p in PRODUCTS}
feat = lambda k, cls="", r="": f'<a class="feature {cls}" href="{r}work/{proj[k]["slug"]}.html" style="--bg:{proj[k]["color"]}">{img(k,r,"(max-width:900px) 100vw, 66vw" if cls else "(max-width:600px) 100vw, 50vw")}<div><h3>{e(proj[k]["name"])}</h3><p>{e(proj[k]["line"])}</p></div></a>'
page("index.html","MH Inovation | Custom packaging, made to perform","Custom mailers, rigid boxes, cartons and displays, designed, printed and finished under one roof in Commerce City, Colorado.",part("home"),cta=False,cls="home")

page("products.html","Custom boxes by type | MH Inovation","Mailers, rigid boxes, food cartons, cosmetic boxes, retail displays and protective carriers.",
 head("Products","Six formats cover most of what people send us. Start with the closest one and we will adjust the size, board and finish to fit.","yellow")+f'<section class="block"><div class="wrap"><div class="category-grid">{"".join(pcard(p,"") for p in PRODUCTS)}</div></div></section>'
 +'<section class="block tint"><div class="wrap"><h2>Which box do I need?</h2><div class="table-scroll"><table><thead><tr><th>Format</th><th>Made from</th><th>A good fit for</th></tr></thead><tbody>'+"".join(f'<tr><th scope="row"><a href="products/{p["slug"]}.html">{e(p["short"])}</a></th><td>{e(next((v for k,v in p["opts"] if k in("Board","Wrap")),""))}</td><td>{e("; ".join(p["best"][:2]))}</td></tr>' for p in PRODUCTS)+'</tbody></table></div></div></section>',"products.html")
for i,p in enumerate(PRODUCTS):
    r="../"; rel="".join(wcard(proj[k],r) for k in p["work"]); others="".join(f'<a href="{o["slug"]}.html">{e(o["name"])}</a>' for o in PRODUCTS if o is not p)
    th = {"mailer":("Turn it around","Change the color, add your name and see how the mailer opens."),"rigid":("Lift the lid","Change the color, add your name and see how the two parts fit."),"retail":("See it as a tuck carton","Change the color, add your name and open the top."),"sleeve":("Slide it open","Change the color, add your name and slide out the tray.")}.get(p["style"])
    page(f"products/{p['slug']}.html",f"{p['name']} | MH Inovation",p["line"],f'''<section class="split-head{" on-dark" if p.get("dark") else ""}" style="--bg:{p["color"]}"><div class="split-copy">{crumbs(r,"products.html","Products",p["short"])}<h1>{e(p["name"])}</h1><p>{e(p["line"])}</p><a class="btn dark" href="../contact.html?style={urlencode({"s":p["name"]})[2:]}">Get a quote</a></div>{img(p["img"],r,"(max-width:900px) 100vw, 58vw",True)}</section>
<section class="block"><div class="wrap two"><div class="prose"><p class="lead">{e(p["body"])}</p><h2 class="sub">Good for</h2><ul class="ticks">{"".join(f"<li>{e(b)}</li>" for b in p["best"])}</ul></div><div><h2 class="sub">Options</h2>{specs(p["opts"])}</div></div></section>
{mini(r,p["style"],*th) if th else ""}
<section class="block"><div class="wrap two mid"><figure>{img(p["img"]+"_b",r)}</figure><div><h2>How it folds</h2><p class="soft">Every box starts as a flat sheet. This is the typical pattern for this format; yours is drawn to your product's measurements.</p>{dieline(p["dieline"])}{LEGEND}</div></div></section>
<section class="block tint"><div class="wrap"><h2>{"Project" if len(p["work"])==1 else "Projects"} using this format</h2><div class="top {"features" if len(p["work"])==1 else "showcase-grid"}">{feat(p["work"][0],"big",r) if len(p["work"])==1 else rel}</div></div></section>
<nav class="others" aria-label="Other products"><div class="wrap"><h2 class="sub">Other formats</h2>{others}</div></nav>''',"products.html")

def svc(s,i):
    media = f'<div class="svc-dieline">{dieline("mailer")}{LEGEND}</div>' if s["img"]=="dieline" else img(s["img"],"")
    return f'<section class="svc" id="{s["id"]}"><div class="svc-media">{media}</div><div class="svc-copy"><h2>{e(s["name"])}</h2><p>{e(s["text"])}</p><ul class="ticks">{"".join(f"<li>{e(x)}</li>" for x in s["pts"])}</ul></div></section>'
page("services.html","Packaging services | MH Inovation","Structural design, printing, corrugated, rigid boxes, finishing and shipping from one facility.",
 head("Services","Design, print, finish and ship from the same building. One team, one schedule, and nobody to chase in between.","cyan",'<nav class="jump" aria-label="Services on this page">'+"".join(f'<a href="#{s["id"]}">{e(s["name"])}</a>' for s in SERVICES)+'</nav>')
 +'<div class="wrap svcs">'+"".join(svc(s,i) for i,s in enumerate(SERVICES))+f'</div><section class="block tint process"><div class="wrap"><h2>From idea to doorstep in four steps</h2>{part("steps")}</div></section>',"services.html")

page("work.html","Our work | MH Inovation","Six custom packaging projects, from corrugated mailers to foil-stamped gift boxes.",
 head("Work","Packaging directions built for products people notice, remember and come back for.","magenta")+'<section class="block"><div class="wrap"><div class="filter-row" role="group" aria-label="Filter projects">'+"".join(f'<button class="filter{" active" if k=="all" else ""}" data-filter="{k}" aria-pressed="{str(k=="all").lower()}">{n}</button>' for k,n in [("all","All"),("mailer","Mailers"),("rigid","Rigid"),("food","Food"),("beauty","Cosmetic"),("retail","Retail")])+f'</div><div class="showcase-grid">{"".join(wcard(p,"") for p in PROJECTS)}</div></div></section>',"work.html")
for i,p in enumerate(PROJECTS):
    r="../"; n=PROJECTS[(i+1)%len(PROJECTS)]; k=p["key"]; pr=prod[p["product"]]
    page(f"work/{p['slug']}.html",f"{p['name']} for {p['client']} | MH Inovation",p["line"],f'''<section class="split-head" style="--bg:{p["color"]}"><div class="split-copy">{crumbs(r,"work.html","Work",p["name"])}<h1>{e(p["name"])}</h1><p>{e(p["line"])}</p></div>{img(k,r,"(max-width:900px) 100vw, 58vw",True)}</section>
<section class="block"><div class="wrap two"><div class="prose"><h2>The brief</h2><p class="lead">{e(p["brief"])}</p><h2>What we made</h2><ul class="made">{"".join(f"<li>{e(m)}</li>" for m in p["made"])}</ul></div><aside><h2 class="sub">Project details</h2>{specs([("Client",p["client"]),("Type",p["type"])]+p["spec"]+[("Minimum order",p["moq"])])}<a class="btn" href="../contact.html?{e(urlencode({"style":p["type"],"like":p["name"]}))}">Request something similar</a></aside></div></section>
<section class="gallery"><figure>{img(k+"_b",r)}<figcaption>{e(p["caps"][0])}</figcaption></figure><figure>{img(k+"_c",r)}<figcaption>{e(p["caps"][1])}</figcaption></figure></section>
<section class="block tint"><div class="wrap two mid dl"><div><h2>Flat, before folding</h2><p class="soft">A simplified version of the dieline. Solid lines are cut, dashed lines are folded.</p>{LEGEND}<p class="links"><a class="text-link" href="../products/{pr["slug"]}.html">About {e(pr["short"].lower())}</a><a class="text-link" href="../studio.html?{e(urlencode(p["studio"]))}">Try this style in 3D</a></p></div>{dieline(p["dieline"])}</div></section>
<a class="next" href="{n["slug"]}.html" style="--bg:{n["color"]}"><div class="wrap"><div><span>Next project</span><h2>{e(n["name"])}</h2></div>{img(n["key"],r,"(max-width:600px) 60vw, 34vw",alt="")}</div></a>''',"work.html",cta=False)

page("studio.html","Box Studio: design your box in 3D | MH Inovation","Choose a structure, color and finish, add your name and turn your box in 3D.",
 f'<section class="configure"><div class="wrap"><div class="section-head"><h1>Box Studio</h1><p>Pick a structure, color and finish, add your name, then drag to turn the box and open it up.</p></div><div class="configure-grid">{canvas("mailer","Mailer Box, Matte Lamination")}\n{part("config-controls").replace("#quote","contact.html")}</div></div></section>',"studio.html",cta=False)

page("about.html","About our facility | MH Inovation","A 50,000 sq ft packaging facility in Commerce City, Colorado with printing, finishing, die cutting and testing in one place.",
 head("About","We make boxes in a 50,000 sq ft facility in Commerce City, Colorado, where presses, finishing, die cutting and a testing lab share one floor.","black")+f'<section class="facilities"><div class="wrap">{part("facility")}</div></section><section class="block"><div class="wrap"><div class="section-head"><h2>What we care about</h2></div><div class="values"><div><h3>Color you can trust</h3><p>Every color is measured, so the box you approve is the box that arrives, including on a reorder.</p></div><div><h3>Strength before looks</h3><p>Every carton is pressure-tested. A beautiful box that fails in transit is not a good box.</p></div><div><h3>Better materials</h3><p>We offer recycled and responsibly sourced board, and soy-based inks for food packaging.</p></div></div></div></section>',"about.html")

more = "".join(f'<div class="faq-item"><button class="faq-q" aria-expanded="false"><span>{e(q)}</span><span class="plus" aria-hidden="true"></span></button><div class="faq-answer">{e(a)}</div></div>' for q,a in MORE_FAQ)
fl = part("faq-list"); fl = fl[:fl.rindex("</div>")]+more+"</div>"
page("faq.html","Questions, answered | MH Inovation","Minimum orders, timing, artwork files, samples and materials for custom packaging.",
 head("Questions, answered","Minimum orders, timing, artwork and samples.","yellow")+f'<section class="block faq"><div class="wrap faq-grid"><div class="faq-help"><h2 class="sub">Still have questions?</h2><p>Talk directly to a packaging specialist. No obligation.</p><a href="tel:{TEL}">{PHONE}</a><br><a href="mailto:{EMAIL}">{EMAIL}</a></div>{fl}</div></section>',"faq.html")

page("contact.html","Get a quote | MH Inovation","Tell us about your product and get a detailed custom packaging quote within 24 hours.",
 f'''<section class="quote"><div class="wrap quote-inner"><div class="quote-intro"><h1>Let's build your box</h1><p>Tell us about your product and we will match it with a format, finish and itemized quote within 24 hours. A 3D mockup is included.</p><dl class="reach"><div><dt>Call</dt><dd><a href="tel:{TEL}">{PHONE}</a></dd></div><div><dt>Email</dt><dd><a href="mailto:{EMAIL}">{EMAIL}</a></dd></div><div><dt>Hours</dt><dd>Mon–Fri, 8:00 AM–5:00 PM MST</dd></div><div><dt>Visit</dt><dd>Commerce City, Colorado, USA</dd></div></dl></div>{part("quote-form")}</div></section>
<section class="block"><div class="wrap"><div class="section-head"><h2>Helpful to include</h2></div><div class="values"><div><h3>Size</h3><p>Length, width and height of your product, or a link to it.</p></div><div><h3>Quantity</h3><p>How many boxes you need now, and roughly how often you reorder.</p></div><div><h3>Timing</h3><p>The date the boxes need to be in your hands, if there is one.</p></div></div></div></section>''',cta=False)

page("privacy.html","Privacy | MH Inovation","What this website does with your information.",
 head("Privacy","What this website does, and does not do, with your information.")+f'''<section class="block"><div class="wrap prose narrow"><h2>Forms</h2><p>The quote and newsletter forms on this site open your own email app with a message ready to send. Nothing is sent until you press send, and the website itself does not store what you type.</p><h2>Emails you send us</h2><p>When you email us, we receive your address and whatever you include in the message, and use it to reply to your request.</p><h2>Box Studio</h2><p>The name and options you choose stay in your browser. If you move to another page with your design, those choices are carried in the page address.</p><h2>Cookies and outside services</h2><p>This site sets no cookies of its own and uses no analytics. Fonts are loaded from Google Fonts and the 3D viewer library from cdnjs, so those services receive your IP address when a page loads.</p><h2>Questions</h2><p>Email <a class="inline" href="mailto:{EMAIL}">{EMAIL}</a>.</p></div></section>''',cta=False)
page("404.html","Page not found | MH Inovation","This page could not be found.",head("This box is empty","The page you were looking for has moved or never existed.","yellow",'<p><a class="btn dark" href="index.html">Go to the home page</a></p>'),cta=False)
print(len(PAGES),"pages built")
