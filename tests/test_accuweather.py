"""Unit tests for the AccuWeather provider."""

import os

import pytest

from wxdat.providers import accuweather


@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_query_parameters": ["apikey"],
    }


# The station replays its cassette with no network and no key: the key is filtered out of the
# recorded request, so any value matches.  A key from the environment is used only when
# re-recording (`just record`).
RECORDED_LOCATION = "2207713"


@pytest.fixture(scope="function")
def station():
    """Return the AccuWeather station recorded in the cassette."""

    yield accuweather.Station(
        "AccuWeather Test Station",
        api_key=os.getenv("ACCUWEATHER_API_KEY", "recorded"),
        location=RECORDED_LOCATION,
    )


@pytest.mark.vcr()
def test_accuweather_bad_api_key():
    """Verify bad AccuWeather key returns properly."""

    station = accuweather.Station("Invalid Key", api_key="12345", location=2626674)

    assert station.observe is None


@pytest.mark.vcr()
def test_accuweather_conditions(station: accuweather.Station):
    """Test current conditions from AccuWeather."""

    conditions = station.observe

    assert conditions is not None
    assert conditions.timestamp is not None
