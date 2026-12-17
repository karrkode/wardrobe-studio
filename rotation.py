"""Wardrobe price limits and persistent product rotation rules."""
from math import isfinite
from seed import CATS

PURCHASE_CATS = tuple(c for c in CATS if c != 'Pants')

def price_limits(raw):
    if not isinstance(raw, dict):
        raise ValueError('Price limits must be a category mapping')
    result = {}
    for category, value in raw.items():
        if category not in PURCHASE_CATS:
            raise ValueError('Unknown purchasable category')
        if value is None or value == '':
            continue
        if type(value) not in (int, float) or not isfinite(value) or not 0 <= value < 1e7:
            raise ValueError('Enter a valid nonnegative USD limit')
        result[category] = value
    return result

def rotation_status(p):
    if p.get('category') == 'Pants':
        return 'active'
    if p.get('rotationStatus') in ('removed', 'sold out'):
        return p['rotationStatus']
    return 'sold out' if p.get('availability') == 'out of stock' else 'active'

def within_limit(p, settings):
    if p.get('category') == 'Pants':
        return True
    limit = settings.get('priceLimits', {}).get(p.get('category'))
    if limit is None:
        return True
    price = p.get('price')
    return type(price) in (int, float) and isfinite(price) and 0 <= price <= limit

def in_rotation(p, settings):
    return rotation_status(p) == 'active' and within_limit(p, settings)

def change_rotation(p, operation, stamp):
    if p.get('category') == 'Pants':
        raise ValueError('Owned trousers are not purchasable products')
    if operation not in ('sold out', 'removed', 'restore'):
        raise ValueError('Invalid rotation action')
    p['rotationStatus'] = 'active' if operation == 'restore' else operation
    p['rotationChanged'] = stamp
    if operation == 'sold out':
        p['availability'] = 'out of stock'
    elif operation == 'restore' and p.get('availability') == 'out of stock':
        p['availability'] = 'unknown'  # restoring is not proof of retailer inventory

def update_retailer_product(old, incoming):
    # A known sold-out item stays queued until the user explicitly restores it.
    status = rotation_status(old)
    old.update({k:v for k,v in incoming.items() if v != '' and not (k in ('price','availability') and v in (None,'unknown'))})
    if status in ('sold out','removed'):
        old['rotationStatus'] = status
    elif old.get('availability') == 'out of stock':
        old['rotationStatus'] = 'sold out'

def same_archived_product(old, incoming):
    if rotation_status(old) == 'active':
        return False
    def key(p):
        return tuple(' '.join(str(p.get(k,'')).casefold().split()) for k in ('brand','name','color'))
    return all(key(old)) and key(old) == key(incoming)
