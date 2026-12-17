"""Unit tests for the DataRecorder thread loop."""

import threading
import time
import uuid
from datetime import UTC, datetime

from prometheus_client import REGISTRY

from wxdat.database import CurrentConditions
from wxdat.providers import BaseStation, WeatherProvider
from wxdat.recorder import DataRecorder

INTERVAL = 0.2
WAIT_TIMEOUT = 5.0


class FlakyStation(BaseStation):
    """A station whose first observation raises; later ones succeed."""

    def __init__(self):
        super().__init__(f"flaky-{uuid.uuid4().hex}")

        self.call_times = []
        self.calls = threading.Event()
        self.second_call = threading.Event()

    @property
    def provider(self) -> WeatherProvider:
        return WeatherProvider.NOAA

    @property
    def observe(self) -> CurrentConditions:
        self.call_times.append(time.monotonic())

        if len(self.call_times) == 1:
            self.calls.set()
            raise ValueError("simulated station failure")

        self.second_call.set()
        return CurrentConditions(timestamp=datetime.now(UTC))


class FakeDatabase:
    """Stand-in for WeatherDatabase that remembers what it was asked to save."""

    def __init__(self):
        self.saved = []
        self.saved_event = threading.Event()

    def save(self, obs):
        self.saved.append(obs)
        self.saved_event.set()
        return True


def sample(metric, station):
    """Read the current value of a labelled station counter."""
    value = REGISTRY.get_sample_value(metric, {"station": station.name})
    return 0 if value is None else value


def wait_for(predicate, timeout=WAIT_TIMEOUT):
    """Poll until the predicate is true or the timeout expires."""
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)

    return predicate()


def test_thread_survives_station_exception():
    """A failed reading must not end the thread; later readings are recorded."""
    station = FlakyStation()
    database = FakeDatabase()
    recorder = DataRecorder(station, database, INTERVAL)

    recorder.start()

    try:
        assert station.calls.wait(WAIT_TIMEOUT)
        assert database.saved_event.wait(WAIT_TIMEOUT)
        assert wait_for(lambda: sample("wxdat_station_readings_total", station) >= 1)

        assert recorder.loop_thread.is_alive()
        assert len(database.saved) >= 1
        assert sample("wxdat_station_readings_total", station) >= 1

    finally:
        recorder.stop()


def test_failure_increments_error_counter():
    """One failed reading raises the station error counter by exactly one."""
    station = FlakyStation()
    database = FakeDatabase()
    recorder = DataRecorder(station, database, INTERVAL)

    assert sample("wxdat_station_errors_total", station) == 0

    recorder.start()

    try:
        assert station.calls.wait(WAIT_TIMEOUT)
        assert wait_for(lambda: sample("wxdat_station_errors_total", station) >= 1)
        assert station.second_call.wait(WAIT_TIMEOUT)

        assert sample("wxdat_station_errors_total", station) == 1

    finally:
        recorder.stop()


def test_retry_after_failure_waits_for_interval():
    """The attempt after a failure comes one interval later, not immediately."""
    station = FlakyStation()
    database = FakeDatabase()
    recorder = DataRecorder(station, database, INTERVAL)

    recorder.start()

    try:
        assert station.second_call.wait(WAIT_TIMEOUT)

        gap = station.call_times[1] - station.call_times[0]
        assert gap >= INTERVAL * 0.9

    finally:
        recorder.stop()


def test_stop_after_failure_ends_thread_promptly():
    """stop() ends the thread well within the interval after a failure."""
    interval = 2.0
    station = FlakyStation()
    database = FakeDatabase()
    recorder = DataRecorder(station, database, interval)

    recorder.start()

    try:
        assert station.calls.wait(WAIT_TIMEOUT)
        assert wait_for(lambda: sample("wxdat_station_errors_total", station) >= 1)
        assert recorder.loop_thread.is_alive()

    finally:
        begin = time.monotonic()
        recorder.stop()
        elapsed = time.monotonic() - begin

    assert not recorder.loop_thread.is_alive()
    assert elapsed < interval / 2
