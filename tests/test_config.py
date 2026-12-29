from __future__ import annotations

import traceback
import os
from pathlib import Path

import pytest

from odysseus.config import OdysseusConfig, load_config
from odysseus.exceptions import ConfigError


def test_defaults_with_empty_file(tmp_path):
    empty = tmp_path / "empty.yaml"
    empty.write_text("")
    config = load_config(empty)
    assert config.identity.name == "Jarvis"
    assert config.model.provider == "echo"
    assert config.memory.auto_approve_threshold is None


def test_loads_yaml_file(tmp_path):
    path = tmp_path / "custom.yaml"
    path.write_text("identity:\n  name: TestBot\nmodel:\n  provider: ollama\n")
    config = load_config(path)
    assert config.identity.name == "TestBot"
    assert config.model.provider == "ollama"


def test_env_override(tmp_path, monkeypatch):
    path = tmp_path / "custom.yaml"
    path.write_text("model:\n  provider: echo\n")
    monkeypatch.setenv("ODYSSEUS_MODEL__PROVIDER", "ollama")
    config = load_config(path)
    assert config.model.provider == "ollama"


def test_explicit_overrides_win(tmp_path, monkeypatch):
    path = tmp_path / "custom.yaml"
    path.write_text("model:\n  provider: echo\n")
    monkeypatch.setenv("ODYSSEUS_MODEL__PROVIDER", "ollama")
    config = load_config(path, overrides={"model": {"provider": "echo"}})
    assert config.model.provider == "echo"


