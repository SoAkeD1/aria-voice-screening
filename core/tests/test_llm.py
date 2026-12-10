import pytest


def test_backup_key_is_used_after_daily_quota(monkeypatch):
    """The second key takes over only when the first reports its daily quota is used up."""
    from core import llm as llm_mod

    calls = []

    class FakeModels:
        def __init__(self, key):
            self.key = key

        def generate_content(self, **kw):
            calls.append(self.key)
            if self.key == "k1":
                raise RuntimeError(
                    "429 RESOURCE_EXHAUSTED GenerateRequestsPerDayPerProjectPerModel"
                )
            return "ok"

    class FakeClient:
        def __init__(self, api_key, http_options=None):
            self.models = FakeModels(api_key)

    import google.genai

    monkeypatch.setattr(google.genai, "Client", FakeClient)
    c = llm_mod.KeyedClient(["k1", "k2"], 1000)
    assert c.generate_content(model="m", contents="x") == "ok"
    assert c.generate_content(model="m", contents="x") == "ok"
    assert calls == ["k1", "k2", "k2"]


def test_per_minute_limit_does_not_switch_keys(monkeypatch):
    from core import llm as llm_mod

    class FakeClient:
        def __init__(self, api_key, http_options=None):
            self.models = self
            self.key = api_key

        def generate_content(self, **kw):
            raise RuntimeError("429 RESOURCE_EXHAUSTED GenerateRequestsPerMinutePerProjectPerModel")

    import google.genai

    monkeypatch.setattr(google.genai, "Client", FakeClient)
    c = llm_mod.KeyedClient(["k1", "k2"], 1000)
    with pytest.raises(RuntimeError):
        c.generate_content(model="m", contents="x")
    assert c.index == 0
