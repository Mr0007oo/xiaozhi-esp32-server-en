"""ASR Examples of plant and interconnectivity caches (assembly layers)."""

import importlib
import json
import os
import sys
import threading
from contextlib import contextmanager
from enum import Enum

import psutil

from core.providers.asr.base import ASRProviderBase
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()

# Local to share examples ASR: Every call to build cache/Flows;vosk Yes. recognizer There is a cross-call status.
LOCAL_ASR_TYPES = {"fun_local", "sherpa_onnx_local"}

# key -> examples;same key Just load it once, not phase it out.
_LOCAL_ASR_CACHE: dict = {}
_LOCAL_ASR_CACHE_LOCK = threading.Lock()
_LOCAL_ASR_BUILD_LOCKS: dict = {}  #key -> [Lock, Reference Count]
_LOCAL_ASR_LOADS_IN_FLIGHT: dict = {}  #class_name -> Number of copies licensed, under construction
_KEY_FAILURES: dict = {}  #class_name -> Generate key Cumulative number of failures
_KEY_FAILURE_LOCK = threading.Lock()
_KEY_FAILURE_WARN_EVERY = 100

_KEY_PARAM_NAMES = ("config", "delete_audio_file")

# Enter key : Only fields where impact models are loaded or reasoned
_KEY_FIELDS = {
    "fun_local": ("model_dir", "language"),
    "sherpa_onnx_local": ("model_dir", "model_type"),
}

# provider default value: Fields missing or empty; modified provider Sync when default
_KEY_DEFAULTS = {
    "fun_local": {"language": "auto"},
    "sherpa_onnx_local": {"model_type": "sense_voice"},
}


def _bind_args(args, kwargs) -> dict:
    """Align position parameters with keyword parameters Parameter Name -> value."""
    bound = {}
    for index, value in enumerate(args):
        name = _KEY_PARAM_NAMES[index] if index < len(_KEY_PARAM_NAMES) else f"arg{index}"
        bound[name] = value
    for name, value in kwargs.items():
        bound.setdefault(name, value)
    return bound


