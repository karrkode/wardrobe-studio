import json
import unittest
from availability import inspect, check
from rotation import update_retailer_product, rotation_status


class AvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.p={'name':'Cashmere Crewneck','color':'Blue','url':'https://example.com/products/crew?color=blue','category':'Knitwear'}

    def page(self, html='', statuses=None, color='Blue'):
        schema=''
        if statuses is not None:
            schema='<script type="application/ld+json">'+json.dumps({'@type':'Product','name':'Cashmere Crewneck','color':color,'offers':[{'availability':'https://schema.org/'+s} for s in statuses]})+'</script>'
        return '<html><h1>Cashmere Crewneck</h1>'+schema+html+'</html>'

    def test_sold_out_text(self):
        for markup in ('<button disabled>Sold <span>out</span></button>', '<div class="product-info"><p>OUT OF STOCK</p></div>', '<div class="product__info"><p>All sizes are sold out</p></div>'):
            self.assertEqual(inspect(self.page(markup),self.p)[0],'out of stock')

    def test_no_false_positive_from_sizes_or_related(self):
        html='<div class="size-selector"><button>Sold out</button></div><section class="related-products"><button>Sold out</button></section><button>Add to bag</button>'
        self.assertEqual(inspect(self.page(html),self.p)[0],'in stock (size unverified)')

    def test_hidden_and_unrelated(self):
        html='<footer><button>Sold out</button></footer><div hidden><button>Sold out</button></div><script>"sold out"</script><button class="hidden">Sold out</button>'
        self.assertEqual(inspect(self.page(html),self.p)[0],'unknown')

    def test_all_offers_sold_out(self):
        self.assertEqual(inspect(self.page(statuses=['SoldOut','OutOfStock']),self.p)[0],'out of stock')

    def test_mixed_offers_not_sold_out(self):
        self.assertEqual(inspect(self.page('<button>Sold out</button>', ['SoldOut','InStock']),self.p)[0],'unknown')

    def test_variant_mismatch(self):
        self.assertEqual(inspect(self.page('<button>Sold out</button>', ['SoldOut'], 'Red'),self.p)[0],'unknown')

    def test_redirect_rejected(self):
        self.assertEqual(check(self.p,lambda u,n:(self.page('<button>Sold out</button>'),'https://example.com/products/crew?color=red'))[0],'unknown')

    def test_browser_fallback(self):
        self.assertEqual(check(self.p,lambda u,n:(self.page(),u),lambda u:(self.page('<button>Sold out</button>'),u))[0],'out of stock')

    def test_refresh_stock_updates_catalog_and_preserves_saved(self):
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'WARDROBE_DATA':tmp}):
            import app
            state={'products':[dict(self.p,id='test',brand='Test',availability='unknown')], 'brands':[{'name':'Test','approved':True,'roles':[]}], 'settings':{},'draft':{'Knitwear':'test'},'saved':[{'pieces':[{'id':'test'}]}],'history':[]}
            with patch.object(app,'STATE',Path(tmp)/'wardrobe.json'), patch.object(app,'retailer_stock',return_value={'availability':'out of stock','stockStatus':'out of stock','stockEvidence':'Retailer sold-out text','stockChecked':'2026-12-14T00:00:00+00:00'}):
                app.save(state)
                result=app.refresh_stock(['test'])
                self.assertEqual(result['soldOut'],1)
                self.assertEqual(rotation_status(result['state']['products'][0]),'sold out')
                self.assertEqual(result['state']['draft'],{})
                self.assertEqual(result['state']['saved'],state['saved'])
                self.assertEqual(app.load()['products'][0]['stockEvidence'],'Retailer sold-out text')

    def test_queue_preserved(self):
        p=dict(self.p,availability='unknown')
        update_retailer_product(p,{'availability':'out of stock'})
        self.assertEqual(rotation_status(p),'sold out')
        update_retailer_product(p,{'availability':'in stock (size unverified)'})
        self.assertEqual(rotation_status(p),'sold out')

if __name__=='__main__': unittest.main()
