from unittest.mock import Mock

import httpx
import pytest

from app.integrations.model_client import GeminiClient, suggest


@pytest.mark.parametrize("failure", [
    TimeoutError(), httpx.ReadTimeout("timeout"), "invalid",
    '{"activities":[{"activity":"Review","minutes":10}]}',
    '{"activities":[{"activity":" ","minutes":30}]}',
    '{"activities":[{"activity":"Review","minutes":-1},{"activity":"Read","minutes":31}]}',
], ids=["AC-14 timeout", "AC-14 read timeout", "AC-14 malformed", "AC-14 wrong total",
        "AC-14 blank", "AC-14 negative"])
def test_ac_14_fallback(failure):
    fake = Mock(spec=GeminiClient)
    if isinstance(failure, Exception):
        fake.generate.side_effect = failure
    else:
        fake.generate.return_value = failure
    agenda, fallback = suggest(fake, "Math", "Proofs", 30)
    assert fallback
    assert agenda.editable_text() == "30 min — Review and practice the topic"


@pytest.mark.parametrize("status", [200, 429], ids=["AC-13 valid response", "AC-14 rate limit"])
def test_ac_13_ac_14_transport(status):
    def respond(request):
        assert request.extensions["timeout"]["read"] == 8
        part = {"text": '{"activities":[{"activity":"Solve problems","minutes":30}]}'}
        return httpx.Response(status, json={"candidates": [{"content": {"parts": [part]}}]})

    fake = GeminiClient("test", "test-model", httpx.MockTransport(respond))
    agenda, fallback = suggest(fake, "Math", "Proofs", 30)
    assert fallback == (status == 429)
    if not fallback:
        assert agenda.editable_text() == "30 min — Solve problems"


@pytest.mark.parametrize("duration", [45], ids=["AC-14 missing configuration"])
def test_ac_14_unconfigured_client(duration):
    def unexpected_request(request):
        pytest.fail("Missing configuration must use the local fallback")

    client = GeminiClient("", "test", httpx.MockTransport(unexpected_request))
    agenda, fallback = suggest(client, "Math", "Proofs", duration)
    assert fallback and agenda.activities[0].minutes == duration
    with pytest.raises(ValueError, match="Duration"):
        suggest(client, "Math", "Proofs", 0)
