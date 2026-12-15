from unittest.mock import Mock
import pytest
from src.rag.corrective import corrective_search, validate_citations, rewrite_query

DOC = {'source':'gpu_policy.txt', 'chunk_number':0, 'content':'GPU allocation requires manager approval.'}
OTHER = {'source':'security_policy.txt', 'chunk_number':0, 'content':'Credentials must remain private.'}
QUERY = 'GPU manager approval'


def test_primary_accepted():
    first, second = Mock(return_value=[DOC]), Mock()
    result = corrective_search(QUERY, primary=first, fallback=second)
    assert result['status'] == 'evidence_found'
    assert result['citations'][0]['quote'] == DOC['content']
    second.assert_not_called()


def test_corrective_retry():
    first, second = Mock(return_value=[OTHER]), Mock(return_value=[DOC])
    result = corrective_search(QUERY, primary=first, fallback=second)
    assert result['status'] == 'evidence_found'
    assert len(result['trace']) == 2
    second.assert_called_once()


def test_abstain():
    result = corrective_search('volcano eruption', primary=Mock(return_value=[DOC]), fallback=Mock(return_value=[OTHER]))
    assert result['status'] == 'insufficient_evidence'
    assert not result['citations']


def test_empty_retrieval():
    result = corrective_search(QUERY, primary=Mock(return_value=[]), fallback=Mock(return_value=[]))
    assert result['status'] == 'insufficient_evidence'


def test_recovery_after_error():
    result = corrective_search(QUERY, primary=Mock(side_effect=RuntimeError()), fallback=Mock(return_value=[DOC]))
    assert result['status'] == 'evidence_found'
    assert result['trace'][0]['error'] == 'RuntimeError'


def test_both_retrievers_fail():
    result = corrective_search(QUERY, primary=Mock(side_effect=RuntimeError()), fallback=Mock(side_effect=TimeoutError()))
    assert result['status'] == 'retrieval_error'


def test_exact_citation():
    assert validate_citations([{'source':DOC['source'],'chunk_number':0,'quote':DOC['content']}], [DOC])

@pytest.mark.parametrize('change', [{'source':'invented.txt'}, {'chunk_number':99}, {'quote':'Invented approval'}])
def test_invalid_citation(change):
    cite = {'source':DOC['source'],'chunk_number':0,'quote':DOC['content']} | change
    assert not validate_citations([cite], [DOC])


def test_rewrite():
    assert rewrite_query('How are GPUs approved?') == 'approval gpu'


def test_invalid_query():
    with pytest.raises(ValueError):
        corrective_search('   ', primary=Mock(), fallback=Mock())