def _norm(value):
    """Converting to a stable serialization value;Path/Enum Participate in real terms key."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, os.PathLike):
        return os.fspath(value)
    if isinstance(value, Enum):
        return _norm(value.value)
    if isinstance(value, dict):
        return {str(k): _norm(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_norm(v) for v in value]
    return str(value)


def _key_config(class_name: str, config: dict) -> dict:
    """Participation key field value; default or empty values by provider Default completion."""
    fields = _KEY_FIELDS.get(class_name)
    if fields is None:
        return config
    defaults = _KEY_DEFAULTS.get(class_name, {})
    picked = {}
    for name in fields:
        value = config.get(name)
        if name in defaults and not (isinstance(value, str) and value.strip()):
            picked[name] = defaults[name]
        elif value is not None:
            picked[name] = value
    return picked


def _cache_key(class_name: str, args, kwargs):
    try:
        bound = _bind_args(args, kwargs)
        config = bound.pop("config", None)
        if not isinstance(config, dict):
            raise TypeError(f"config Nope. dict: {type(config).__name__}")
        payload_config = _key_config(class_name, config)
        # The rest of the construction parameters go together key（For example, a thermograph, different configurations do not share examples
        payload = [_norm(payload_config), _norm(bound)]
        return f"{class_name}:{json.dumps(payload, sort_keys=True)}"
    except Exception as exc:
        with _KEY_FAILURE_LOCK:
            count = _KEY_FAILURES.get(class_name, 0) + 1
            _KEY_FAILURES[class_name] = count
        if count == 1 or count % _KEY_FAILURE_WARN_EVERY == 0:
            logger.bind(tag=TAG).warning(
                f"{class_name} The configuration cannot generate caches key（Cumulative {count} Times）, "
                f"This configuration reloads every connection.: {exc!r}"
            )
        return None


def _label(key: str) -> str:
    """Cache key Converted to readable identifier: Type(Model, Distinction)."""
    name, _, payload = key.partition(":")
    try:
        config, extra = json.loads(payload)
    except Exception:
        return name

    marks = [
        value
        for field in ("language", "model_type")
        if (value := config.get(field)) and value != "auto"
    ]
    if extra.get("delete_audio_file") is False:
        marks.append("keep-audio")
    detail = config.get("model_dir") or name
    if not marks:
        return f"{name}({detail})"
    return f"{name}({detail}, {'/'.join(map(str, marks))})"


def _lookup(key: str):
    with _LOCAL_ASR_CACHE_LOCK:
        return _LOCAL_ASR_CACHE.get(key)


@contextmanager
def _build_guard(key: str):
    """Same key Thread loads; locks are recovered by reference count."""
    with _LOCAL_ASR_CACHE_LOCK:
        entry = _LOCAL_ASR_BUILD_LOCKS.get(key)
        if entry is None:
            entry = [threading.Lock(), 0]
            _LOCAL_ASR_BUILD_LOCKS[key] = entry
        entry[1] += 1
    try:
        with entry[0]:
            yield
    finally:
        with _LOCAL_ASR_CACHE_LOCK:
            entry[1] -= 1
            if entry[1] == 0:
                _LOCAL_ASR_BUILD_LOCKS.pop(key, None)


# Unknown provider The bottom threshold.
MIN_FREE_MEMORY_FOR_MODEL = 2 * 1024 * 1024 * 1024

# Each provider load reference value (weight) + Run-time, measured peak)
_LOCAL_ASR_MEMORY_NEED = {
    "fun_local": 3584 * 1024 * 1024,
    "sherpa_onnx_local": 512 * 1024 * 1024,
}

# The lower limit of the first one is also rejected.fun_local Actual peak 3.0GB）
_LOCAL_ASR_MIN_FREE = {
    "fun_local": 3072 * 1024 * 1024,
    "sherpa_onnx_local": 256 * 1024 * 1024,
}


def memory_need_for(class_name: str) -> int:
    """The provider Available memory that is broadly required for loading."""
    return _LOCAL_ASR_MEMORY_NEED.get(class_name, MIN_FREE_MEMORY_FOR_MODEL)


def min_free_for(class_name: str) -> int:
    """The first is also the fixed floor."""
    return _LOCAL_ASR_MIN_FREE.get(class_name, MIN_FREE_MEMORY_FOR_MODEL)


def available_memory():
    """Current Available Memoryavailable, Not total）; Could not close temporary folder: %s None."""
    try:
        return psutil.virtual_memory().available
    except Exception as exc:
        logger.bind(tag=TAG).warning(f"Failed to access system memory, Skip Memory Precheck: {exc}")
        return None


def _pending_need() -> int:
    """Construction in transit is not yet reflected available up the memory requirement (the caller holds a cache lock)."""
    return sum(
        memory_need_for(name) * count for name, count in _LOCAL_ASR_LOADS_IN_FLIGHT.items()
    )


def _try_reserve_load(class_name: str, label: str) -> bool:
    """The determination was made within the same lock as the place held; the first one was set at the floor and the additional one was set on a needs-based basis."""
    need = memory_need_for(class_name)
    free = available_memory()
    with _LOCAL_ASR_CACHE_LOCK:
        if free is None:
            required = None
        elif _LOCAL_ASR_CACHE or _LOCAL_ASR_LOADS_IN_FLIGHT:
            # The occupation of existing examples is reflected available We're going down, we're going to have to stop building.
            required = need + _pending_need()
        else:
            required = min_free_for(class_name)
        allowed = required is None or free >= required
        if allowed:
            _LOCAL_ASR_LOADS_IN_FLIGHT[class_name] = (
                _LOCAL_ASR_LOADS_IN_FLIGHT.get(class_name, 0) + 1
            )

    if not allowed:
        logger.bind(tag=TAG).error(
            f"Deny Loading {label}: Available Memory {free / 1024**2:.0f} MB Less than required "
            f"{required / 1024**2:.0f} MB"
        )
        return False
    if required is not None and free < need:
        logger.bind(tag=TAG).warning(
            f"Available Memory Only {free / 1024**2:.0f} MB, Less than {need / 1024**2:.0f} MB Reference value, "
            f"Load {label} Could fail or trigger OOM"
        )
    return True


def _release_load_slot(class_name: str):
    with _LOCAL_ASR_CACHE_LOCK:
        remaining = _LOCAL_ASR_LOADS_IN_FLIGHT.get(class_name, 0) - 1
        if remaining > 0:
            _LOCAL_ASR_LOADS_IN_FLIGHT[class_name] = remaining
        else:
            _LOCAL_ASR_LOADS_IN_FLIGHT.pop(class_name, None)


def cached_local_instance(class_name: str, factory, args, kwargs):
    """By Type + Model Configuration ASR example: non-local type directly created."""
    key = _cache_key(class_name, args, kwargs)
    if key is None:
        return factory()

    label = _label(key)
    instance = _lookup(key)
    if instance is not None:
        logger.bind(tag=TAG).info(f"Reload loaded local ASR Examples: {label}")
        return instance

    with _build_guard(key):
        # Same key Only one thread load, and the rest wait here. Medium
        instance = _lookup(key)
        if instance is not None:
            logger.bind(tag=TAG).info(f"Reload loaded local ASR Examples: {label}")
            return instance
        if not _try_reserve_load(class_name, label):
            return None
        try:
            instance = factory()
            with _LOCAL_ASR_CACHE_LOCK:
                _LOCAL_ASR_CACHE[key] = instance
        finally:
            _release_load_slot(class_name)
        logger.bind(tag=TAG).info(f"Local ASR Loaded, Follow-up connection sharing: {label}")
        return instance


def clear_local_cache():
    """Clear the cache (testing only); still waiting for the build lock to remain."""
    with _LOCAL_ASR_CACHE_LOCK:
        _LOCAL_ASR_CACHE.clear()
        _LOCAL_ASR_LOADS_IN_FLIGHT.clear()
        for key in [k for k, e in _LOCAL_ASR_BUILD_LOCKS.items() if e[1] == 0]:
            _LOCAL_ASR_BUILD_LOCKS.pop(key, None)
    with _KEY_FAILURE_LOCK:
        _KEY_FAILURES.clear()


def create_instance(class_name: str, *args, **kwargs) -> ASRProviderBase:
    """Plant method creationASRExamples"""
    if os.path.exists(os.path.join('core', 'providers', 'asr', f'{class_name}.py')):
        lib_name = f'core.providers.asr.{class_name}'
        if lib_name not in sys.modules:
            sys.modules[lib_name] = importlib.import_module(f'{lib_name}')

        def _build():
            return sys.modules[lib_name].ASRProvider(*args, **kwargs)

        if class_name in LOCAL_ASR_TYPES:
            return cached_local_instance(class_name, _build, args, kwargs)
        return _build()

    raise ValueError(f"UnsupportedASRType: {class_name}, Check the configuration.typeSet Correct")
