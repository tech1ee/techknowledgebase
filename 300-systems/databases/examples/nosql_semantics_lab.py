"""Bounded teaching models, not MongoDB/DynamoDB/Elasticsearch clients."""
from decimal import Decimal


def rollup(orders,tenant):
    result={}
    for order in orders:
        if order['tenant']!=tenant or order['status']!='completed':continue
        for line in order['items']:
            row=result.setdefault(line['product'],{'quantity':0,'revenue':Decimal(0),'orders':set()})
            row['quantity']+=line['quantity']
            row['revenue']+=Decimal(str(line['unit_price']))*line['quantity']
            row['orders'].add(order['id'])
    return {p:{'quantity':r['quantity'],'revenue':r['revenue'],
               'order_count':len(r['orders']),
               'revenue_per_order':r['revenue']/len(r['orders'])} for p,r in result.items()}


def january_keys(keys,year):
    # Prefix range model, not a remote Query implementation or authorization.
    prefix=f'ORDER#{year:04d}-01-'
    return sorted(k for k in keys if k.startswith(prefix))


def object_match(objects,requirements):
    return any(all(obj.get(k)==v for k,v in requirements.items()) for obj in objects)


class Cache:
    """Single-threaded generation model. CAS/check-publication is atomic here only."""
    def __init__(self,value):self.source=value;self.generation=0;self.cached=None
    def begin_fill(self):return self.generation,self.source
    def write(self,value):self.source=value;self.generation+=1;self.cached=None
    def finish_fill(self,ticket):
        generation,value=ticket
        if generation!=self.generation:return False
        self.cached=value;return True
