"""Small synthetic smoke benchmark. Source labels do not establish answer correctness."""
import json
from pathlib import Path
from time import perf_counter
from src.rag.corrective import corrective_search
from src.rag.retriever import dense_search

CASES = [
    ('GPU allocation manager approval', 'gpu_policy.txt'),
    ('GPU finance approval', 'gpu_policy.txt'),
    ('GPU active project', 'gpu_policy.txt'),
    ('employee authentication', 'security_policy.txt'),
    ('manager department permission', 'security_policy.txt'),
    ('credential source code', 'security_policy.txt'),
    ('ticket pending status', 'ticket_policy.txt'),
    ('ticket approved execution', 'ticket_policy.txt'),
    ('ticket failure record', 'ticket_policy.txt'),
    ('submarine navigation radar', None),
    ('volcano eruption forecast', None),
    ('piano tuning frequency', None),
]


def evaluate(search):
    rows = []
    for question, expected in CASES:
        start = perf_counter()
        docs = search(question)
        sources = [d['source'] for d in docs]
        rows.append({'question': question, 'expected_source': expected, 'sources': sources, 'correct': expected in sources if expected is not None else not sources, 'latency_ms': round((perf_counter()-start)*1000, 2)})
    positives = [r for r in rows if r['expected_source'] is not None]
    negatives = [r for r in rows if r['expected_source'] is None]
    return {'answerable_source_hit_at_3': sum(r['correct'] for r in positives)/len(positives), 'unanswerable_abstention_rate': sum(r['correct'] for r in negatives)/len(negatives), 'avg_latency_ms': round(sum(r['latency_ms'] for r in rows)/len(rows),2), 'cases': rows}


def main():
    from src.database.connection import get_connection
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT DISTINCT source FROM document_chunks')
            available = {r['source'] for r in cur.fetchall()}
    missing = {source for _, source in CASES if source} - available
    if missing:
        raise RuntimeError(f'Benchmark source labels missing: {sorted(missing)}; corpus sources: {sorted(available)}')
    def corrected(q):
        result = corrective_search(q, 3)
        if result['status'] == 'retrieval_error':
            raise RuntimeError(f'Retrieval failed: {result["trace"]}')
        return result['citations']
    results = {'case_count':len(CASES), 'dense':evaluate(lambda q: dense_search(q, top_k=3)), 'corrective':evaluate(corrected)}
    path = Path(__file__).with_name('corrective_results.json')
    path.write_text(json.dumps(results, indent=2)+'\n')
    for name in ('dense','corrective'):
        print(name, {k:v for k,v in results[name].items() if k != 'cases'})
    print('Results:', path)

if __name__ == '__main__':
    main()
