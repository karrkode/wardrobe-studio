import io, json, tempfile, unittest, zipfile, os
from pathlib import Path
from html.parser import HTMLParser
from PIL import Image, ImageDraw
from photo_service import retrieve, store
from release import backup_on_upgrade
class Meta(HTMLParser):
 def __init__(self): super().__init__(); self.scripts=[]; self.capture=False
 def handle_starttag(self,tag,attrs):
  if tag=='script' and dict(attrs).get('type')=='application/ld+json': self.capture=True; self.scripts.append('')
 def handle_endtag(self,tag):
  if tag=='script': self.capture=False
 def handle_data(self,d):
  if self.capture: self.scripts[-1]+=d
class ReleaseTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.p={'name':'Statesman Crew','color':'Blue','category':'Knitwear','url':'https://example.com/blue'}
 def tearDown(self): self.tmp.cleanup()
 def image(self,i=0):
  im=Image.new('RGB',(200,200),'white'); ImageDraw.Draw(im).rectangle((50,50,150,150),fill=(20,30,i)); b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue()
 def fetch(self,url,limit):
  if url==self.p['url']:
   p={'@type':'Product','name':'Statesman Crew','color':'Blue','image':[f'https://example.com/{i}.png' for i in range(7)]}; return ('<script type="application/ld+json">'+json.dumps(p)+'</script>').encode(),url
  return self.image(int(url.rsplit('/',1)[1][0])),url
 def test_five_photos_and_original(self):
  photos=retrieve(self.p,self.root,self.fetch,Meta); self.assertEqual(len(photos),5)
  for i,p in enumerate(photos):
   self.assertEqual((self.root/Path(p['original']).name).read_bytes(),self.image(i)); self.assertTrue((self.root/Path(p['flat']).name).exists())
  self.assertEqual(len(list(self.root.iterdir())),10)
 def test_wrong_variant(self):
  self.p['color']='Red'; self.assertEqual(retrieve(self.p,self.root,self.fetch,Meta),[])
 def test_invalid_image(self):
  with self.assertRaises(Exception): store(b'<html>', 'bad',self.root)
 def test_browser_fallback(self):
  def fetch(url,limit):
   if url==self.p['url']: return b'<html></html>',url
   return self.fetch(url,limit)
  self.assertEqual(len(retrieve(self.p,self.root,fetch,Meta,lambda url:self.fetch(url,0))),5)
 def test_backup(self):
  (self.root/'wardrobe.json').write_text('{"saved":[1]}'); (self.root/'photos').mkdir(); (self.root/'photos'/'a.png').write_bytes(b'a'); (self.root/'renders').mkdir(); (self.root/'renders'/'b.png').write_bytes(b'b')
  a=backup_on_upgrade(self.root,'1.1.0'); self.assertIsNotNone(a)
  with zipfile.ZipFile(a) as z:
   self.assertEqual(z.read('wardrobe.json'),b'{"saved":[1]}'); self.assertEqual(z.read('photos/a.png'),b'a'); self.assertEqual(z.read('renders/b.png'),b'b')
  self.assertIsNone(backup_on_upgrade(self.root,'1.1.0'))
 def test_manual_photo_preserved_on_refresh(self):
  import ast
  source=(Path(__file__).resolve().parents[1]/'app.py').read_text()
  tree=ast.parse(source); fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='apply_photos')
  scope={'now':lambda:'checked'}; exec(compile(ast.Module(body=[fn],type_ignores=[]),'app.py','exec'),scope)
  manual={'original':'manual','source':'manual upload'}; retailer={'original':'retailer','source':'https://example.com/photo'}
  p={'photos':[manual]}; scope['apply_photos'](p,[manual,retailer]); self.assertEqual(p['photos'],[manual,retailer]); self.assertEqual(p['photoStatus'],'user supplied')
  scope['apply_photos'](p,[]); self.assertEqual(p['photos'],[manual,retailer])
if __name__=='__main__': unittest.main()
