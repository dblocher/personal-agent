"""
Configuration management for the Personal Assistant Agent CLI
"""

import os
import json
from pathlib import Path

CONFIG_FILE = Path.home() / '.personal-agent-cli' / 'config.json'


def load_config():
    """Load CLI configuration"""
    if not CONFIG_FILE.exists():
        return None

    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)


def save_config(config):
    """Save CLI configuration"""
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)
