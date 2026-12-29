"""Configuration loading, separated from application logic.

Precedence (highest wins):
    1. Explicit keyword overrides passed to ``load_config``
    2. Environment variables (prefixed ``ODYSSEUS_``)
    3. YAML config file (default: ``config/default.yaml``)
    4. Built-in defaults on the pydantic models below

No secrets live in this module or in the shipped YAML. Real credentials
are supplied only via environment variables at deploy time (see
``config/.env.example``).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, Field, PrivateAttr, ValidationError, field_validator, model_validator

from odysseus.exceptions import ConfigError

ENV_PREFIX = "ODYSSEUS_"
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "default.yaml"


_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

# Upper bound for request timeouts (one day). An infinite or astronomically
# large value overflows the socket layer, so every request would fail.
_MAX_TIMEOUT_SECONDS = 86400

# Upper bound for retries after the first attempt. A slow or failing server is
# tried this many more times before the fallback answers, so a huge value means
# the fallback is in practice never reached.
_MAX_RETRIES = 100


def _reject_impossible_path(value: str, name: str) -> None:
    # A null byte (YAML "\\0") or an unpaired surrogate ("\\ud800") can be
    # written in a config file but not in a file name; opening such a path
    # raises a raw ValueError rather than OSError.
    # "surrogateescape" lets through the stand-ins for non-UTF-8 bytes in a
    # POSIX environment variable, and behaves the same on every platform.
    error = ValueError(f"{name} contains a character that a file name cannot hold")
    if "\0" in value:
        raise error
    try:
        value.encode("utf-8", "surrogateescape")
    except UnicodeEncodeError:
        raise error from None


class ModelProviderConfig(BaseModel):
    """Configuration for the replaceable model-provider layer (F003)."""

    provider: str = Field(
        default="echo",
        description="Which provider implementation to use: 'echo', 'ollama', or a custom key.",
    )
    base_url: str = Field(
        default="http://localhost:11434",
        description="Base URL for a local model server (e.g. Ollama).",
    )
    model_name: str = Field(default="llama3", description="Model identifier to request.")
    timeout_seconds: float = Field(default=10.0, gt=0, le=_MAX_TIMEOUT_SECONDS)
    max_retries: int = Field(default=1, ge=0, le=_MAX_RETRIES)

    @field_validator("base_url")
    @classmethod
    def _base_url_is_http(cls, value: str) -> str:
        # A malformed endpoint (no scheme, ftp://, empty host) would otherwise
        # only fail at request time, deep inside the provider.
        try:
            parsed = urlparse(value.strip())
        except ValueError:
            # Its message can quote the whole netloc, password included.
            raise ValueError("model.base_url is not a valid URL") from None
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("model.base_url must be an http(s) URL with a host")
        if parsed.username is not None or parsed.password is not None:
            # base_url is echoed in diagnostics/audit output; credentials
            # embedded in it would leak there and into the config file.
            raise ValueError("model.base_url must not embed credentials (user:pass@host)")
        try:
            port = parsed.port  # raises for a non-numeric or out-of-range port
        except ValueError:
            port = 0
        if port == 0:
            # The HTTP client reads port 0 as "no port" and connects to the
            # scheme's default instead of the address that was written.
            raise ValueError("model.base_url port must be a number from 1 to 65535")
        if any(c.isspace() for c in parsed.netloc) or ".." in parsed.hostname:
            raise ValueError("model.base_url host is not valid (space or empty label)")
        if "?" in value or "#" in value:
            # API paths are appended to base_url, so they would end up inside
            # the query or fragment and never reach the server.
            raise ValueError("model.base_url must not contain '?' or '#'")
        return value.strip()

    @model_validator(mode="after")
    def _ollama_needs_model_name(self) -> "ModelProviderConfig":
        # A blank model would only fail at request time (HTTP 400 from the
        # server); the echo provider tolerates it, so only check for ollama.
        if self.provider == "ollama" and not self.model_name.strip():
            raise ValueError("model.model_name must not be blank for the ollama provider")
        return self


class MemoryConfig(BaseModel):
    """Configuration for persistent memory + review inbox (F009)."""

    db_path: str = Field(
        default="data/odysseus_memory.sqlite3",
        description=(
            "Path to the SQLite database file. A relative path is resolved "
            "against the process working directory, not the project root."
        ),
    )
    auto_approve_threshold: float | None = Field(
        default=None,
        description=(
            "If set, candidate memories with confidence >= this value may be "
            "auto-approved instead of requiring manual review. None means "
            "every candidate requires manual review (safest default)."
        ),
        ge=0.0,
        le=1.0,
    )
    context_limit: int = Field(
        default=3,
        description=(
            "Maximum number of approved memories the orchestrator adds to the "
            "model prompt for one interaction. 0 means approved memory is "
            "never added to the prompt (it is still stored and reviewable)."
        ),
        ge=0,
        le=50,
    )

    @field_validator("db_path")
    @classmethod
    def _db_path_names_a_file(cls, value: str) -> str:
        # Blank means the working directory itself (or a file named only with
        # spaces), and ":memory:" gives a new empty database on every
        # connection, so neither can hold memories.
        if value.strip() in ("", ":memory:"):
            raise ValueError("memory.db_path must be a file path, not blank or ':memory:'")
        _reject_impossible_path(value, "memory.db_path")
        return value

    @field_validator("context_limit", mode="before")
    @classmethod
    def _context_limit_is_a_whole_number(cls, value: Any) -> Any:
        # pydantic would otherwise read YAML ``true`` as 1 and ``2.0`` as 2;
        # a count that is not written as a whole number is a mistake.
        if isinstance(value, (bool, float)):
            raise ValueError("memory.context_limit must be a whole number")
        return value


class HealthConfig(BaseModel):
    """Configuration for system health & diagnostics (F073)."""

    disk_warn_percent: float = Field(default=85.0, ge=0, le=100)
    disk_critical_percent: float = Field(default=95.0, ge=0, le=100)
    model_check_timeout_seconds: float = Field(default=3.0, gt=0, le=_MAX_TIMEOUT_SECONDS)
    ram_warn_available_percent: float = Field(default=15.0, ge=0, le=100)
    ram_critical_available_percent: float = Field(default=5.0, ge=0, le=100)
    gpu_vram_warn_free_percent: float = Field(default=5.0, ge=0, le=100)
    pending_review_warn_count: int = Field(default=100, ge=1)

    @model_validator(mode="after")
    def _thresholds_are_ordered(self) -> "HealthConfig":
        # Inverted thresholds would make the WARNING band unreachable and
        # silently mislead operators, so reject them at load time.
        if self.disk_warn_percent > self.disk_critical_percent:
            raise ValueError("health.disk_warn_percent must be <= disk_critical_percent")
        if self.ram_warn_available_percent < self.ram_critical_available_percent:
            raise ValueError(
                "health.ram_warn_available_percent must be >= ram_critical_available_percent"
            )
        return self


class IdentityConfig(BaseModel):
    """Configuration for the central Jarvis identity/orchestration layer (F001)."""

    name: str = Field(default="Jarvis")
    persona: str = Field(
        default="A private, local-first assistant foundation for the Odysseus project."
    )
    allow_external_providers: bool = Field(
        default=False,
        description=(
            "Explicit permission gate: if False, orchestration must not route "
            "requests to any non-local/external model provider, even if one "
            "is configured."
        ),
    )


class OdysseusConfig(BaseModel):
    """Top-level configuration object for the whole system."""

    identity: IdentityConfig = Field(default_factory=IdentityConfig)
    model: ModelProviderConfig = Field(default_factory=ModelProviderConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    health: HealthConfig = Field(default_factory=HealthConfig)
    log_level: str = Field(default="INFO")
    audit_log_path: str = Field(
        default="data/audit.log",
        description=(
            "File the audit trail is appended to. A relative path is resolved "
            "against the process working directory (same as memory.db_path)."
        ),
    )

    # Names found in the config file or environment that match no setting and
    # were therefore ignored (set by ``load_config``; not part of the schema).
    _unrecognised_keys: tuple[str, ...] = PrivateAttr(default=())

    @property
    def unrecognised_keys(self) -> tuple[str, ...]:
        """Config names that were given but match no setting (F001/F073).

        Unknown names are ignored, not rejected, so a misspelt key
        (``model.provder``) leaves the default in force. They are kept here so
        diagnostics can say so. Empty for a config not built by ``load_config``.
        """
        return self._unrecognised_keys

    @field_validator("audit_log_path")
    @classmethod
    def _audit_log_path_is_set(cls, value: str) -> str:
        # A blank path would silently switch the audit trail to stderr-only
        # (not persisted); make turning persistence off impossible by typo.
        if not value.strip():
            raise ValueError("audit_log_path must not be blank")
        _reject_impossible_path(value, "audit_log_path")
        return value.strip()

    @field_validator("log_level")
    @classmethod
    def _log_level_is_known(cls, value: str) -> str:
        # An unknown level would otherwise surface as a raw ValueError from
        # logging.setLevel at CLI start-up; reject it at load time instead.
        normalised = value.strip().upper()
        if normalised not in _LOG_LEVELS:
            raise ValueError(f"log_level must be one of {', '.join(_LOG_LEVELS)}")
        return normalised


# Top-level fields that are plain values rather than sections; these take a
# single-segment env override (ODYSSEUS_<FIELD>) instead of SECTION__FIELD.
_TOP_LEVEL_SCALAR_FIELDS = frozenset({"log_level", "audit_log_path"})


def _section_fields() -> dict[str, frozenset[str]]:
    """Field names of every section (a top-level field that is itself a model)."""
    sections: dict[str, frozenset[str]] = {}
    for name, info in OdysseusConfig.model_fields.items():
        model = info.annotation
        if isinstance(model, type) and issubclass(model, BaseModel):
            sections[name] = frozenset(model.model_fields)
    return sections


def _unrecognised_keys(file_data: dict[str, Any], environ: Any) -> tuple[str, ...]:
    """Names in the config file / environment that match no setting.

    File keys are given as ``section.field`` (or the bare top-level name).
    An environment variable is listed, by its own name, only when it names a
    real section and an unknown field (``ODYSSEUS_MODEL__PROVDER``): other
    ``ODYSSEUS_*`` variables may belong to something else and stay ignored
    without comment. Never raises; values are not looked at beyond their type.
    """
    sections = _section_fields()
    found: list[str] = []
    for key, value in file_data.items():
        if key not in OdysseusConfig.model_fields:
            found.append(str(key))
        elif key in sections and isinstance(value, dict):
            found.extend(f"{key}.{sub}" for sub in value if sub not in sections[key])
    for name in sorted(environ):
        if not name.startswith(ENV_PREFIX):
            continue
        path = name[len(ENV_PREFIX) :].lower().split("__")
        if len(path) == 2 and path[0] in sections and path[1] not in sections[path[0]]:
            found.append(name)
    return tuple(found)


class _NoDuplicateKeysLoader(yaml.SafeLoader):
    """``SafeLoader`` that rejects a key written twice in the same mapping.

    PyYAML keeps only the last one, so a second ``memory:`` section would
    silently discard every setting in the first. The check runs on the
    document as written, so overriding a key taken in by ``<<`` is allowed.
    """

    def compose_mapping_node(self, anchor: str | None) -> yaml.MappingNode:
        node = super().compose_mapping_node(anchor)
        seen: set[tuple[str, str]] = set()
        for key, _ in node.value:
            if not isinstance(key, yaml.ScalarNode) or key.tag == "tag:yaml.org,2002:merge":
                continue
            if (key.tag, key.value) in seen:
                raise yaml.composer.ComposerError(
                    None, None, f"duplicate key {key.value!r}", key.start_mark
                )
            seen.add((key.tag, key.value))
        return node


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.load(fh, Loader=_NoDuplicateKeysLoader) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"Could not parse YAML config at {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        # Windows editors and shells can save UTF-16 or a legacy code page.
        raise ConfigError(
            f"Config at {path} is not UTF-8 text. Save the file with UTF-8 encoding."
        ) from exc
    except ValueError as exc:
        # PyYAML lets this through for e.g. an unquoted date with month 13.
        raise ConfigError(f"Could not parse YAML config at {path}: {exc}") from exc
    except RecursionError as exc:
        raise ConfigError(f"Could not parse YAML config at {path}: nested too deeply") from exc
    except OSError as exc:
        raise ConfigError(f"Could not read config at {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"Config at {path} must be a mapping at the top level.")
    return data


def _apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
    """Apply ``ODYSSEUS_SECTION__FIELD=value`` environment overrides.

    Example: ``ODYSSEUS_MODEL__PROVIDER=ollama`` overrides ``model.provider``.
    Top-level scalar fields have no section: ``ODYSSEUS_LOG_LEVEL=DEBUG``
    overrides ``log_level`` (likewise ``ODYSSEUS_AUDIT_LOG_PATH``). A single-segment name that is a section (e.g.
    ``ODYSSEUS_MODEL``) is ignored, as are unknown names.
    """
    data = dict(data)
    for key, value in os.environ.items():
        if not key.startswith(ENV_PREFIX):
            continue
        path = key[len(ENV_PREFIX) :].lower().split("__")
        if len(path) == 1 and path[0] in _TOP_LEVEL_SCALAR_FIELDS:
            data[path[0]] = value
            continue
        if len(path) != 2:
            continue
        section, field = path
        data.setdefault(section, {})
        if not isinstance(data[section], dict):
            continue
        data[section] = dict(data[section])
        data[section][field] = value
    return data


def load_config(
    path: str | Path | None = None,
    overrides: dict[str, Any] | None = None,
) -> OdysseusConfig:
    """Load configuration from YAML + environment, with optional overrides.

    A missing *default* file (or an empty file, or a top-level name with no
    value) just means "use the defaults". An explicitly given ``path`` that does not exist is a
    ``ConfigError`` (a typo'd path must not silently fall back to
    defaults). Also raises ``ConfigError`` for malformed YAML or values
    that fail validation, and for a key written twice in one YAML mapping.
    """
    yaml_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if path is not None and not yaml_path.is_file():
        problem = "path is not a file" if yaml_path.exists() else "file not found"
        raise ConfigError(f"Config {problem}: {yaml_path}")
    data = _read_yaml(yaml_path)
    unrecognised = _unrecognised_keys(data, os.environ)
    # A name with no value (``model:`` with every key under it commented out)
    # is YAML null: treat it as not given, so the defaults apply and
    # environment overrides for that section still work.
    data = {k: v for k, v in data.items() if v is not None}
    data = _apply_env_overrides(data)
    if overrides:
        for name, value in overrides.items():
            if not isinstance(value, dict):
                data[name] = value  # a top-level setting such as log_level
            elif isinstance(data.get(name, {}), dict):
                data[name] = {**data.get(name, {}), **value}
            # Otherwise the file gave a section that is not a mapping: leave
            # it for validation below to reject.
    try:
        config = OdysseusConfig.model_validate(data)
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_url=False)
        # ("model",) covers the whole section written as a bare URL string.
        if any(e["loc"] in (("model",), ("model", "base_url")) for e in errors):
            # pydantic's own text repeats the rejected value, and a URL can
            # carry a password. List the problems without any input values,
            # and drop the cause so a traceback cannot show them either.
            problems = "; ".join(
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in errors
            )
            raise ConfigError(f"Invalid configuration: {problems}") from None
        raise ConfigError(f"Invalid configuration: {exc}") from exc
    config._unrecognised_keys = unrecognised
    return config
