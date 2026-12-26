"""qdrant-client==1.20.0 local engine: named vectors, filtering, RRF.

Hand-authored vectors demonstrate API mechanics, not embedding/BM25 quality.
No server, network, model, or provider account is used.
"""
from qdrant_client import QdrantClient, models


def main():
    client = QdrantClient(':memory:')
    try:
        client.create_collection('fixture', vectors_config={
            'dense': models.VectorParams(size=2, distance=models.Distance.COSINE)},
            sparse_vectors_config={'sparse': models.SparseVectorParams()})
        client.upsert('fixture', points=[
            models.PointStruct(id=i, vector={'dense': dense, 'sparse': models.SparseVector(indices=[1], values=[sparse])},
                               payload={'tenant': tenant})
            for i, tenant, dense, sparse in [(1, 'a', [0.8, 0.2], 0.5), (2, 'a', [0.0, 1.0], 1.0),
                                             (3, 'b', [1.0, 0.0], 10.0)]])
        allowed = models.Filter(must=[models.FieldCondition(key='tenant', match=models.MatchValue(value='a'))])
        def retrieve(filter_value):
            return client.query_points('fixture', prefetch=[
                models.Prefetch(query=[1.0, 0.0], using='dense', filter=filter_value, limit=1),
                models.Prefetch(query=models.SparseVector(indices=[1], values=[1.0]), using='sparse',
                                filter=filter_value, limit=1)],
                query=models.FusionQuery(fusion=models.Fusion.RRF), limit=2, with_payload=True).points
        safe = retrieve(allowed)
        assert {p.id for p in safe} == {1, 2}
        assert all(p.payload['tenant'] == 'a' for p in safe)
        unsafe = retrieve(None)
        assert {p.id for p in unsafe} == {3}
        assert [p for p in unsafe if p.payload['tenant'] == 'a'] == []
        print('Filtered branch candidates:', [p.id for p in safe])
        print('Global top-one branches lose all accessible evidence after filtering.')
    finally:
        client.close()


if __name__ == '__main__':
    main()
