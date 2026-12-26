"""OpenAPI structural and component checks; requires jsonschema==4.26.0.

The vendored official OAS schema explicitly excludes Schema Object validation.
We therefore check component schemas and concrete values separately. Neither
check is runtime HTTP/authentication conformance.
"""
from pathlib import Path
import hashlib
import json
import tempfile
from jsonschema import Draft202012Validator
from api_contract_lab import Orders,Scope

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
spec=json.loads((HERE/'orders.openapi.json').read_text())
source=ROOT/'900-system/_audits/openapi-3.2-schema-2025-09-17.json'
oas_schema=json.loads(source.read_text())
Draft202012Validator(oas_schema).validate(spec)
components=spec['components']['schemas']
for schema in components.values():Draft202012Validator.check_schema(schema)
def validator(name):
    return Draft202012Validator({'$schema':'https://json-schema.org/draft/2020-12/schema',
        'components':{'schemas':components},'$ref':'#/components/schemas/'+name})

with tempfile.TemporaryDirectory() as directory:
    store=Orders(Path(directory)/'orders.db',b't'*32,lambda:1000)
    caller=Scope('tenant-a','alice')
    created=store.create(caller,'one',{'sku':'BOOK','quantity':1})
    validator('Order').validate(created['body'])
    validator('OrderPage').validate(store.page(caller))
    validator('CreateOrder').validate({'sku':'BOOK','quantity':1})
    for bad in [{'sku':'BOOK','quantity':True},{'sku':'BOOK','quantity':0},
                {'sku':'BOOK','quantity':1,'admin':True}]:
        assert list(validator('CreateOrder').iter_errors(bad)),bad
    assert list(validator('OrderPage').iter_errors({'data':[]})) # Missing != null.
    validator('OrderPage').validate({'data':[],'next_cursor':None})
    validator('Problem').validate({'type':'https://orders.example.test/problems/conflict',
                                  'title':'Conflicting request','status':409})
print('PASS: official OpenAPI 3.2 structure; component schemas; actual outputs; negative examples; required nullable cursor')
print('Official schema SHA-256:',hashlib.sha256(source.read_bytes()).hexdigest())
