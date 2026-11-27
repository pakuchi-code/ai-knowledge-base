"""Load infrastructure settings from the environment."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class MinerUConfig:
    api_key: str = field(repr=False)
    base_url: str


@dataclass(frozen=True)
class InfraConfig:
    mineru_config: MinerUConfig


infra_config = InfraConfig(
    mineru_config=MinerUConfig(
        api_key=os.getenv("MINERU_API_TOKEN", "").strip(),
        base_url=os.getenv("MINERU_BASE_URL", "https://mineru.net/api/v4").strip().rstrip("/"),
    ),
)