def test_malformed_yaml_raises(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("identity: [this is: not, valid")
    with pytest.raises(ConfigError):
        load_config(path)


def test_non_mapping_yaml_raises(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- a\n- b\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_invalid_value_raises(tmp_path):
    path = tmp_path / "bad_value.yaml"
    path.write_text("memory:\n  auto_approve_threshold: 5.0\n")  # out of 0..1 range
    with pytest.raises(ConfigError):
        load_config(path)


def test_inverted_health_thresholds_are_rejected(tmp_path):
    bad_disk = tmp_path / "disk.yaml"
    bad_disk.write_text("health:\n  disk_warn_percent: 95\n  disk_critical_percent: 85\n")
    with pytest.raises(ConfigError):
        load_config(bad_disk)
    bad_ram = tmp_path / "ram.yaml"
    bad_ram.write_text(
        "health:\n  ram_warn_available_percent: 5\n  ram_critical_available_percent: 15\n"
    )
    with pytest.raises(ConfigError):
        load_config(bad_ram)


def test_unknown_log_level_is_rejected_and_known_is_normalised(tmp_path):
    bad = tmp_path / "level.yaml"
    bad.write_text("log_level: LOUD\n")
    with pytest.raises(ConfigError):
        load_config(bad)
    good = tmp_path / "ok.yaml"
    good.write_text("log_level: debug\n")
    assert load_config(good).log_level == "DEBUG"


@pytest.mark.parametrize("url", ["localhost:11434", "ftp://localhost", "http://", ""])
def test_malformed_model_base_url_is_rejected(tmp_path, url):
    bad = tmp_path / "url.yaml"
    bad.write_text(f"model:\n  base_url: '{url}'\n")
    with pytest.raises(ConfigError):
        load_config(bad)
    good = tmp_path / "ok.yaml"
    good.write_text("model:\n  base_url: ' http://127.0.0.1:11434 '\n")
    assert load_config(good).model.base_url == "http://127.0.0.1:11434"


def test_explicit_missing_config_path_is_an_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "typo.yaml")
    # The default path stays optional.
    assert load_config() is not None


def test_ollama_provider_rejects_blank_model_name(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("model:\n  provider: ollama\n  model_name: '  '\n")
    with pytest.raises(ConfigError):
        load_config(bad)
    ok = tmp_path / "ok.yaml"
    ok.write_text("model:\n  provider: echo\n  model_name: ''\n")
    assert load_config(ok).model.provider == "echo"


def test_model_base_url_rejects_embedded_credentials(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("model:\n  base_url: 'http://user:secret@127.0.0.1:11434'\n")
    with pytest.raises(ConfigError):
        load_config(bad)
    ok = tmp_path / "ok.yaml"
    ok.write_text("model:\n  base_url: 'http://127.0.0.1:11434'\n")
    assert load_config(ok).model.base_url == "http://127.0.0.1:11434"


def test_env_override_top_level_log_level(tmp_path, monkeypatch):
    # config/.env.example documents ODYSSEUS_LOG_LEVEL; it must not be ignored.
    path = tmp_path / "custom.yaml"
    path.write_text("log_level: INFO\n")
    monkeypatch.setenv("ODYSSEUS_LOG_LEVEL", "debug")
    assert load_config(path).log_level == "DEBUG"
    monkeypatch.setenv("ODYSSEUS_LOG_LEVEL", "nonsense")
    with pytest.raises(ConfigError):
        load_config(path)


def test_env_single_segment_section_name_is_ignored(tmp_path, monkeypatch):
    # ODYSSEUS_MODEL must not replace the whole model section with a string.
    path = tmp_path / "custom.yaml"
    path.write_text("model:\n  provider: echo\n")
    monkeypatch.setenv("ODYSSEUS_MODEL", "ollama")
    assert load_config(path).model.provider == "echo"


def test_audit_log_path_default_file_env_and_blank(tmp_path, monkeypatch):
    assert load_config().audit_log_path == "data/audit.log"  # unchanged default
    custom = tmp_path / "audit.yaml"
    custom.write_text("audit_log_path: ' logs/trail.log '\n")
    assert load_config(custom).audit_log_path == "logs/trail.log"
    blank = tmp_path / "blank.yaml"
    blank.write_text("audit_log_path: '  '\n")
    with pytest.raises(ConfigError):
        load_config(blank)
    monkeypatch.setenv("ODYSSEUS_AUDIT_LOG_PATH", "elsewhere/audit.log")
    assert load_config(custom).audit_log_path == "elsewhere/audit.log"


def test_memory_context_limit_defaults_to_three_and_is_overridable(tmp_path, monkeypatch):
    empty = tmp_path / "empty.yaml"
    empty.write_text("")
    assert load_config(empty).memory.context_limit == 3

    path = tmp_path / "custom.yaml"
    path.write_text("memory:\n  context_limit: 5\n")
    assert load_config(path).memory.context_limit == 5

    # Environment values arrive as strings and still have to validate.
    monkeypatch.setenv("ODYSSEUS_MEMORY__CONTEXT_LIMIT", "0")
    assert load_config(path).memory.context_limit == 0


@pytest.mark.parametrize("value", ["-1", "51", "many", "true", "2.5", "2.0"])
def test_memory_context_limit_rejects_unusable_values(tmp_path, value):
    path = tmp_path / "bad.yaml"
    path.write_text(f"memory:\n  context_limit: {value}\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_misspelt_keys_in_the_config_file_are_recorded(tmp_path):
    path = tmp_path / "typo.yaml"
    path.write_text(
        "model:\n  provder: ollama\n  timeout_seconds: 5\nmemroy:\n  context_limit: 0\n"
        "log_level: DEBUG\n"
    )
    config = load_config(path)
    # Still ignored (not an error), so the defaults are in force ...
    assert config.model.provider == "echo"
    assert config.memory.context_limit == 3
    # ... but no longer silently: the names are kept for diagnostics.
    assert config.unrecognised_keys == ("model.provder", "memroy")


def test_misspelt_field_in_an_environment_override_is_recorded(tmp_path, monkeypatch):
    path = tmp_path / "empty.yaml"
    path.write_text("")
    monkeypatch.setenv("ODYSSEUS_MODEL__PROVDER", "ollama")
    monkeypatch.setenv("ODYSSEUS_MODEL__MODEL_NAME", "phi3")  # a real setting
    # Not a section of this config: may belong to something else, not reported.
    monkeypatch.setenv("ODYSSEUS_HOME__DIR", "/somewhere")
    monkeypatch.setenv("ODYSSEUS_MODEL", "x")
    config = load_config(path)
    assert config.model.model_name == "phi3"
    assert config.unrecognised_keys == ("ODYSSEUS_MODEL__PROVDER",)


def test_shipped_default_config_has_no_unrecognised_keys(monkeypatch):
    for name in list(os.environ):
        if name.startswith("ODYSSEUS_"):
            monkeypatch.delenv(name)
    assert load_config().unrecognised_keys == ()


def test_config_built_in_code_has_no_unrecognised_keys():
    from odysseus.config import OdysseusConfig

    assert OdysseusConfig().unrecognised_keys == ()


@pytest.mark.parametrize(
    "content, expected",
    [
        ("log_level: INFO\n# caf\u00e9\n".encode("cp1252"), "not UTF-8"),
        ("log_level: INFO\n".encode("utf-16"), "not UTF-8"),
        (b"log_level: 2026-13-45\n", "Could not parse YAML"),
    ],
)
def test_undecodable_config_file_is_a_config_error(tmp_path, content, expected):
    path = tmp_path / "config.yaml"
    path.write_bytes(content)
    with pytest.raises(ConfigError, match=expected):
        load_config(path)


def test_unreadable_config_file_is_a_config_error(tmp_path, monkeypatch):
    path = tmp_path / "config.yaml"
    path.write_text("log_level: INFO\n", encoding="utf-8")

    def deny(*args, **kwargs):
        raise PermissionError("access denied")

    monkeypatch.setattr(Path, "open", deny)
    with pytest.raises(ConfigError, match="Could not read config"):
        load_config(path)


@pytest.mark.parametrize("name", [*OdysseusConfig.model_fields])
def test_name_with_no_value_uses_the_default(tmp_path, name):
    # e.g. a section header whose keys are all commented out
    path = tmp_path / "config.yaml"
    path.write_text(f"{name}:\n  # nothing set here\n", encoding="utf-8")

    config = load_config(path)

    assert getattr(config, name) == getattr(OdysseusConfig(), name)


def test_env_override_applies_to_a_section_with_no_value(tmp_path, monkeypatch):
    path = tmp_path / "config.yaml"
    path.write_text("model:\n", encoding="utf-8")
    monkeypatch.setenv("ODYSSEUS_MODEL__PROVIDER", "ollama")

    assert load_config(path).model.provider == "ollama"


@pytest.mark.parametrize(
    "section, field",
    [("model", "timeout_seconds"), ("health", "model_check_timeout_seconds")],
)
@pytest.mark.parametrize("value", [".inf", "1.0e+300", "86401"])
def test_timeout_too_large_for_a_socket_is_rejected(tmp_path, section, field, value):
    path = tmp_path / "config.yaml"
    path.write_text(f"{section}:\n  {field}: {value}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match=field):
        load_config(path)


def test_one_day_timeout_is_accepted(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(
        "model:\n  timeout_seconds: 86400\nhealth:\n  model_check_timeout_seconds: 86400\n",
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.model.timeout_seconds == 86400
    assert config.health.model_check_timeout_seconds == 86400


@pytest.mark.parametrize("value", ["", "   ", ":memory:"])
def test_db_path_that_cannot_hold_memories_is_rejected(tmp_path, value):
    path = tmp_path / "c.yaml"
    path.write_text(f"memory:\n  db_path: '{value}'\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="memory.db_path"):
        load_config(path)


def test_blank_db_path_from_environment_is_rejected(monkeypatch):
    monkeypatch.setenv("ODYSSEUS_MEMORY__DB_PATH", "")
    with pytest.raises(ConfigError, match="memory.db_path"):
        load_config()


@pytest.mark.parametrize("value", ["101", "1000000000"])
def test_max_retries_that_would_keep_the_fallback_waiting_is_rejected(tmp_path, value):
    path = tmp_path / "c.yaml"
    path.write_text(f"model:\n  max_retries: {value}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="max_retries"):
        load_config(path)


def test_largest_accepted_max_retries(tmp_path):
    path = tmp_path / "c.yaml"
    path.write_text("model:\n  max_retries: 100\n", encoding="utf-8")
    assert load_config(path).model.max_retries == 100


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:99999",
        "http://127.0.0.1:abc",
        "http://127.0.0.1:0",  # the HTTP client silently uses port 80 instead
        "http://127.0.0.1 :11434",
        "http://a..b:11434",
        "http://localhost:11434?key=1",
        "http://localhost:11434?",
        "http://localhost:11434#x",
        "http://localhost:11434/#",
    ],
)
def test_unusable_model_base_url_is_rejected(url):
    with pytest.raises(ConfigError, match="model.base_url"):
        load_config(overrides={"model": {"base_url": url}})


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        "http://localhost.:11434",
        "http://127.0.0.1:65535",
        "http://[::1]:11434",
        "https://localhost:11434/ollama/",
    ],
)
def test_usable_model_base_url_is_accepted(url):
    assert load_config(overrides={"model": {"base_url": url}}).model.base_url == url


@pytest.mark.parametrize(
    "url",
    [
        "http://bob:hunter2@localhost:11434",
        "bob:hunter2@localhost:11434",
        "ftp://bob:hunter2@localhost",
        # urlparse itself refuses this one and quotes the whole netloc
        "http://bob:hunter2@local\uff03host",
    ],
)
def test_rejected_base_url_never_echoes_its_password(tmp_path, url):
    config_path = tmp_path / "config.yaml"
    config_path.write_text(f"model:\n  base_url: '{url}'\n", encoding="utf-8")
    with pytest.raises(ConfigError) as excinfo:
        load_config(config_path)
    message = str(excinfo.value)
    assert "model.base_url" in message
    assert "hunter2" not in message
    # A printed traceback must not carry it either.
    assert "hunter2" not in "".join(traceback.format_exception(excinfo.value))


@pytest.mark.parametrize(
    "text",
    [
        # Syntax errors on, or right next to, the line holding the password.
        # These guard existing behaviour: PyYAML quotes no source line when it
        # reads from a file, but does when it is given a string.
        "model:\n  base_url: http://user: s3cretpw@localhost:11434\n",
        'model:\n  base_url: "http://user:s3cretpw@localhost:11434\n',
        'model:\n  base_url: "http://user:s3cretpw@localhost:11434" extra\n',
        "model:\n  base_url: {http://user:s3cretpw@localhost:11434\n",
        # The whole section written as a bare URL.
        "model: http://user:s3cretpw@localhost:11434\n",
    ],
)
def test_unparsable_config_never_echoes_a_password(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError) as excinfo:
        load_config(path)
    shown = "".join(traceback.format_exception(excinfo.value))
    assert "s3cretpw" not in shown


def test_too_deeply_nested_config_file_is_a_config_error(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("a: " + "[" * 20_000 + "]" * 20_000 + "\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="nested too deeply"):
        load_config(path)


@pytest.mark.parametrize(
    "text",
    [
        "memory:\n  context_limit: 5\nmemory:\n  db_path: other.sqlite3\n",
        "model:\n  provider: ollama\n  provider: echo\n",
    ],
)
def test_duplicate_yaml_key_is_rejected(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="duplicate key"):
        load_config(path)


def test_overriding_a_merged_yaml_key_is_not_a_duplicate(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(
        "health: &h\n"
        "  <<: {disk_warn_percent: 50}\n"
        "  disk_warn_percent: 60\n"
        "unused:\n"
        "  <<: *h\n"
        "  disk_warn_percent: 70\n",
        encoding="utf-8",
    )
    assert load_config(path).health.disk_warn_percent == 60


def test_override_of_a_top_level_setting(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("log_level: INFO\n", encoding="utf-8")

    config = load_config(path, overrides={"log_level": "DEBUG", "audit_log_path": "a.log"})

    assert config.log_level == "DEBUG"
    assert config.audit_log_path == "a.log"


def test_override_does_not_hide_a_malformed_section_in_the_file(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("model: echo\n", encoding="utf-8")

    with pytest.raises(ConfigError):
        load_config(path, overrides={"model": {"provider": "echo"}})


@pytest.mark.parametrize("escape", ["\\0", "\\ud800"])
@pytest.mark.parametrize(
    "template, name",
    [('memory:\n  db_path: "a{}b"\n', "memory.db_path"), ('audit_log_path: "a{}b"\n', "audit_log_path")],
)
def test_path_that_no_file_name_can_hold_is_rejected(tmp_path, template, name, escape):
    path = tmp_path / "c.yaml"
    path.write_text(template.format(escape), encoding="utf-8")
    with pytest.raises(ConfigError, match=name):
        load_config(path)


def test_explicit_config_path_that_is_a_directory_says_so(tmp_path):
    with pytest.raises(ConfigError, match="path is not a file"):
        load_config(tmp_path)
