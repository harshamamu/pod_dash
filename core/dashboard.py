import pandas as pd
import streamlit as st
from typing import Optional, Tuple, Any, Dict, List
from pod_dash.utils import get_config_value
from .preprocess import preprocess_data
from .utilization import generate_utilization_stats, generate_daily_utilization_trend
from .analysis import (
    generate_family_analytics, generate_cycle_time_data, generate_cycle_time_summary
)
import pod_dash.charts.timeline as timeline_charts
import pod_dash.charts.utilization as utilization_charts
import pod_dash.charts.family as family_charts
import pod_dash.charts.topn as topn_charts
import pod_dash.charts.steps as steps_charts
import pod_dash.charts.cycle_time as cycle_time_charts

class PODUtilizationDashboard:
    """
    Central class to manage application state (dataframes) and delegate logic 
    to core functions and charting to chart modules.
    """
    def __init__(self, df: pd.DataFrame):
        """Initialize the dashboard with uploaded data."""
        self.df = df
        self.processed_df: Optional[pd.DataFrame] = None
        self.cycles_df: Optional[pd.DataFrame] = None
        self.processed_data: Optional[pd.core.groupby.generic.DataFrameGroupBy] = None

    # --- Data Processing and State Management ---
    
    def preprocess_data(self) -> Tuple[bool, str]:
        """Runs the entire smart preprocessing pipeline and updates internal state."""
        result_df, cycles_df, grouped_data, message, success = preprocess_data(self.df)
        
        if success:
            self.processed_df = result_df
            self.cycles_df = cycles_df
            self.processed_data = grouped_data
            
        return success, message

    def get_sorted_pod_locations_r1_rN(self) -> List[str]:
        """Return all R* POD locations in the data range, sorted numerically."""
        all_r_locations = set()
        max_r_config = get_config_value("RACKS", "MAX_R_LOCATION_RANGE", 38)
        
        location_col = get_config_value("COLUMNS", "LOCATION")
        if self.processed_df is not None and location_col in self.processed_df.columns:
            all_r_locations.update(
                str(x) for x in self.processed_df[location_col].dropna().unique() if str(x).startswith("R")
            )

        max_r_detected = 0
        for loc in all_r_locations:
            if loc.startswith('R') and loc[1:].isdigit():
                max_r_detected = max(max_r_detected, int(loc[1:]))

        max_r_final = max(max_r_detected, max_r_config)
        complete_pod_range = set(f"R{i}" for i in range(1, max_r_final + 1))
        
        def sort_key(x: str):
            suffix = str(x)[1:]
            return (0, int(suffix)) if suffix.isdigit() else (1, str(x))

        return sorted(list(all_r_locations.union(complete_pod_range)), key=sort_key)


    # --- Logic Delegation ---
    
    def get_utilization_stats(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        if self.processed_data is None: return {}, []
        return generate_utilization_stats(self.processed_data)

    def get_daily_utilization_trend(self) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        if self.processed_df is None: return None, "No processed data available"
        return generate_daily_utilization_trend(self.processed_df)

    def get_family_analytics(self) -> Tuple[Any, Any, Any, Any, Any, Any, Any]:
        if self.processed_df is None:
             empty_df = pd.DataFrame()
             return ({}, empty_df, empty_df, empty_df, empty_df, empty_df, empty_df)
             
        return generate_family_analytics(self.processed_df, self.cycles_df)

    def get_cycle_time_data(self) -> pd.DataFrame:
        if self.processed_df is None: return pd.DataFrame()
        return generate_cycle_time_data(self.processed_df)
    
    def get_cycle_time_summary(self, *args, **kwargs) -> pd.DataFrame:
        return generate_cycle_time_summary(*args, **kwargs)

    # --- Charting Delegation ---
    
    def create_swim_lane_diagram(self):
        if self.cycles_df is None: return None
        return timeline_charts.create_swim_lane_diagram(self.cycles_df, self.get_sorted_pod_locations_r1_rN())
    
    def create_utilization_bar_chart(self, data: List[Dict[str, Any]]):
        return utilization_charts.create_utilization_bar_chart(data)
        
    def create_daily_utilization_trend_chart(self, data: pd.DataFrame):
        return utilization_charts.create_daily_utilization_trend_chart(data)
        
    def create_daily_breakdown_table(self, data: pd.DataFrame):
        return utilization_charts.create_daily_breakdown_table(data)
        
    def create_test_step_pass_rate_chart(self):
        if self.processed_df is None: return None
        return steps_charts.create_test_step_pass_rate_chart(self.processed_df)

    def create_test_step_detailed_breakdown_chart(self):
        if self.processed_df is None: return None
        return steps_charts.create_test_step_detailed_breakdown_chart(self.processed_df)
    
    def create_nw_rack_summary_chart(self, data: pd.DataFrame):
        return family_charts.create_nw_rack_summary_chart(data)

    def create_family_test_time_chart(self, data: pd.DataFrame):
        return family_charts.create_family_test_time_chart(data)
    
    def create_top_serials_chart(self, data: pd.DataFrame):
        return topn_charts.create_top_serials_chart(data)
    
    def create_top_pods_rework_chart(self, data: pd.DataFrame):
        return topn_charts.create_top_pods_rework_chart(data)

    def create_top_pods_unoccupied_chart(self, data: pd.DataFrame):
        return topn_charts.create_top_pods_unoccupied_chart(data)
        
    def create_cycle_time_bar_chart(self, *args, **kwargs):
        return cycle_time_charts.create_cycle_time_bar_chart(*args, **kwargs)

    def create_prefix_overview_chart(self, *args, **kwargs):
        return cycle_time_charts.create_prefix_overview_chart(*args, **kwargs)
