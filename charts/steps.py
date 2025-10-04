import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from typing import List
from pod_dash.utils import get_config_value, get_color_map

def create_cycle_timeline_chart(fig: go.Figure, cycles_df: pd.DataFrame, row: int, col: int, locations: List[str], x_start_index: int):
    """Creates a single swimlane subplot for a given list of POD locations."""
    color_map = get_color_map()
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    
    global_start = cycles_df['Start Date Time'].min()
    global_end = cycles_df['End Date Time'].max()
    
    if global_start is None or global_end is None:
        st.error("Cannot determine global timeline boundaries.")
        return

    for i, location in enumerate(locations):
        location_cycles = cycles_df[cycles_df['POD'] == location].sort_values('Start Date Time')
        x_position = x_start_index + i
        
        pod_first_activity = location_cycles['Start Date Time'].min() if not location_cycles.empty else None
        pod_last_activity = location_cycles['End Date Time'].max() if not location_cycles.empty else None
        
        timeline_segments = []

        # STEP 1: Add INACTIVE segments
        if pod_first_activity is not None and global_start < pod_first_activity:
            timeline_segments.append({'start': global_start, 'end': pod_first_activity, 'serial': 'INACTIVE', 'status': 'INACTIVE', 'cycle_info': 'POD Inactive', 'color': color_map['INACTIVE'], 'type': 'inactive', 'duration': (pod_first_activity - global_start).total_seconds() / 3600})
        if pod_last_activity is not None and pod_last_activity < global_end:
            timeline_segments.append({'start': pod_last_activity, 'end': global_end, 'serial': 'INACTIVE', 'status': 'INACTIVE', 'cycle_info': 'POD Inactive', 'color': color_map['INACTIVE'], 'type': 'inactive', 'duration': (global_end - pod_last_activity).total_seconds() / 3600})
        if pod_first_activity is None:
            timeline_segments.append({'start': global_start, 'end': global_end, 'serial': 'INACTIVE', 'status': 'INACTIVE', 'cycle_info': 'POD Inactive', 'color': color_map['INACTIVE'], 'type': 'inactive', 'duration': (global_end - global_start).total_seconds() / 36
