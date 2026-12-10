import pytest

from api import main


@pytest.fixture(autouse=True)
def fresh_rate_limits():
    """Every test starts with empty per-address counters (tests apply many times)."""
    main.apply_limiter.reset()
    main.call_limiter.reset()
    yield
    main.apply_limiter.reset()
    main.call_limiter.reset()
