"""Verify truthful foundation behavior, not future business features."""
from uuid import uuid4
from bot import compose


def test_liveness_reports_persisted_shape(client):
    response = client.get('/v1/healthz')
    assert response.status_code == 200
    assert response.json()['ready'] is False
    assert response.json()['status'] == 'ok'
    assert response.json()['contexts_loaded']['category'] >= 0


def test_metadata_and_tick_are_officially_implemented(client):
    assert client.get('/v1/metadata').status_code == 200
    assert client.post('/v1/tick', json={'now': '2026-04-26T10:30:00Z',
                                         'available_triggers': []}).json() == {'actions': []}


def test_context_is_idempotent_and_rejects_stale_versions(client):
    context_id = f'dentists_test_{uuid4().hex}'
    payload = {'scope': 'category', 'context_id': context_id, 'version': 1,
               'payload': {'slug': 'dentists'}, 'delivered_at': '2026-04-26T10:00:00Z'}
    first = client.post('/v1/context', json=payload)
    assert first.status_code == 200 and first.json()['accepted'] is True
    assert client.post('/v1/context', json=payload).status_code == 200
    stale = {**payload, 'version': 0}
    assert client.post('/v1/context', json=stale).status_code == 400
    newer = {**payload, 'version': 2, 'payload': {'slug': 'dentists', 'version': 2}}
    assert client.post('/v1/context', json=newer).status_code == 200
    older = {**payload, 'version': 1, 'payload': {'slug': 'other'}}
    conflict = client.post('/v1/context', json=older)
    assert conflict.status_code == 409
    assert conflict.json()['current_version'] == 2


def test_context_rejects_payloads_over_official_limit(client):
    response = client.post('/v1/context', json={
        'scope': 'category', 'context_id': 'large', 'version': 1,
        'payload': {'data': 'x' * (500 * 1024)},
        'delivered_at': '2026-04-26T10:00:00Z',
    })
    assert response.status_code == 400
    assert response.json()['reason'] == 'payload_too_large'


def test_reply_persists_and_ends_safely(client):
    response = client.post('/v1/reply', json={
        'conversation_id': 'conv_test', 'merchant_id': 'm_test', 'customer_id': None,
        'from_role': 'merchant', 'message': 'hello',
        'received_at': '2026-04-26T10:00:00Z', 'turn_number': 1,
    })
    assert response.status_code == 200
    assert response.json()['action'] == 'end'


def test_reply_detects_opt_out_and_explicit_intent(client):
    base = {
        'conversation_id': f'conv_{uuid4().hex}', 'merchant_id': 'm_test',
        'customer_id': None, 'from_role': 'merchant',
        'received_at': '2026-04-26T10:00:00Z', 'turn_number': 1,
    }
    opted_out = client.post('/v1/reply', json={**base, 'message': 'No thanks, stop'}).json()
    assert opted_out['action'] == 'end'
    intent = client.post('/v1/reply', json={**base, 'conversation_id': f'conv_{uuid4().hex}',
                                            'message': "Yes, let's do it"}).json()
    assert intent['action'] == 'send'


def test_tick_composes_grounded_action_and_deduplicates(client):
    suffix = uuid4().hex
    category_id = f'cat_{suffix}'
    merchant_id = f'm_{suffix}'
    trigger_id = f'trg_{suffix}'
    for payload in (
        {'scope': 'category', 'context_id': category_id, 'version': 1,
         'payload': {'slug': category_id, 'display_name': 'Dentists', 'digest': []},
         'delivered_at': '2026-04-26T10:00:00Z'},
        {'scope': 'merchant', 'context_id': merchant_id, 'version': 1,
         'payload': {'merchant_id': merchant_id, 'category_slug': category_id,
                     'identity': {'owner_first_name': 'Asha', 'name': 'Asha Dental'}, 'offers': []},
         'delivered_at': '2026-04-26T10:00:00Z'},
        {'scope': 'trigger', 'context_id': trigger_id, 'version': 1,
         'payload': {'id': trigger_id, 'scope': 'merchant', 'kind': 'curious_ask_due',
                     'merchant_id': merchant_id, 'suppression_key': f's:{suffix}', 'payload': {}},
         'delivered_at': '2026-04-26T10:00:00Z'},
    ):
        assert client.post('/v1/context', json=payload).status_code == 200
    response = client.post('/v1/tick', json={'now': '2026-04-26T10:30:00Z',
                                             'available_triggers': [trigger_id]})
    assert response.status_code == 200
    assert len(response.json()['actions']) == 1
    assert 'Asha' in response.json()['actions'][0]['body']
    second = client.post('/v1/tick', json={'now': '2026-04-26T10:35:00Z',
                                           'available_triggers': [trigger_id]})
    assert second.json() == {'actions': []}


def test_teardown_remains_explicitly_unimplemented(client):
    assert client.post('/v1/teardown').status_code == 501


def test_composer_returns_required_grounded_contract():
    result = compose(
        {'slug': 'dentists', 'display_name': 'Dentists', 'digest': []},
        {'merchant_id': 'm1', 'identity': {'owner_first_name': 'Asha', 'name': 'Asha Dental'},
         'offers': []},
        {'kind': 'curious_ask_due', 'scope': 'merchant', 'suppression_key': 'curious:m1'},
    )
    assert set(result) == {'body', 'cta', 'send_as', 'suppression_key', 'rationale'}
    assert result['send_as'] == 'vera'
    assert 'Asha' in result['body']
