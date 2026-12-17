from datetime import datetime, timezone
BRANDS = [
 ('Uniqlo',['Essentials'],False),('Telfar',['Top'],True),('The Elder Statesman',['Knitwear'],False),('Bell & Ross',['Watch'],False),('Celine',[],False),('Burberry',[],False),('Bottega Veneta',[],False),('Loewe',[],False),('Theory',[],False),('Other footwear',['Shoes'],False),('Wales Bonner',[],True),('Nicholas Daley',[],True),('Ozwald Boateng',[],True),('Martine Rose',[],False)]
CATS=['Essentials','Top','Knitwear','Pants','Shoes','Watch','Outerwear','Accessories']
# Product URLs found in official retailer search results; prices and stock deliberately unknown.
ROWS=[
 ('white-tee','Uniqlo','SUPIMA Cotton T-Shirt','Essentials','White','#f4f1e9','cotton','https://www.uniqlo.com/us/en/products/E455365-000/00?colorDisplayCode=00'),
 ('black-tee','Uniqlo','SUPIMA Cotton T-Shirt','Essentials','Black','#24252a','cotton','https://www.uniqlo.com/us/en/products/E455365-000/00?colorDisplayCode=09'),
 ('red-top','Telfar','NYC LS Button Up T-Shirt','Top','Washed red','#9b403f','cotton jersey','https://telfar.net/en-us/collections/long-sleeve-tees/products/telfar-nyc-ls-button-up-t-shirt-washed-red'),
 ('navy-top','Telfar','NYC Wrap Top','Top','Navy','#222e49','wrap construction','https://telfar.net/collections/all-bags/products/telfar-nyc-wrap-top-navy'),
 ('blue-knit','The Elder Statesman','Statesman Crew','Knitwear','Pacific blue','#3265ae','cashmere','https://elder-statesman.com/collections/seasonal-signatures/products/statesman-crew-pacific-blue'),
 ('olive-knit','The Elder Statesman','Statesman Crew','Knitwear','New olive','#686c43','cashmere','https://elder-statesman.com/collections/sweaters/products/statesman-crew-newolive'),
 ('ivory-knit','The Elder Statesman','Simple Crew','Knitwear','Ivory','#e9e0cb','cashmere','https://elder-statesman.com/products/simple-crew-ivory'),
 ('black-knit','The Elder Statesman','Statesman Crew','Knitwear','Black','#25262a','cashmere','https://elder-statesman.com/products/statesman-crew-black'),
 ('white-shoe','Celine','Lou Low Lace-Up Sneaker','Shoes','Optic white / dark gray','#e7e4de','lambskin','https://www.celine.com/en-us/men/shoes/sneakers/celine-lou-low-lace-up-sneaker-with-triomphe-in-lambskin-364755306C.01DY.html'),
 ('black-shoe','Celine','Huntington Low Lace-Up Sneaker','Shoes','Black','#28282a','leather and mesh','https://www.celine.com/en-us/men/shoes/sneakers/celine-huntington-low-lace-up-sneaker-in-tumbled-leather-and-mesh-361015089C.38NO.43.html'),
 ('red-boot','Bottega Veneta','Chelsea Boots','Shoes','Red','#713637','leather','https://www.bottegaveneta.com/en-us/chelsea-boots-red-808863282.html'),
 ('watch','Bell & Ross','BR-05 36 mm Black Steel','Watch','Black / steel','#3b4144','steel','https://bellross.com/en-us/products/br-05-36-mm-black-steel'),
 ('watch-gmt','Bell & Ross','BR-05 GMT Black','Watch','Black / steel','#313438','steel','https://bellross.com/en-us/products/br-05-gmt-black-steel'),
 ('black-pants','Your wardrobe','Black straight-leg trousers','Pants','Black','#25262a','placeholder',''),
 ('gray-pants','Your wardrobe','Charcoal straight-leg trousers','Pants','Charcoal','#55565b','placeholder',''),
 ('cream-pants','Your wardrobe','Cream straight-leg trousers','Pants','Cream','#d9cfb9','placeholder',''),
]
def initial():
 return {'brands':[{'name':n,'roles':r,'blackOwned':b,'approved':i<10} for i,(n,r,b) in enumerate(BRANDS)],'products':[{'id':i,'brand':b,'name':n,'category':c,'color':co,'hex':h,'material':m,'url':u,'image':'','price':None,'availability':'unknown' if u else 'owned placeholder','checked':'','origin':'starter','statement': c=='Top' or co in ('Pacific blue','Red','Washed red')} for i,b,n,c,co,h,m,u in ROWS], 'feedback':{},'saved':[],'draft':{},'history':[],'settings':{'priceLimits':{},'model':'gpt-5.4-mini','imageModel':'gpt-image-2.5-flare','monitorHours':0,'notes':'Artistic and expressive; contemporary luxury; architectural minimalism. Regular fit. Subtle statement pieces. Bold colors, black, white, gray, jewel tones. Modern dress shoes, Chelsea boots, minimalist sneakers. No strict budget. Prioritize Black-owned designers without a quota. Men’s/unisex. Jewelry undecided. Pants are owned placeholders.'},'lastDiscovery':'','lastMonitor':''}
