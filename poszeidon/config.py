"""Configuration management."""
from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv


@dataclass
class Timeouts:
    short: float = 3.0
    medium: float = 8.0
    long: float = 15.0
    poll_interval: float = 0.1


@dataclass
class Credentials:
    exe_path: str = ""
    username: str = ""
    password: str = ""


class Config:
    timeouts: Timeouts
    credentials: Credentials
    timeout_scale: float = 1.0

    @classmethod
    def load(cls) -> "Config":
        load_dotenv()
        instance = cls()
        instance.timeouts = Timeouts()
        instance.credentials = Credentials(
            exe_path=os.getenv("POSZEIDON_EXE", ""),
            username=os.getenv("POSZEIDON_USER", ""),
            password=os.getenv("POSZEIDON_PASSWORD", ""),
        )
        instance.timeout_scale = 1.0
        return instance
