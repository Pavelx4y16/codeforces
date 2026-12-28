import os
from pathlib import Path

cities_path = Path(os.environ.get('DataBaseURL')) if os.environ.get('DataBaseURL') else Path("codeforces/resources") / "cities"
layout_settings_path = cities_path.parent / "layout_settings.json"
logger_path = Path("./logs")
