#!/usr/bin/env python3
"""Import public Squarespace content. Requires curl, Pillow, lxml and PyYAML."""
import hashlib,json,re,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit,unquote,urljoin
from lxml import html
from PIL import Image,ImageOps
import yaml
ROOT=Path(__file__).resolve().parents[1]; ARCH=ROOT/'archive'; BASE='https://www.laurenemerson.studio'
PAGES={'home':'/','photography':'/home/photography','lighting':'/home/lighting','mosaics':'/home/mosaics','about-1':'/about-1','home-alias':'/home'}
def download(url,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists(): subprocess.run(['curl','-fsSL','--retry','2','--max-time','100',url,'-o',str(dest)],check=True)
def page(p):
    k,v=p; download(BASE+v,ARCH/(k+'.html'))
with ThreadPoolExecutor(max_workers=6) as ex: list(ex.map(page,PAGES.items()))
download(BASE+'/sitemap.xml',ARCH/'sitemap.xml')
docs={k:html.parse(str(ARCH/(k+'.html'))) for k in PAGES}
def source(doc,xpath):
    seen=set();ret=[]
    for i in doc.xpath(xpath):
        u=urljoin(BASE,(i.get('data-src') or i.get('src') or '').split('?')[0])
        if 'images.squarespace-cdn.com/' in u and u not in seen:
            seen.add(u);ret.append((u,i.get('alt') or ''))
    return ret
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def text(n): return [' '.join(x.text_content().split()) for x in docs[n].xpath('//main//*[contains(concat(" ",normalize-space(@class)," ")," sqs-html-content ")]')]
records={}
def queue(u,alt,p):
    if u not in records: records[u]={'url':u,'original_alt':alt,'public':p}
    return records[u]['public']
u,a=source(docs['home'],'//img')[0];logo=queue(u,a,'/images/branding/logo.png')
covers={}
for u,a in source(docs['home'],'//main//img'):
    k={'photography':'photography','luminaires':'lighting','mosaics':'mosaics'}[a.lower()];covers[k]=queue(u,a,f'/images/covers/{k}.webp')
cols=[]
for order,n in enumerate(['photography','lighting','mosaics'],1):
    gallery=[]
    for j,(u,a) in enumerate(source(docs[n],'//main//img'),1):
        filename=unquote(urlsplit(u).path.rsplit('/',1)[-1])
        p=queue(u,a,f'/images/{n}/{j:02d}-{slug(Path(filename).stem)}.webp')
        gallery.append({'image':p,'alt':{'photography':'Photograph from the East Kham gallery','lighting':'Luminaire artwork','mosaics':'Mosaic artwork'}[n]+f' {j}','caption':''})
    title={'photography':'Photography','lighting':'Luminaires','mosaics':'Mosaics'}[n]
    cols.append({'title':title,'slug':n,'order':order,'cover':covers[n],'coverAlt':title,'description':text(n)[-1],'gallery':gallery})
u,a=source(docs['about-1'],'//main//img')[0]; about_img=queue(u,a,'/images/about/story.webp')
def transfer(d):
    u=d['url'];asset=urlsplit(u).path.split('/')[-2];stem=unquote(urlsplit(u).path.rsplit('/',1)[-1])
    orig=ARCH/'originals'/(asset+'-'+re.sub(r'[^A-Za-z0-9._-]','_',stem));download(u,orig)
    dest=ROOT/'public'/d['public'].lstrip('/'); dest.parent.mkdir(parents=True,exist_ok=True)
    with Image.open(orig) as im:
        im=ImageOps.exif_transpose(im);d['original_size']=[im.width,im.height];d['original_sha256']=hashlib.sha256(orig.read_bytes()).hexdigest()
        im.thumbnail((1100,1100) if dest.suffix=='.png' else (2200,2200),Image.Resampling.LANCZOS)
        if dest.suffix=='.png':im.save(dest,optimize=True)
        else:im.convert('RGBA' if 'A' in im.getbands() else 'RGB').save(dest,'WEBP',quality=88,method=6)
        d['web_size']=[im.width,im.height]
    d['original_file']=str(orig.relative_to(ROOT));d['original_bytes']=orig.stat().st_size;d['web_bytes']=dest.stat().st_size
    print('Imported',d['public'],flush=True)
with ThreadPoolExecutor(max_workers=6) as ex: list(ex.map(transfer,records.values()))
(ARCH/'manifest.json').write_text(json.dumps(list(records.values()),indent=2))
styles=sorted(set(urljoin(BASE,e.get('href')) for d in docs.values() for e in d.xpath('//link[@rel="stylesheet"][@href]')))
scripts=sorted(set(urljoin(BASE,e.get('src')) for d in docs.values() for e in d.xpath('//script[@src]')))
(ARCH/'source-urls.json').write_text(json.dumps({'pages':{k:BASE+p for k,p in PAGES.items()},'stylesheets':styles,'scripts':scripts},indent=2))
def css(u):
    p=ARCH/'styles'/(hashlib.sha256(u.encode()).hexdigest()[:10]+'-'+urlsplit(u).path.rsplit('/',1)[-1])
    try:download(u,p)
    except subprocess.CalledProcessError:print('Stylesheet unavailable:',u,flush=True)
with ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(css,styles))
def put(p,v):p.write_text(yaml.safe_dump(v,sort_keys=False,allow_unicode=True,width=120))
for c in cols:put(ROOT/'content'/'collections'/(c['slug']+'.yml'),c)
a=text('about-1');put(ROOT/'content'/'about.yml',{'title':a[0],'description':a[-1],'image':about_img,'imageAlt':'Studio image','showInNavigation':False})
put(ROOT/'content'/'settings.yml',{'title':'Lauren Emerson','footerText':'lauren emerson.studio','logo':logo,'heroTitle':'Selected work','heroImage':cols[0]['gallery'][0]['image'],'heroAlt':'Panoramic photograph from East Kham, Tibet','instagram':'https://instagram.com/laurenemerson.studio','contactEmail':'','newsletterUrl':'','newsletterLabel':'Get Mail!','cmsUrl':''})
