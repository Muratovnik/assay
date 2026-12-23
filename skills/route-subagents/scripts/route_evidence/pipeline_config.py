"""Client-side routing contract. Runtime choices never enter neutral profiles."""
from __future__ import annotations

import copy
import re
import time
from pathlib import Path
from typing import Any

from .core import ConfigurationProblem, EvidenceError, RetiredConfiguration, epoch, is_reparse, read_document

EFFORT_ORDER = ("low", "medium", "high", "xhigh", "max")
# The launch check is the only mode left; the key stays so a configuration says
# which contract it was written for.
MODES = frozenset({"evidence-only"})
EXPLICIT_ROUTES = frozenset({"require", "off"})
KEYS = frozenset({"mode", "explicit_routes", "unrouted_agents", "host", "inventory_file", "inventory_ttl_hours"})
# Keys of the removed required mode. A configuration that still names one is
# refused with the list instead of the generic unknown-key error.
REMOVED_KEYS = ("state_dir", "agents_dir", "mcp_server", "advisor_route", "profiles", "variants", "baseline",
                "approved_choices", "profile_capabilities", "agent_templates")
UNROUTED_OBJECT_REMOVED = (
    "pipeline.unrouted_agents takes only a list of agent types since schema 5; the object form that mapped a type "
    "to a model was removed because the launch check never used the model. Replace it with the list of its agent "
    "types, for example {} with [] and {\"Explore\": \"inherit\"} with [\"Explore\"]")
AGENT_TYPE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
# Claude Code's built-in agents that stand in for a tool the main conversation lacks. The client
# describes a call to one as ordinary tool use, so it carries no task class.
TOOL_AGENTS = frozenset({"web-fetch"})


def exempt_launch(kind: str, supplied: dict) -> bool:
    """Whether a Claude launch is outside routing by its nature, whatever the configuration says.

    A fork shares its parent's context and settings, a continuation keeps its
    settings and a tool agent stands in for a tool.
    """
    return kind == "fork" or kind in TOOL_AGENTS or bool(supplied.get("resume"))


def tool_agent(supplied: Any) -> bool:
    """Whether a Claude launch input starts a tool agent, which nothing about routing applies to."""
    return isinstance(supplied, dict) and supplied.get("subagent_type") in TOOL_AGENTS
DEFAULT_INVENTORY_TTL_HOURS = 24
MAX_INVENTORY_TTL_HOURS = 720


def invalid_key(key: str, accepted: str) -> ConfigurationProblem:
    """The refusal of one configured value: the key and what it accepts, never the value itself."""
    return ConfigurationProblem(f"routing configuration key {key} must be {accepted}")


def invalid(key: str, accepted: str) -> ConfigurationProblem:
    """The refusal of one `pipeline` value."""
    return invalid_key("pipeline." + key, accepted)


KEY_NAME = re.compile(r"[A-Za-z0-9_.-]{1,40}\Z")


def unknown_keys(keys) -> str:
    """Unknown keys by name, so a misspelling can be found; a key that is not a plain short name is only counted."""
    named = sorted(key for key in keys if isinstance(key, str) and KEY_NAME.match(key))
    other = len(keys) - len(named)
    parts = (["unknown key" + ("s " if len(named) > 1 else " ") + ", ".join(named)] if named else []) + (
        [f"{other} other unknown key" + ("s" if other > 1 else "")] if other else [])
    return " and ".join(parts)


UNROUTED_ACCEPTS = ("a list of at most 64 distinct agent types, each a letter or digit followed by up to 127 "
                    "letters, digits or _ . : -")


def _unrouted(value: Any) -> list[str]:
    """Owner-exempt native agent types: a list of type names, nothing else.

    The launch check only asks whether a type is listed. The object form that
    mapped a type to a model served the removed advisor and was never read
    afterwards, so it is refused as a retired configuration, `{}` included.
    """
    if isinstance(value, dict):
        raise RetiredConfiguration(UNROUTED_OBJECT_REMOVED)
    if not isinstance(value, list) or len(value) > 64 or len(set(map(str, value))) != len(value):
        raise invalid("unrouted_agents", UNROUTED_ACCEPTS)
    for name in value:
        if not isinstance(name, str) or not AGENT_TYPE.fullmatch(name):
            raise invalid("unrouted_agents", UNROUTED_ACCEPTS)
    return list(value)


def removed_keys(raw: Any) -> list[str]:
    """Dotted names of required-mode settings a `pipeline` block still carries."""
    if not isinstance(raw, dict):
        return []
    found = ["pipeline." + key for key in REMOVED_KEYS if key in raw]
    if raw.get("mode") == "required":
        found.insert(0, "pipeline.mode=required")
    return found


