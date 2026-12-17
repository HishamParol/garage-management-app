import json
from pathlib import Path

_config_path = Path(__file__).with_name("config.json")

with _config_path.open("r", encoding="utf-8") as file:
    config = json.load(file)