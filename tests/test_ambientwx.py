"""Unit tests for the Ambient Weather provider."""

import os

import pytest

from wxdat.providers import ambientwx


@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_query_parameters": ["apiKey", "applicationKey"],
    }


# The station replays its cassette with no network and no key: the key is filtered out of the
# recorded request, so any value matches.  A key from the environment is used only when
# re-recording (`just record`).
RECORDED_DEVICE_ID = "98:CD:AC:22:F4:07"


@pytest.fixture(scope="function")
def station():
    """Return the Ambient Weather station recorded in the cassette."""

    yield ambientwx.Station(
        "Ambient Weather Test Station",
        app_key=os.getenv("AMBIENT_WX_APP_KEY", "recorded"),
        user_key=os.getenv("AMBIENT_WX_USER_KEY", "recorded"),
        device_id=RECORDED_DEVICE_ID,
    )


@pytest.mark.vcr()
def test_ambientwx_bad_api_key():
    """Verify bad Ambient Weather keys return properly."""

    station = ambientwx.Station(
        "Invalid Key",
        app_key="xyz123",
        user_key="456pqd",
        device_id="eb:8d:60:8a:33:e7",
    )

    assert station.observe is None


@pytest.mark.vcr()
def test_ambientwx_conditions(station: ambientwx.Station):
    """Test current conditions from Ambient Weather."""

    conditions = station.observe

    assert conditions is not None
    assert conditions.timestamp is not None