def settings(config: dict | None = None) -> dict:
    """Normalized launch-check settings; an absent block is the default check."""
    config = config or {}
    raw = config.get("pipeline", {})
    if not isinstance(raw, dict):
        raise ConfigurationProblem("routing configuration key pipeline must be an object")
    if set(raw) - KEYS:
        raise ConfigurationProblem("routing configuration key pipeline has " + unknown_keys(set(raw) - KEYS)
                                   + "; it accepts only " + ", ".join(sorted(KEYS)))
    value = {"mode": "evidence-only", "unrouted_agents": [], "inventory_file": None,
             "inventory_ttl_hours": DEFAULT_INVENTORY_TTL_HOURS, "host": None,
             "explicit_routes": "require", **copy.deepcopy(raw)}
    from .client_capabilities import host_settings
    value["host"] = host_settings(value["host"])
    if not isinstance(value["mode"], str) or value["mode"] not in MODES:
        raise invalid("mode", " or ".join(f'"{mode}"' for mode in sorted(MODES)))
    # A Claude launch without a model and an effort is refused unless the owner
    # turns that off.
    if not isinstance(value["explicit_routes"], str) or value["explicit_routes"] not in EXPLICIT_ROUTES:
        raise invalid("explicit_routes", '"require" or "off"')
    path = value["inventory_file"]
    if path is not None and (not isinstance(path, str) or not path or not Path(path).is_absolute()):
        raise invalid("inventory_file", "an absolute path or null")
    ttl = value["inventory_ttl_hours"]
    if type(ttl) not in (int, float) or not 1 <= ttl <= MAX_INVENTORY_TTL_HOURS:
        raise invalid("inventory_ttl_hours", f"a number of hours from 1 to {MAX_INVENTORY_TTL_HOURS}")
    value["unrouted_agents"] = _unrouted(value["unrouted_agents"])
    return value


SCHEMA_VERSION = 5
CONFIG_KEYS = frozenset({"schema_version", "client", "preferences", "inventory", "pipeline", "routes"})
# Sections of the removed routing advisor and execution telemetry. A configuration
# that still carries one is refused with the full list, never partly accepted.
REMOVED_SECTIONS = ("advisor", "policy", "telemetry", "task_evidence")
# Optional caller limits. None of them is required to obtain context, and none
# of them removes a candidate; they annotate the context the caller receives.
PREFERENCES = {"quality_loss_pp", "min_score", "max_cost_usd",
               "max_duration_seconds", "allow_stale", "harness"}


def retired_message(removed):
    """One refusal naming every removed key and the schema version to set."""
    remove = ("remove " + ", ".join(removed) + " and ") if removed else ""
    return (f"routing configuration schema {SCHEMA_VERSION} no longer has the routing advisor, required mode "
            f"or execution telemetry; {remove}set schema_version to {SCHEMA_VERSION}")


def owner_document(path: Path, kind: str) -> dict:
    """The object a file the owner wrote holds, or a refusal that names the file and what is wrong with it."""
    file = f"{kind} file {path.name}"
    try:
        config = read_document(path)
    except FileNotFoundError as exc:
        raise ConfigurationProblem(file + " does not exist") from exc
    except OSError as exc:
        raise ConfigurationProblem(file + " could not be read") from exc
    except UnicodeDecodeError as exc:
        raise ConfigurationProblem(file + " is not UTF-8 text") from exc
    except EvidenceError as exc:
        reason, duplicate, key = str(exc).partition("duplicate JSON key: ")
        if duplicate:  # As with an unknown key, only a plain short name is repeated.
            reason += "duplicate JSON key" + (" " + key if KEY_NAME.match(key) else "")
        raise ConfigurationProblem(f"{file}: {reason}") from exc
    if not isinstance(config, dict):
        raise ConfigurationProblem(file + " must hold an object")
    return config


