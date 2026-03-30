from dataclasses import dataclass
import json
from pathlib import Path


OPTIONS_PATH = Path("/data/options.json")


@dataclass(frozen=True)
class AddonConfig:
    token_name: str = "FlipOff Display"
    token_lifespan_days: int = 365
    entity_id: str = "sensor.flipoff_message"


def load_config() -> AddonConfig:
    if not OPTIONS_PATH.exists():
        return AddonConfig()

    data = json.loads(OPTIONS_PATH.read_text())
    return AddonConfig(
        token_name=data.get("token_name", "FlipOff Display"),
        token_lifespan_days=data.get("token_lifespan_days", 365),
        entity_id=data.get("entity_id", "sensor.flipoff_message"),
    )
