from pod_dash.utils.config import get_config_section

def get_color_map() -> dict:
    """Retrieves the color map from the configuration file."""
    return get_config_section("COLORS")
