import unittest
from rotation import price_limits, rotation_status, within_limit, in_rotation, change_rotation, update_retailer_product, same_archived_product

class RotationTests(unittest.TestCase):
    def setUp(self):
        self.p={'id':'test','brand':'Telfar','name':'Top','color':'Red','category':'Top','price':150,'availability':'unknown'}
        self.s={'priceLimits':{'Top':150}}
    def test_limits(self):
        self.assertEqual(price_limits({'Top':0,'Shoes':None,'Watch':''}),{'Top':0})
        for bad in (-1,True,float('nan'),float('inf'),'100'):
            with self.assertRaises(ValueError): price_limits({'Top':bad})
        with self.assertRaises(ValueError): price_limits({'Pants':100})
    def test_boundary_and_unknown(self):
        self.assertTrue(in_rotation(self.p,self.s)); self.p['price']=150.01
        self.assertFalse(in_rotation(self.p,self.s)); self.p['price']=None
        self.assertFalse(in_rotation(self.p,self.s)); self.assertTrue(in_rotation(self.p,{}))
    def test_manual_soldout_restore(self):
        change_rotation(self.p,'sold out','now'); self.assertFalse(in_rotation(self.p,self.s))
        update_retailer_product(self.p,{'availability':'in stock','price':100})
        self.assertEqual(rotation_status(self.p),'sold out'); self.assertEqual(self.p['availability'],'in stock')
        change_rotation(self.p,'restore','later'); self.assertTrue(in_rotation(self.p,self.s))
    def test_removed_and_duplicate(self):
        change_rotation(self.p,'removed','now'); update_retailer_product(self.p,{'availability':'in stock'})
        self.assertEqual(rotation_status(self.p),'removed'); self.assertTrue(same_archived_product(self.p,dict(self.p,url='https://other.example/item')))
        self.assertFalse(same_archived_product(self.p,dict(self.p,color='Blue')))
    def test_detected_soldout_and_restore_unknown(self):
        self.p['availability']='out of stock'; self.assertEqual(rotation_status(self.p),'sold out')
        change_rotation(self.p,'restore','now'); self.assertEqual(self.p['availability'],'unknown'); self.assertTrue(in_rotation(self.p,self.s))
        update_retailer_product(self.p,{'availability':'out of stock'}); self.assertEqual(rotation_status(self.p),'sold out')
    def test_unknown_retailer_result_preserves_known_values(self):
        update_retailer_product(self.p,{'price':None,'availability':'unknown'}); self.assertEqual(self.p['price'],150)
    def test_pants_exempt(self):
        self.p['category']='Pants'; self.p['price']=None
        self.assertTrue(in_rotation(self.p,self.s))
        with self.assertRaises(ValueError): change_rotation(self.p,'removed','now')
