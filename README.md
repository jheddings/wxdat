# wxdat #

[![PyPI](https://img.shields.io/pypi/v/wxdat.svg)](https://pypi.org/project/wxdat)
[![LICENSE](https://img.shields.io/github/license/jheddings/wxdat)](LICENSE)
[![Style](https://img.shields.io/badge/style-black-black)](https://github.com/ambv/black)

A general purpose weather data recorder & explorer.

![dashboard](docs/images/dashboard.png)

While the primary purpose of this library is to record weather data, it can also be
used as a framework for collecting weather information in other apps.

## Installation ##

Install the published package using pip:

```shell
pip3 install wxdat
```

This project uses `uv` to manage dependencies and a local virtual environment.  To
get started, clone the repository and install the dependencies with the following:

```shell
uv sync
```

## Usage ##

Run the module and tell it which config file to use.

```shell
python3 -m wxdat --config wxdat.yaml
```

If you are using `uv` to manage the virtual environment, use the following:

```shell
uv run python -m wxdat --config wxdat.yaml
```

## Configuration ##

The configuration file is a YAML document with a list of stations to export.  See the
included default file for more details.

All stations have the following configuration values:
* name - must be unique
* type - the supported station type

### Environment Variables ###

String values in the configuration file can reference environment variables using the
`${NAME}` syntax.  References are substituted when the configuration is loaded:

```yaml
database: "postgresql://${WXDAT_DB_USER}:${WXDAT_DB_PASSWORD}@postgres.data/wxdat"

stations:
  - name: home
    provider: AmbientWeather
    app_key: "${AMBIENT_APP_KEY}"
    user_key: "${AMBIENT_USER_KEY}"
    device_id: "AA:BB:CC:DD:EE:FF"
```

* `NAME` must start with a letter or underscore, followed by letters, digits or underscores.
* Only values are expanded, never keys.
* If a referenced variable is not set, startup fails with an error naming the variable
  and the location in the file.  A variable that is set but empty is replaced with an
  empty string.
* In a value that contains `${`, `$$` produces a literal `$`; for example, `$${NAME}`
  produces the text `${NAME}`.  Values that do not contain `${` are used exactly as
  written.
* `WXDAT_DATABASE_URL` still overrides `database` entirely.  When it is set, the
  `database` value in the file is not expanded, so it may reference unset variables.
* Substituted values are inserted as-is.  A password with URL-reserved characters
  (such as `@`, `/` or `:`) must be URL-encoded in the environment variable, or the
  whole URL supplied through `WXDAT_DATABASE_URL`.

## Supported Stations ##

Eventually, I'd like to add local stations, not just online sources.  Please see
the example configuration file for details on each provider.

* AccuWeather
* Ambient Weather Network
* OpenWeatherMap
* National Weather Service (NOAA)
* Weather Underground

## Unit Conversion ##

`wxdat` also includes a limited set of conversion helpers for working with units.  In
general, the pattern for using them is:

```python
from wxdat import units

# convert 100.0 from celsius to fahrenheit
temp = units.degC(100).degf
```

## Contributing ##

To submit a new issue, please visit the [Issues](https://github.com/jheddings/wxdat/issues)
page.

If you are unsure where to start, create a post in the
[Discussions](https://github.com/jheddings/wxdat/discussions) area.

Additionally, [Pull Requests](https://github.com/jheddings/wxdat/pulls) are welcome.
