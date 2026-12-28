import json
from pathlib import Path

import settings


DEFAULT_WINTER_LAYOUT_ENABLED = True
_WINTER_LAYOUT_KEY = "winter_layout_enabled"


def get_winter_layout_enabled(path: Path = None) -> bool:
    settings_path = path or settings.layout_settings_path
    try:
        with settings_path.open("r", encoding="utf-8") as file:
            value = json.load(file).get(_WINTER_LAYOUT_KEY)
    except (OSError, TypeError, ValueError):
        return DEFAULT_WINTER_LAYOUT_ENABLED

    return value if isinstance(value, bool) else DEFAULT_WINTER_LAYOUT_ENABLED


def set_winter_layout_enabled(enabled: bool, path: Path = None) -> bool:
    settings_path = path or settings.layout_settings_path
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = settings_path.with_name(f".{settings_path.name}.tmp")
    temporary_path.write_text(
        json.dumps({_WINTER_LAYOUT_KEY: bool(enabled)}, ensure_ascii=True),
        encoding="utf-8",
    )
    temporary_path.replace(settings_path)
    return bool(enabled)
