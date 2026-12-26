"""Actual PostgreSQL JSON/index/maintenance checks on an owned private cluster.

Requires PostgreSQL binaries on PATH. No existing service or PG* credentials used.
Planner switches below establish access-path eligibility, not natural plan choice
or faster execution. The fixture disables autovacuum only for deterministic setup.
"""
import json
from owned_postgres import OwnedPostgres

SETUP='''
CREATE TABLE products (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant text NOT NULL,
 name text NOT NULL,
 attributes jsonb NOT NULL CHECK(jsonb_typeof(attributes)='object')
);
INSERT INTO products(tenant,name,attributes) VALUES
 ('shop','Phone','{"brand":"Alpha","specs":{"storage":256},"nullable":null}'),
 ('shop','Tablet','{"brand":"Beta","specs":{"storage":128}}');
'''


def main():
    passed=[]
    def check(name,truth):
        assert truth,name
        passed.append(name);print('PASS',name)
    with OwnedPostgres() as lab:
        lab.init('source',"shared_buffers='16MB'\nmax_connections=20\nautovacuum=off")
        lab.start('source');version=lab.sql('SHOW server_version')
        lab.sql(SETUP)
        check('json text preserves duplicate input members',lab.sql('''SELECT '{"x":1,"x":2}'::json::text''')=='{"x":1,"x":2}')
        check('jsonb duplicate key retains last value',lab.sql('''SELECT '{"x":1,"x":2}'::jsonb->>'x' ''')=='2')
        check('missing member is SQL NULL while JSON null remains JSON value',lab.sql("SELECT (attributes->'absent' IS NULL)::text || ',' || (attributes->'nullable' IS NULL)::text || ',' || jsonb_typeof(attributes->'nullable') FROM products WHERE id=1")=='true,false,null')
        check('text extraction maps JSON null to SQL NULL',lab.sql("SELECT (attributes->>'nullable' IS NULL)::text FROM products WHERE id=1")=='true')
        check('path extraction returns expected numeric text',lab.sql("SELECT attributes #>> '{specs,storage}' FROM products WHERE id=1")=='256')
        check('nested update preserves sibling structure',lab.sql("UPDATE products SET attributes=jsonb_set(attributes,'{specs,storage}','512') WHERE id=1 RETURNING attributes->>'brand' || ',' || (attributes #>> '{specs,storage}')")=='Alpha,512')
        check('jsonb_set does not invent missing intermediate object',lab.sql("SELECT jsonb_set('{}'::jsonb,'{missing,leaf}','1')='{}'::jsonb")=='t')
        check('concatenation replaces top-level nested object rather than deep merge',lab.sql('''SELECT ('{"a":{"x":1,"y":2}}'::jsonb || '{"a":{"x":9}}'::jsonb) = '{"a":{"x":9}}'::jsonb''')=='t')
        check('object-shape constraint rejects JSON array','23514' in lab.sql("INSERT INTO products(tenant,name,attributes) VALUES ('shop','invalid','[]')",error=True))
        lab.sql("INSERT INTO products(tenant,name,attributes) SELECT 'shop','item-'||g,jsonb_build_object('brand',CASE WHEN g%1000=0 THEN 'Alpha' ELSE 'Beta' END,'n',g) FROM generate_series(1,10000) g; ANALYZE products; CREATE INDEX products_gin ON products USING gin(attributes)")
        plan=lab.sql("SET enable_seqscan=off; EXPLAIN (FORMAT JSON) SELECT id FROM products WHERE attributes @> '{\"brand\":\"Alpha\"}'")
        check('default GIN containment path is eligible','products_gin' in plan)
        check('containment returns intended rows',lab.sql("SELECT count(*) FROM products WHERE attributes @> '{\"brand\":\"Alpha\"}'")=='11')
        lab.sql('DROP INDEX products_gin; CREATE INDEX products_path ON products USING gin(attributes jsonb_path_ops)')
        plan=lab.sql('''SET enable_seqscan=off; EXPLAIN (FORMAT JSON) SELECT id FROM products WHERE attributes @@ '$.brand == "Alpha"' ''')
        check('jsonb_path_ops supports indexable JSON path equality','products_path' in plan)
        plan=lab.sql("SET enable_seqscan=off; EXPLAIN (FORMAT JSON) SELECT id FROM products WHERE attributes ? 'brand'")
        check('jsonb_path_ops does not supply key-existence index condition','products_path' not in plan)
        lab.sql("CREATE INDEX products_brand ON products ((attributes->>'brand'))")
        plan=lab.sql("SET enable_seqscan=off; EXPLAIN (FORMAT JSON) SELECT id FROM products WHERE attributes->>'brand'='Alpha'")
        check('expression index matches its actual expression','products_brand' in plan)
        lab.sql('VACUUM (ANALYZE) products;')
        check('ordinary VACUUM ANALYZE completes with query semantics preserved',lab.sql("SELECT count(*) FROM products WHERE attributes->>'brand'='Alpha'")=='11')
        lab.sql('REINDEX INDEX CONCURRENTLY products_brand;')
        check('concurrent reindex leaves a valid ready index',lab.sql("SELECT indisvalid AND indisready FROM pg_index WHERE indexrelid='products_brand'::regclass")=='t')
        check('Read Uncommitted syntax is accepted in fixture',lab.sql("BEGIN ISOLATION LEVEL READ UNCOMMITTED; SELECT count(*) FROM products; COMMIT;")=='10002')
    print(json.dumps({'checks':len(passed),'passed':passed,'PostgreSQL':version,'scope':'Owned Unix-socket-only PostgreSQL cluster, JSON representation/update/refusal, GIN/operator/expression path eligibility, VACUUM/ANALYZE and concurrent reindex completion. Forced planner setting is a diagnostic, not performance evidence. Last transaction exercises accepted syntax only; isolation semantics are established by prior two-connection schedules and documentation. No new HA, power-loss, MySQL or extension runtime claim. Cluster stopped and private files removed.'},indent=2))

if __name__=='__main__':main()
