"""Repeatable Phase 5 tests without network or paid model calls."""
import json

import pytest

from app.config import Settings
from app.knowledge.context_builder import ContextIntegrityError, build_context
from app.knowledge.structured_retriever import StructuredRetriever
from app.llm.factory import create_provider
from app.llm.base import ProviderConfigurationError, ProviderTimeout
from app.llm.gemini_provider import GeminiProvider
from app.llm.response_parser import ResponseParseError, parse_composition
from app.validators.grounding import GroundingError, validate_grounding


def _contexts():
    category = {
        'slug': 'dentists', 'display_name': 'Dentists',
        'voice': {'vocab_taboo': ['guaranteed']},
        'digest': [{'id': 'd_new', 'source': 'JIDA p.1', 'title': 'A supplied item'}],
        'offer_catalog': [{'title': 'Dental Cleaning @ ₹299', 'value': '299'}],
        'peer_stats': {'avg_ctr': 0.03},
    }
    merchant = {
        'merchant_id': 'm1', 'category_slug': 'dentists',
        'identity': {'name': 'Asha Dental', 'owner_first_name': 'Asha'},
        'offers': [{'title': 'Dental Cleaning @ ₹299', 'value': '299', 'status': 'active'}],
        'performance': {'ctr': 0.021},
    }
    trigger = {'id': 't1', 'scope': 'merchant', 'kind': 'research_digest',
               'merchant_id': 'm1', 'payload': {'top_item_id': 'd_new'},
               'suppression_key': 'research:t1'}
    return category, merchant, trigger


def test_retrieval_uses_new_research_by_explicit_id():
    category, merchant, trigger = _contexts()
    evidence = StructuredRetriever().retrieve(build_context(category, merchant, trigger))
    assert evidence['research_item']['id'] == 'd_new'
    category['digest'].append({'id': 'd_injected', 'source': 'New source'})
    trigger['payload']['top_item_id'] = 'd_injected'
    assert StructuredRetriever().retrieve(build_context(category, merchant, trigger))['research_item']['id'] == 'd_injected'


def test_missing_research_reference_does_not_substitute_unrelated_item():
    category, merchant, trigger = _contexts()
    trigger['payload']['top_item_id'] = 'missing'
    assert StructuredRetriever().retrieve(build_context(category, merchant, trigger))['research_item'] is None


def test_retrieval_accepts_top_item_object_reference():
    category, merchant, trigger = _contexts()
    trigger['payload'] = {'top_item': {'id': 'd_new'}}
    assert StructuredRetriever().retrieve(build_context(category, merchant, trigger))['research_item']['id'] == 'd_new'


def test_context_builder_enforces_customer_ownership():
    category, merchant, trigger = _contexts()
    with pytest.raises(ContextIntegrityError):
        build_context(category, merchant, trigger, {'customer_id': 'c', 'merchant_id': 'other'})


def test_parser_accepts_markdown_json_and_rejects_empty():
    value = {'body': 'Hi', 'cta': 'none', 'send_as': 'vera', 'suppression_key': 't', 'rationale': 'x'}
    assert parse_composition(f"```json\n{json.dumps(value)}\n```").body == 'Hi'
    with pytest.raises(ResponseParseError):
        parse_composition('')


def test_grounding_rejects_taboo_and_unverified_percentage():
    category, merchant, trigger = _contexts()
    bundle = build_context(category, merchant, trigger)
    candidate = parse_composition(json.dumps({
        'body': 'Guaranteed 99% result', 'cta': 'none', 'send_as': 'vera',
        'suppression_key': 'research:t1', 'rationale': 'x',
    }))
    with pytest.raises(GroundingError):
        validate_grounding(candidate, bundle)


def test_customer_grounding_does_not_promote_category_template_to_active_offer():
    category, merchant, trigger = _contexts()
    merchant['offers'] = []
    customer = {'customer_id': 'c1', 'merchant_id': 'm1', 'identity': {'name': 'Priya'}}
    trigger['scope'] = 'customer'
    bundle = build_context(category, merchant, trigger, customer)
    candidate = parse_composition(json.dumps({
        'body': 'Dental Cleaning @ ₹299 is active.', 'cta': 'open_ended',
        'send_as': 'merchant_on_behalf', 'suppression_key': 'research:t1', 'rationale': 'x',
    }))
    with pytest.raises(GroundingError):
        validate_grounding(candidate, bundle)


def test_mock_provider_and_missing_gemini_configuration_are_safe():
    provider = create_provider(Settings(llm_provider='mock'))
    assert provider.name == 'mock'
    with pytest.raises(ProviderConfigurationError):
        GeminiProvider('', '')


def test_gemini_timeout_is_bounded_and_typed(monkeypatch):
    provider = GeminiProvider('fake-key', 'configured-model', timeout_seconds=0.2, max_attempts=1)
    def timeout(**_kwargs):
        raise TimeoutError('simulated')
    monkeypatch.setattr(provider._client.models, 'generate_content', timeout)
    with pytest.raises(ProviderTimeout):
        provider.generate_json('system', 'user')
