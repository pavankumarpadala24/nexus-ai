"""Bounded, local-only corrective retrieval with extractive citations."""
import re

STOP = set('a an the is are was were do does did can could would should i we you me my our your it its of for to in on by with from and or what which who how when where need needs required require please tell about company policy policies'.split())
ALIASES = {'gpus':'gpu', 'graphics':'gpu', 'approvals':'approval', 'approve':'approval', 'approved':'approval', 'approving':'approval', 'managers':'manager', 'employees':'employee', 'tickets':'ticket', 'requests':'request', 'allocated':'allocation', 'allocate':'allocation', 'allocating':'allocation', 'allocations':'allocation', 'authenticate':'authentication', 'authenticated':'authentication', 'credentials':'credential', 'projects':'project', 'failed':'failure', 'failures':'failure', 'duplicate':'duplicate', 'duplicates':'duplicate', 'permissions':'permission', 'roles':'role', 'rejected':'rejection', 'reject':'rejection', 'rejecting':'rejection'}


def terms(text):
    return {ALIASES.get(word, word) for word in re.findall(r'[a-z0-9]+', text.lower()) if word not in STOP}


def rewrite_query(query):
    # Canonical terms preserve the original subject; no new facts are asserted.
    return ' '.join(sorted(terms(query)))


def score(query, content):
    q = terms(query)
    if not q:
        return 0.0
    return len(q & terms(content)) / len(q)


def evidence_candidates(query, documents, threshold):
    found = {}
    for doc in documents:
        if not isinstance(doc, dict):
            continue
        source, number, content = (doc.get(k) for k in ('source', 'chunk_number', 'content'))
        if not isinstance(source, str) or not source or number is None or not isinstance(content, str) or not content.strip():
            continue
        relevance = score(query, content)
        if relevance >= threshold:
            key = (source, str(number))
            candidate = {'source': source, 'chunk_number': number, 'quote': content, 'relevance': round(relevance, 4)}
            if key not in found or candidate['relevance'] > found[key]['relevance']:
                found[key] = candidate
    return sorted(found.values(), key=lambda d: -d['relevance'])


def validate_citations(citations, documents):
    """Require exact source, chunk identifier and quote from retrieved evidence."""
    if not citations:
        return False
    for cite in citations:
        if not isinstance(cite, dict) or not isinstance(cite.get('quote'), str) or not cite['quote'].strip():
            return False
        if not any(isinstance(doc, dict) and cite.get('source') == doc.get('source') and cite.get('chunk_number') == doc.get('chunk_number') and isinstance(doc.get('content'), str) and cite['quote'] == doc['content'] for doc in documents):
            return False
    return True


def corrective_search(query, top_k=3, *, threshold=0.6, primary=None, fallback=None):
    if not isinstance(query, str) or not query.strip():
        raise ValueError('Query must not be blank')
    if not 1 <= top_k <= 10 or not 0 < threshold <= 1:
        raise ValueError('Invalid retrieval settings')
    if primary is None:
        from src.rag.retriever import dense_search
        primary = dense_search
    if fallback is None:
        from src.rag.reranker import reranked_search
        fallback = reranked_search
    trace, documents = [], []
    if not terms(query):
        return {'status': 'insufficient_evidence', 'citations': [], 'trace': [], 'answer': 'No sufficiently relevant policy evidence found.'}
    for name, search, text, count in [('dense', primary, query, top_k), ('corrective_rerank', fallback, rewrite_query(query), min(10, max(5, top_k)))]:
        try:
            batch = list(search(text, top_k=count))
        except Exception as exc:
            trace.append({'stage': name, 'query': text, 'error': type(exc).__name__})
            continue
        documents.extend(batch)
        citations = evidence_candidates(query, documents, threshold)[:top_k]
        trace.append({'stage': name, 'query': text, 'retrieved': len(batch), 'accepted': len(citations)})
        if validate_citations(citations, documents):
            return {'status': 'evidence_found', 'citations': citations, 'trace': trace, 'answer': '\n\n'.join(f"[{c['source']}#{c['chunk_number']}] {c['quote']}" for c in citations)}
    status = 'retrieval_error' if trace and all('error' in t for t in trace) else 'insufficient_evidence'
    return {'status': status, 'citations': [], 'trace': trace, 'answer': 'No sufficiently relevant policy evidence found.'}