def load_config(path: Path | None):
    """The validated routing configuration, or {} without a path.

    It lives here, not in the evidence service, because the launch hook loads it
    under a short timeout: the service's imports (asyncio, HTTP, process control)
    would cost more than the whole check.
    """
    if path is None:
        return {}
    config = owner_document(path, "routing configuration")
    removed = [key for key in REMOVED_SECTIONS if key in config] + removed_keys(config.get("pipeline"))
    version = config.get("schema_version")
    if removed or (type(version) is int and version < SCHEMA_VERSION):
        raise RetiredConfiguration(retired_message(removed))
    if type(version) is not int or version != SCHEMA_VERSION:
        raise ConfigurationProblem(f"routing configuration requires schema_version={SCHEMA_VERSION}")
    if set(config) - CONFIG_KEYS:
        raise ConfigurationProblem("routing configuration has " + unknown_keys(set(config) - CONFIG_KEYS)
                                   + "; it accepts only " + ", ".join(sorted(CONFIG_KEYS)))
    preferences = config.get("preferences", {})
    if not isinstance(preferences, dict):
        raise invalid_key("preferences", "an object")
    if set(preferences) - PREFERENCES:
        raise ConfigurationProblem("routing configuration key preferences has "
                                   + unknown_keys(set(preferences) - PREFERENCES)
                                   + "; it accepts only " + ", ".join(sorted(PREFERENCES)))
    inventory = config.get("inventory")
    if inventory is not None and (not isinstance(inventory, dict) or set(inventory) != {"available", "observed_at"}):
        raise invalid_key("inventory", "an object with exactly available and observed_at")
    # Validate preferences even before a live inventory is available. The
    # placeholder is validation-only and never eligible for a recommendation.
    from .routing import validate_request
    try:
        validate_request({"client": config.get("client", "unconfigured"), "task_types": ["implementation"],
                          "available": (inventory or {}).get("available", [{"model": "validation-only", "efforts": ["low"]}]),
                          **preferences})
        if inventory:
            epoch(inventory["observed_at"])
    except EvidenceError as exc:
        raise ConfigurationProblem(f"routing configuration client, preferences or inventory: {exc}") from exc
    config["pipeline"] = settings(config)
    if "routes" in config:
        from .route_table import settings as route_settings
        config["routes"] = route_settings(config)
    return config


def configured_inventory(config: dict) -> dict | None:
    """The owner's dated host inventory: a separate file when configured.

    A separate file lets the owner confirm a current inventory without changing
    the policy configuration that hooks and sessions are bound to.
    """
    path = settings(config)["inventory_file"]
    if path is None:
        inventory = config.get("inventory")
        return copy.deepcopy(inventory) if inventory is not None else None
    if config.get("inventory") is not None:
        raise EvidenceError("inventory_configured_twice")
    location = plain_path(Path(path))
    try:
        inventory = read_document(location)
    except FileNotFoundError as exc:
        raise EvidenceError("configured_inventory_file_missing") from exc
    if not isinstance(inventory, dict) or set(inventory) != {"available", "observed_at"}:
        raise EvidenceError("inventory requires available and actual observed_at")
    from .routing import validate_request
    validate_request({"client": config.get("client", "unconfigured"), "task_types": ["implementation"],
                      "available": inventory["available"]})
    epoch(inventory["observed_at"])
    return inventory


def confirm_inventory(config: dict, available: list | None = None, *, evidence_names=()) -> dict:
    """The owner's statement that the host offers these models and efforts now.

    Only the separate inventory file changes, so running sessions keep their
    configuration binding. Without `available` the recorded list is kept.
    `evidence_names` pairs add the owner's confirmed source spellings of a
    listed model; confirmation is the only way a spelling binds benchmark rows.
    """
    path = settings(config)["inventory_file"]
    if path is None:
        raise EvidenceError("inventory_file_not_configured")
    location = plain_path(Path(path))
    if available is None:
        current = configured_inventory(config)
        available = current["available"]
    available = copy.deepcopy(available)
    for model, label in evidence_names:
        entry = next((item for item in available if isinstance(item, dict) and item.get("model") == model), None)
        if entry is None:
            raise EvidenceError("evidence_name_model_not_in_inventory")
        names = entry.setdefault("evidence_names", [])
        if isinstance(names, list) and label not in names:
            names.append(label)
    from .routing import validate_request
    validate_request({"client": config.get("client", "unconfigured"), "task_types": ["implementation"],
                      "available": available})
    location.parent.mkdir(parents=True, exist_ok=True)
    from .cache import atomic_write
    from .core import timestamp
    inventory = {"available": copy.deepcopy(available), "observed_at": timestamp(time.time())}
    atomic_write(location, inventory)
    return {"status": "confirmed", "observed_at": inventory["observed_at"],
            "models": len(inventory["available"]), "configuration_changed": False,
            "expires_after_hours": settings(config)["inventory_ttl_hours"]}


def inventory_ttl_seconds(config: dict | None) -> float:
    return float(settings(config)["inventory_ttl_hours"]) * 3600


def plain_path(path: Path) -> Path:
    """Reject linked/reparse ancestors, including a missing path's existing parent."""
    if not path.is_absolute():
        raise ConfigurationProblem("a routing path must be absolute")
    for entry in (path, *path.parents):
        if is_reparse(entry):
            raise ConfigurationProblem("a routing path must not pass through a link or a junction")
    return path
