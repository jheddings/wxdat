"""Unit tests for the Weather Underground provider."""

import os

import pytest

from wxdat.providers import wunderground


@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_query_parameters": ["apiKey"],
    }


# The station replays its cassette with no network and no key: the key is filtered out of the
# recorded request, so any value matches.  A key from the environment is used only when
# re-recording (`just record`).
RECORDED_STATION_ID = "KCODENVE549"


@pytest.fixture(scope="function")
def station():
    """Return the Weather Underground station recorded in the cassette."""

    yield wunderground.Station(
        "Weather Underground Test Station",
        api_key=os.getenv("WUNDERGROUND_API_KEY", "recorded"),
        station_id=RECORDED_STATION_ID,
    )


@pytest.mark.vcr()
def test_wunderground_bad_api_key():
    """Verify bad Weather Underground key returns properly.""" ""

    station = wunderground.Station(
        "Invalid Key",
        api_key="mymadeupapikeythatshouldnotwork",
        station_id="KCODENVE549",
    )

    assert station.observe is None


@pytest.mark.vcr()
def test_wunderground_conditions(station: wunderground.Station):
    """Test current conditions from Weather Underground."""

    conditions = station.observe

    assert conditions is not None
    assert conditions.timestamp is not None


def test_wunderground_solar_radiation_field():
    """Verify the solar radiation field matches the API spelling."""

    observation = wunderground.API_Observation.model_validate(
        {
            "stationID": "KCODENVE549",
            "solarRadiation": 512.3,
        }
    )

    assert observation.solarRadiation == 512.3
