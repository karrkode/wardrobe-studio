"""Best-effort retrieval of photos from exact retailer product pages."""
import hashlib, io, json, re, warnings
from pathlib import Path
from urllib.parse import urljoin, urlparse
from PIL import Image, ImageOps, ImageDraw, ImageChops

MAX_BYTES = 15_000_000
Image.MAX_IMAGE_PIXELS = 25_000_000

def products(x):
    if isinstance(x, list):
        for y in x: yield from products(y)
    elif isinstance(x, dict):
        kind = x.get('@type', [])
        if kind == 'Product' or isinstance(kind, list) and 'Product' in kind: yield x
        for y in x.values():
            if isinstance(y, (list, dict)): yield from products(y)

def words(s):
    return set(re.findall(r'[a-z0-9]+', str(s).lower()))

def candidates(parser, page, product):
    """Require name and color evidence; do not use unrelated gallery/OG images."""
    found = []
    for raw in parser.scripts:
        try: found.extend(products(json.loads(raw)))
        except (ValueError, TypeError): continue
    expected = words(product.get('name')) - {'the','in','with','and','a'}
    colors = words(product.get('color')) - {'and','washed','optic','new','steel'}
    for obj in found:
        name = words(obj.get('name'))
        evidence = words(' '.join(str(obj.get(k,'')) for k in ('name','color','url','sku'))) | words(urlparse(page).path)
        if not expected or len(expected & name)/len(expected) < .6: continue
        if colors and not colors <= evidence: continue
        images = obj.get('image', [])
        if not isinstance(images,list): images=[images]
        for im in images:
            if isinstance(im,dict): im=im.get('contentUrl') or im.get('url')
            if isinstance(im,str): yield urljoin(page, im)

def flatlay(image):
    """Conservative edge-connected near-white removal, not AI segmentation."""
    im=ImageOps.exif_transpose(image).convert('RGBA'); im.thumbnail((1000,1000))
    rgb=im.convert('RGB'); w,h=im.size
    # Flood only contiguous near-white areas from image boundaries.
    mask=Image.new('L',im.size); mask.putdata([255 if min(p)>=240 and max(p)-min(p)<=18 else 0 for p in rgb.getdata()])
    for x,y in [(x,0) for x in range(w)]+[(x,h-1) for x in range(w)]+[(0,y) for y in range(h)]+[(w-1,y) for y in range(h)]:
        if mask.getpixel((x,y))==255: ImageDraw.floodfill(mask,(x,y),128)
    removed=mask.point(lambda v:255 if v==128 else 0)
    # Avoid erasing mostly white garments or photos with no separable background.
    coverage=removed.histogram()[255]/(w*h)
    if .03 < coverage < .72: im.putalpha(ImageChops.multiply(im.getchannel('A'),ImageChops.invert(removed)))
    bbox=im.getbbox()
    if bbox: im=im.crop(bbox)
    im.thumbnail((880,880)); canvas=Image.new('RGBA',(1000,1000),(0,0,0,0)); canvas.alpha_composite(im,((1000-im.width)//2,(1000-im.height)//2)); return canvas

def store(data, url, directory):
    if not data or len(data)>MAX_BYTES: raise ValueError('Image size exceeds limit')
    with warnings.catch_warnings():
        warnings.simplefilter('error',Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ('JPEG','PNG','WEBP'): raise ValueError('Unsupported image format')
            im.load()
            if min(im.size)<160: raise ValueError('Image too small')
            ext={'JPEG':'jpg','PNG':'png','WEBP':'webp'}[im.format]
            key=hashlib.sha256(data).hexdigest(); directory.mkdir(parents=True,exist_ok=True)
            original=directory/(key+'.'+ext); flat=directory/(key+'-flat.png')
            if not original.exists(): original.write_bytes(data)
            if not flat.exists(): flatlay(im).save(flat)
    return {'original':'/photos/'+original.name,'flat':'/photos/'+flat.name,'source':url}

def retrieve(product, directory, fetch, parser_factory, browser=None, log=lambda *a:None):
    if not product.get('url') or product.get('category')=='Pants': return []
    urls=[]; page=product['url']
    for mode in ('http','browser'):
        if mode=='browser' and (not browser or urls): break
        try:
            body,final=(fetch(page,2_000_000) if mode=='http' else browser(page))
            # Reject cross-product redirects (query changes can be variant changes).
            a,b=urlparse(page),urlparse(final)
            if a.path.rstrip('/')!=b.path.rstrip('/') or (a.query and a.query!=b.query): raise ValueError('Product redirected to a different page or variant')
            parser=parser_factory(); parser.feed(body.decode('utf-8','replace') if isinstance(body,bytes) else body)
            urls.extend(candidates(parser,final,product))
        except Exception as e: log('photo page',type(e).__name__)
    results=[]; seen=set()
    for u in dict.fromkeys(urls):
        if len(results)>=5: break
        try:
            data,_=fetch(u,MAX_BYTES); photo=store(data,u,directory)
            if photo['original'] not in seen: results.append(photo); seen.add(photo['original'])
        except Exception as e: log('photo download',type(e).__name__)
    return results
