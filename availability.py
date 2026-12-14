"""Conservative stock checks on the retailer's exact product page."""
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

SOLD = {'sold out', 'out of stock', 'currently unavailable', 'notify me when available', 'all sizes sold out', 'all sizes are sold out'}
BUY = {'add to cart', 'add to bag', 'add to basket', 'buy now'}
BLOCK = re.compile(r'recommend|related|recently.viewed|upsell|cross.sell|you.may|similar|size.selector|size.option|size.grid|swatch|variant.option|size-picker|size-list|(?:^|\s)(?:hidden|is-hidden|visually-hidden|sr-only)(?:\s|$)', re.I)
PRODUCT = re.compile(r'product[-_ ]+(?:info|detail|form|purchase|summary|actions|buttons|main|status|availability|single|template)|buy[-_ ]?box', re.I)
VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}


def clean(s):
    return ' '.join(re.findall(r'[a-z0-9]+', str(s).lower()))


def matches(name, expected):
    tokens = set(clean(expected).split()) - {'the', 'a', 'in', 'and', 'with'}
    return bool(tokens) and tokens <= set(clean(name).split())


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.scripts, self.headings, self.controls = [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        desc = ' '.join(str(a.get(k, '')) for k in ('class','id','data-testid','aria-label'))
        blocked = bool(self.stack and self.stack[-1]['blocked']) or tag in {'nav','footer','aside','style','noscript','template','select','option'} or bool(BLOCK.search(desc)) or 'hidden' in a or a.get('aria-hidden') == 'true' or bool(re.search(r'display\s*:\s*none|visibility\s*:\s*hidden', a.get('style') or '', re.I))
        scoped = bool(self.stack and self.stack[-1]['scoped']) or bool(PRODUCT.search(desc)) or (a.get('itemtype') or '').endswith('/Product')
        node = {'tag':tag,'blocked':blocked,'scoped':scoped,'text':[], 'schema':tag=='script' and a.get('type')=='application/ld+json', 'control':tag=='button' or a.get('role')=='button', 'disabled':'disabled' in a or a.get('aria-disabled')=='true'}
        if tag not in VOID:
            self.stack.append(node)
        if tag=='input' and a.get('type') in ('submit','button') and not blocked:
            self.controls.append((clean(a.get('value','')), True, node['disabled']))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID: self.handle_endtag(tag)

    def handle_data(self, data):
        if not self.stack: return
        node = self.stack[-1]
        if node['schema']:
            node['text'].append(data)
        elif not node['blocked'] and node['tag'] != 'script':
            for ancestor in reversed(self.stack):
                if ancestor['blocked'] or ancestor['tag']=='script': break
                if ancestor['control'] or ancestor['tag']=='h1' or (ancestor['scoped'] and ancestor['tag'] in ('div','p','span','strong')):
                    ancestor['text'].append(data)

    def handle_endtag(self, tag):
        index = next((i for i in range(len(self.stack)-1,-1,-1) if self.stack[i]['tag']==tag), None)
        if index is None: return
        for node in reversed(self.stack[index:]):
            raw = ' '.join(node['text'])
            value = clean(raw)
            if node['schema']: self.scripts.append(''.join(node['text']))
            elif not node['blocked']:
                if node['tag']=='h1': self.headings.append(value)
                if (node['control'] and (value != 'notify me when available' or node['scoped'])) or (node['scoped'] and value in SOLD):
                    self.controls.append((value,node['control'],node['disabled']))
        del self.stack[index:]


def products(obj):
    if isinstance(obj, list):
        for v in obj: yield from products(v)
    elif isinstance(obj, dict):
        kind = obj.get('@type', [])
        if kind == 'Product' or isinstance(kind, list) and 'Product' in kind: yield obj
        for v in obj.values():
            if isinstance(v,(dict,list)): yield from products(v)


def offers(obj):
    if isinstance(obj,list):
        for v in obj: yield from offers(v)
    elif isinstance(obj,dict):
        if obj.get('offers'): yield from offers(obj['offers'])
        else: yield str(obj.get('availability','')).rstrip('/').rsplit('/',1)[-1].lower()


def inspect(body, product):
    parser=Page(); parser.feed(body.decode('utf-8','replace') if isinstance(body,bytes) else body); parser.close()
    matched=[]; color=clean(product.get('color','')); other_colors=False
    for raw in parser.scripts:
        try: objs=list(products(json.loads(raw)))
        except (ValueError,TypeError): continue
        for obj in objs:
            if not matches(obj.get('name',''),product.get('name','')): continue
            if color and obj.get('color') and not matches(obj.get('color'),color):
                other_colors=True; continue
            matched.append(obj)
    heading_match=any(matches(h,product.get('name','')) for h in parser.headings)
    if not matched and (not heading_match or other_colors): return 'unknown','Product identity unverified'
    statuses=[v for obj in matched for v in offers(obj.get('offers',{}))]
    sold=bool(statuses) and all(v in ('soldout','outofstock') for v in statuses)
    available=any(v in ('instock','limitedavailability','onlineonly','preorder','presale','backorder') for v in statuses)
    sold_text=any(v in SOLD for v,_,_ in parser.controls)
    buy_text=any(v in BUY and control and not disabled for v,control,disabled in parser.controls)
    if (sold or sold_text) and (available or buy_text): return 'unknown','Conflicting stock or size evidence'
    if sold_text: return 'out of stock','Retailer sold-out text'
    if sold: return 'out of stock','Retailer structured stock data'
    if buy_text: return 'in stock (size unverified)','Retailer purchase button'
    if available: return 'unknown','Structured availability only; size unverified'
    return 'unknown','No conclusive stock signal'


def check(product, fetch, browser=None):
    url=product.get('url','')
    if not url: return 'unknown','No retailer URL'
    def exact(final):
        a,b=urlparse(url),urlparse(final)
        return a.hostname and b.hostname and a.hostname.lower().removeprefix('www.')==b.hostname.lower().removeprefix('www.') and a.path.rstrip('/')==b.path.rstrip('/') and (not a.query or a.query==b.query)
    result=('unknown','Retailer page unavailable')
    for reader in (lambda u:fetch(u,2_000_000),browser):
        if reader is None: continue
        try:
            body,final=reader(url)
            if not exact(final):
                result=('unknown','Retailer redirected to a different product or variant'); continue
            result=inspect(body,product)
            if result[0]!='unknown': return result
        except Exception: continue
    return result
