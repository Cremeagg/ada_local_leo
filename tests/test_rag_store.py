import numpy as np

from core.rag_store import RagStore


def test_rag_store_add_and_search(tmp_path):
    db = tmp_path / "rag.db"
    store = RagStore(str(db))
    try:
        a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        c = np.array([0.0, 0.0, 1.0], dtype=np.float32)

        store.add_chunk(source="doc1.txt", chunk_index=0, text="alpha", embedding=a)
        store.add_chunk(source="doc1.txt", chunk_index=1, text="bravo", embedding=b)
        store.add_chunk(source="doc2.txt", chunk_index=0, text="charlie", embedding=c)

        hits = store.search(query_embedding=a, top_k=2)
        assert len(hits) == 2
        assert hits[0].text == "alpha"
        assert hits[0].score == 1.0

        hits2 = store.search(query_embedding=a, top_k=5, source_filter="doc2")
        assert len(hits2) == 1
        assert hits2[0].text == "charlie"
    finally:
        store.close()
