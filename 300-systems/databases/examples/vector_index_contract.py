"""Actual CPU FAISS and persistent local Qdrant. Hand-authored/random vectors only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.metadata as metadata
import json
import faiss
import numpy as np
from qdrant_client import QdrantClient,models

def main():
    checks=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)
    faiss.omp_set_num_threads(1)
    flat=faiss.IndexFlatL2(2);flat.add(np.array([[3.,4.]],dtype='float32'))
    distances,ids=flat.search(np.array([[0.,0.]],dtype='float32'),1)
    check('FAISS L2 result is squared Euclidean distance',float(distances[0,0])==25.)
    values=np.array([[1.,1.],[.8,0.]],dtype='float32');query=np.array([[1.,0.]],dtype='float32')
    dot=faiss.IndexFlatIP(2);dot.add(values);_,raw_ids=dot.search(query,2)
    normalized=values.copy();faiss.normalize_L2(normalized);cosine=faiss.IndexFlatIP(2);cosine.add(normalized);_,cos_ids=cosine.search(query,2)
    check('unnormalized dot product and cosine can rank differently',list(raw_ids[0])==[0,1] and list(cos_ids[0])==[1,0])
    # Exact eligible oracle versus global top-k followed by access filtering.
    global_index=faiss.IndexFlatL2(2);global_index.add(np.array([[0.,0.],[1.,0.]],dtype='float32'))
    _,global_ids=global_index.search(np.array([[0.,0.]],dtype='float32'),1)
    allowed={1};postfiltered=[int(i) for i in global_ids[0] if int(i) in allowed]
    check('global top-one then access filtering loses allowed evidence',postfiltered==[])
    filtered=faiss.IndexFlatL2(2);filtered.add(np.array([[1.,0.]],dtype='float32'));_,eligible=filtered.search(np.array([[0.,0.]],dtype='float32'),1)
    check('eligible-only exact baseline still returns a neighbor',int(eligible[0,0])==0)
    rng=np.random.default_rng(17);data=rng.normal(size=(2048,8)).astype('float32');queries=rng.normal(size=(20,8)).astype('float32')
    truth=faiss.IndexFlatL2(8);truth.add(data);_,exact=truth.search(queries,10)
    graph=faiss.IndexHNSWFlat(8,16);graph.hnsw.efConstruction=80;graph.hnsw.efSearch=32;graph.add(data);_,approx=graph.search(queries,10)
    recall=float(np.mean([len(set(a)&set(b))/10 for a,b in zip(exact,approx)]))
    check('actual HNSW output compared with exact per-query oracle',0<=recall<=1 and approx.shape==(20,10))
    pq=faiss.IndexIVFPQ(faiss.IndexFlatL2(8),8,16,2,4)
    check('IVF-PQ starts untrained',not pq.is_trained)
    pq.train(data);pq.add(data);pq.nprobe=4;pd,pi=pq.search(queries,10)
    check('trained IVF-PQ performs real approximate search',pq.is_trained and pq.ntotal==2048 and np.all(pi>=0) and np.all(np.isfinite(pd)))
    check('PQ code size excludes IDs and coarse/list overhead',pq.code_size==1) # 2 subquantizers × 4 bits.
    with TemporaryDirectory() as directory:
        saved=Path(directory)/'owned.faiss';faiss.write_index(graph,str(saved));reloaded=faiss.read_index(str(saved));_,again=reloaded.search(queries,10)
        check('owned FAISS index reload preserves search result',np.array_equal(approx,again))
        store=str(Path(directory)/'qdrant');client=QdrantClient(path=store)
        try:
            for name,dimension in [('old',2),('new',3)]:
                client.create_collection(name,vectors_config=models.VectorParams(size=dimension,distance=models.Distance.COSINE))
            allowed_filter=models.Filter(must=[models.FieldCondition(key='tenant',match=models.MatchValue(value='a'))])
            client.upsert('old',points=[models.PointStruct(id=1,vector=[.8,.2],payload={'tenant':'a','revision':1}),models.PointStruct(id=2,vector=[1.,0.],payload={'tenant':'b','revision':1})],wait=True)
            client.update_collection_aliases(change_aliases_operations=[models.CreateAliasOperation(create_alias=models.CreateAlias(collection_name='old',alias_name='active'))])
            results=client.query_points('active',query=[1.,0.],query_filter=allowed_filter,limit=1).points
            check('Qdrant local tenant predicate precedes result limit',[p.id for p in results]==[1])
            client.upsert('old',points=[models.PointStruct(id=1,vector=[.8,.2],payload={'tenant':'a','revision':1})],wait=True)
            check('upserting stable point ID replaces rather than appends',client.count('old',exact=True).count==2)
            client.upsert('old',points=[models.PointStruct(id=1,vector=[.8,.2],payload={'revision':2})],wait=True)
            check('full point upsert can drop omitted tenant payload',client.query_points('old',query=[1.,0.],query_filter=allowed_filter,limit=1).points==[])
            client.upsert('new',points=[models.PointStruct(id=1,vector=[1.,0.,0.],payload={'tenant':'a','revision':2})],wait=True)
            client.update_collection_aliases(change_aliases_operations=[models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name='active')),models.CreateAliasOperation(create_alias=models.CreateAlias(collection_name='new',alias_name='active'))])
            check('alias now targets new vector layout',client.query_points('active',query=[1.,0.,0.],query_filter=allowed_filter,limit=1).points[0].payload['revision']==2)
            client.delete('old',points_selector=models.FilterSelector(filter=models.Filter(must=[models.FieldCondition(key='tenant',match=models.MatchValue(value='b'))])),wait=True)
            check('tenant-scoped delete preserves other point',client.count('old',exact=True).count==1)
        finally:client.close()
        reopened=QdrantClient(path=store)
        try:
            check('persistent local reopen retains alias and payload',reopened.query_points('active',query=[1.,0.,0.],limit=1).points[0].payload=={'tenant':'a','revision':2})
        finally:reopened.close()
    print(json.dumps({'checks':len(checks),'passed':checks,'versions':{name:metadata.version(name) for name in ['faiss-cpu','numpy','qdrant-client']},'hnsw_fixture_recall_at_10':recall,'scope':'Actual FAISS CPU index construction/training/search and owned index reload; deterministic generated vectors,not semantic quality or a benchmark. Actual persistent Qdrant local engine and client alias/filter/upsert/delete mechanics;no Qdrant server,HNSW implementation,distributed atomicity,network,authentication or model calls. Temporary data removed.'},indent=2))
if __name__=='__main__':main()
