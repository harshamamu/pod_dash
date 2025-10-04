# pod_dash/utils/config.py
import streamlit as st
import configparser
import streamlit as st
from typing import Dict, Any

# Relative path to configuration file (assuming execution from the root)
CONFIG_PATH = "pod_dash/conf/configuration.ini"

@st.cache_resource
def load_config() -> configparser.ConfigParser:
    """Loads the configuration file using configparser."""
    config = configparser.ConfigParser()
    try:
        config.read(CONFIG_PATH)
        return config
    except Exception as e:
        st.error(f"Error loading configuration file {CONFIG_PATH}: {e}")
        return configparser.ConfigParser()

def get_config_value(section: str, key: str, fallback: Any = None) -> Any:
    """Retrieves a configuration value, handling type conversion."""
    config = load_config()
    if not config.has_section(section) or not config.has_option(section, key):
        if fallback is not None:
            return fallback
        raise KeyError(f"Configuration key '{key}' not found in section '{section}'")

    value = config.get(section, key)
    
    # Simple type conversion based on common needs
    if value.lower() in ('true', 'false'):
        return value.lower() == 'true'
    try:
        if '.' in value:
            return float(value)
        return int(value)
    except ValueError:
        if ',' in value:
            return [v.strip() for v in value.split(',')]
        return value

def get_config_section(section: str) -> Dict[str, str]:
    """Retrieves all key-value pairs from a specific section."""
    config = load_config()
    if config.has_section(section):
        return dict(config.items(section))
    return {}


