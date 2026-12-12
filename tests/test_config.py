"""Tests for configuration loading and environment reference expansion."""

import logging

import pytest

from wxdat.config import AmbientWeatherConfig, AppConfig, ConfigError, expand_env_refs


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch):
    monkeypatch.delenv("WXDAT_DATABASE_URL", raising=False)

    # load() reconfigures logging globally (disabling existing loggers); keep that out of
    # other tests
    monkeypatch.setattr(
        AppConfig, "_configure_logging", classmethod(lambda cls, conf: logging.getLogger())
    )


def write_config(tmp_path, text):
    path = tmp_path / "wxdat.yaml"
    path.write_text(text)
    return path


def test_reference_resolves(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_VAR", "secret")

    assert expand_env_refs("${WXDAT_TEST_VAR}") == "secret"
    assert expand_env_refs("a-${WXDAT_TEST_VAR}-b") == "a-secret-b"


def test_database_url_example(monkeypatch, tmp_path):
    monkeypatch.setenv("WXDAT_DB_USER", "wx")
    monkeypatch.setenv("WXDAT_DB_PASSWORD", "p@ss/word")

    path = write_config(
        tmp_path,
        'database: "postgresql://${WXDAT_DB_USER}:${WXDAT_DB_PASSWORD}@postgres.data/wxdat"\n',
    )

    conf = AppConfig.load(path)

    assert conf.database == "postgresql://wx:p@ss/word@postgres.data/wxdat"


def test_empty_variable_substitutes_empty_string(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_EMPTY", "")

    assert expand_env_refs("a${WXDAT_TEST_EMPTY}b") == "ab"


def test_unset_reference_raises(monkeypatch):
    monkeypatch.delenv("WXDAT_TEST_MISSING", raising=False)

    with pytest.raises(ConfigError, match="WXDAT_TEST_MISSING") as exc:
        expand_env_refs({"stations": [{"app_key": "${WXDAT_TEST_MISSING}"}]})

    assert "stations[0].app_key" in str(exc.value)


def test_unset_reference_is_value_error(monkeypatch):
    monkeypatch.delenv("WXDAT_TEST_MISSING", raising=False)

    with pytest.raises(ValueError):
        expand_env_refs({"database": "${WXDAT_TEST_MISSING}"})


def test_unset_reference_fails_load(monkeypatch, tmp_path):
    monkeypatch.delenv("WXDAT_TEST_MISSING", raising=False)
    path = write_config(tmp_path, 'database: "${WXDAT_TEST_MISSING}"\n')

    with pytest.raises(ConfigError, match=r"WXDAT_TEST_MISSING \(at database\)"):
        AppConfig.load(path)


def test_dollar_escape(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_VAR", "secret")

    assert expand_env_refs("$$${WXDAT_TEST_VAR}") == "$secret"
    assert expand_env_refs("cost $$5 ${WXDAT_TEST_VAR}") == "cost $5 secret"


def test_escaped_reference_is_literal(monkeypatch):
    monkeypatch.delenv("X", raising=False)

    assert expand_env_refs("$${X}") == "${X}"


def test_substituted_value_not_reexpanded(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_VAR", "${OTHER}$$")

    assert expand_env_refs("${WXDAT_TEST_VAR}") == "${OTHER}$$"


def test_other_dollars_stay_literal(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_VAR", "v")

    assert expand_env_refs("$a ${WXDAT_TEST_VAR} b$") == "$a v b$"


@pytest.mark.parametrize("value", ["plain", "$", "a$b", "$$", "$$x", "$HOME", "{X}", "cost $5", ""])
def test_no_reference_unchanged(value):
    assert expand_env_refs(value) == value


def test_nested_station_field(monkeypatch, tmp_path):
    monkeypatch.setenv("AMBIENT_APP_KEY", "app-key")
    monkeypatch.setenv("AMBIENT_USER_KEY", "user-key")

    path = write_config(
        tmp_path,
        """
stations:
  - name: home
    provider: AmbientWeather
    app_key: "${AMBIENT_APP_KEY}"
    user_key: "${AMBIENT_USER_KEY}"
    device_id: abc123
""",
    )

    conf = AppConfig.load(path)

    station = conf.stations[0]

    assert isinstance(station, AmbientWeatherConfig)
    assert station.app_key == "app-key"
    assert station.user_key == "user-key"
    assert station.device_id == "abc123"


def test_non_string_values_untouched():
    data = {"a": 1, "b": 2.5, "c": True, "d": None, "e": [1, None, False]}

    assert expand_env_refs(data) == data


def test_keys_not_expanded(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_VAR", "secret")

    assert expand_env_refs({"${WXDAT_TEST_VAR}": "x"}) == {"${WXDAT_TEST_VAR}": "x"}


def test_input_not_mutated(monkeypatch):
    monkeypatch.setenv("WXDAT_TEST_VAR", "secret")
    data = {"a": ["${WXDAT_TEST_VAR}"]}

    assert expand_env_refs(data) == {"a": ["secret"]}
    assert data == {"a": ["${WXDAT_TEST_VAR}"]}


@pytest.mark.parametrize(
    "value",
    ["${", "${UNCLOSED", "a ${} b", "${1X}", "${A-B}", "${ A }", "x${"],
)
def test_malformed_reference_raises(value):
    with pytest.raises(ConfigError) as exc:
        expand_env_refs({"database": value})

    assert "database" in str(exc.value)


def test_malformed_reference_quotes_reference():
    with pytest.raises(ConfigError) as exc:
        expand_env_refs("a ${1X} b")

    assert "'${1X}'" in str(exc.value)


def test_database_url_env_overrides_file(monkeypatch, tmp_path):
    monkeypatch.setenv("WXDAT_DATABASE_URL", "sqlite:///override.db")
    path = write_config(tmp_path, "database: sqlite:///file.db\n")

    assert AppConfig.load(path).database == "sqlite:///override.db"


def test_database_url_env_precedes_unset_reference(monkeypatch, tmp_path):
    monkeypatch.delenv("WXDAT_TEST_MISSING", raising=False)
    monkeypatch.setenv("WXDAT_DATABASE_URL", "sqlite:///override.db")
    path = write_config(tmp_path, 'database: "${WXDAT_TEST_MISSING}"\n')

    assert AppConfig.load(path).database == "sqlite:///override.db"


def test_database_url_env_value_not_expanded(monkeypatch, tmp_path):
    monkeypatch.setenv("WXDAT_DATABASE_URL", "postgresql://u:${NOT_EXPANDED}@host/db")
    path = write_config(tmp_path, "database: sqlite:///file.db\n")

    assert AppConfig.load(path).database == "postgresql://u:${NOT_EXPANDED}@host/db"


def test_other_fields_expanded_when_database_url_set(monkeypatch, tmp_path):
    monkeypatch.setenv("WXDAT_DATABASE_URL", "sqlite:///override.db")
    monkeypatch.delenv("WXDAT_TEST_MISSING", raising=False)
    path = write_config(
        tmp_path,
        """
database: "${WXDAT_TEST_MISSING}"
stations:
  - name: home
    provider: NOAA
    station: "${WXDAT_TEST_MISSING}"
""",
    )

    with pytest.raises(ConfigError, match=r"stations\[0\]\.station"):
        AppConfig.load(path)
