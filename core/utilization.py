# ... (Contents of core/utilization.py - Exact copy of PATCH 3 and original daily trend logic) ...

import pandas as pd
import streamlit as st
import numpy as np
from pod_dash.utils.logging import debug_msg
from pod_dash.utils.config import SessionKeys

class UtilizationAnalyzer:
    """Contains methods for utilization and trend analysis."""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.processed_data = self.df.groupby('Test Location')

    # Method generate_utilization_stats (PATCH 3 logic)
    def generate_utilization_stats(self):
        """
        Generate utilization stats per POD (R10, R13, ...). (Exact logic of PATCH 3)
        """
        def merge_intervals(intervals):
            if not intervals: return []
            intervals = sorted(intervals, key=lambda x: x[0])
            merged = [intervals[0]]
            for s, e in intervals[1:]:
                ls, le = merged[-1]
                if s <= le:
                    merged[-1] = (ls, max(le, e))
                else:
                    merged.append((s, e))
            return merged

        def clip_interval(s, e, lo, hi):
            s2 = max(s, lo)
            e2 = min(e, hi)
            return (s2, e2) if s2 < e2 else None

        stats = {}
        pod_utilization_data = []

        if self.df.empty:
            return stats, pod_utilization_data

        analysis_hours = getattr(st.session_state, SessionKeys.ANALYSIS_HOURS, 24)
        detected_period = getattr(st.session_state, SessionKeys.DETECTED_PERIOD, "Daily")
        window_end = getattr(st.session_state, SessionKeys.REFERENCE_TIME, self.df['End Date Time'].max())
        window_start = getattr(st.session_state, SessionKeys.CUTOFF_TIME, window_end - pd.Timedelta(hours=analysis_hours))

        locations = sorted(
            [name for name in self.df['Test Location'].unique() if str(name).startswith(self.config['LOCATION_FILTERS']['LOCATION_PREFIX'])],
            key=lambda x: int(str(x)[1:]) if str(x)[1:].isdigit() else float("inf"),
        )
        
        # Fallback to group by if needed, but using unique locations from df is safer post-filter
        for location in locations:
            df_loc = self.df[self.df['Test Location'] == location].sort_values(["Serial Number", "Start Date Time"]).copy()

            test_intervals = []
            total_test_seconds = 0.0

            for s, e in zip(df_loc["Start Date Time"], df_loc["End Date Time"]):
                clipped = clip_interval(s, e, window_start, window_end)
                if clipped:
                    cs, ce = clipped
                    test_intervals.append((cs, ce))
                    total_test_seconds += (ce - cs).total_seconds()

            total_test_time = total_test_seconds / 3600.0

            idle_intervals = []
            for sn, g in df_loc.groupby("Serial Number"):
                g = g.sort_values("Start Date Time")
                for i in range(len(g) - 1):
                    end_i = g.iloc[i]["End Date Time"]
                    start_next = g.iloc[i + 1]["Start Date Time"]
                    if end_i < start_next:
                        clipped_idle = clip_interval(end_i, start_next, window_start, window_end)
                        if clipped_idle:
                            idle_intervals.append(clipped_idle)

            merged_tests = merge_intervals(test_intervals)
            test_busy_time = sum((e - s).total_seconds() for s, e in merged_tests) / 3600.0

            merged_all = merge_intervals(test_intervals + idle_intervals)
            busy_time = sum((e - s).total_seconds() for s, e in merged_all) / 3600.0

            total_util = (busy_time / analysis_hours) * 100 if analysis_hours > 0 else 0.0
            test_only = (test_busy_time / analysis_hours) * 100 if analysis_hours > 0 else 0.0

            idle_within_serials_nonoverlap = max(0.0, busy_time - test_busy_time)
            unoccupied = max(0.0, analysis_hours - busy_time)

            pod_utilization_data.append(
                {
                    "Location": location,
                    "Total_Utilization": total_util,
                    "Test_Only_Utilization": test_only,
                    "Total_Test_Time": total_test_time,
                    "Total_Idle_Time_Within_Serials": idle_within_serials_nonoverlap,
                    "Total_Active_Time": busy_time,
                    "Unoccupied_Time": unoccupied,
                }
            )

            stats[location] = {
                "Total_POD_Utilization": f"{total_util:.1f}%",
                "Test_Only_Utilization": f"{test_only:.1f}%",
                "Total_Test_Time": f"{total_test_time:.1f}h",
                "Total_Idle_Time_Within_Serials": f"{idle_within_serials_nonoverlap:.1f}h",
                "Total_Active_Time": f"{busy_time:.1f}h",
                "Unoccupied_Time": f"{unoccupied:.1f}h",
                "Serial_Stats": {}, # Not implemented in original utilization stats, maintaining empty dict
                "Analysis_Period": f"{detected_period} ({analysis_hours}h)",
                "Analysis_Hours": analysis_hours,
            }

        return stats, pod_utilization_data


    # Method generate_daily_utilization_trend (Original logic)
    def generate_daily_utilization_trend(self):
        """Generate daily utilization trend across all PODs (Exact logic of original script)."""
        
        analysis_hours = getattr(st.session_state, SessionKeys.ANALYSIS_HOURS, 24)
        detected_period = getattr(st.session_state, SessionKeys.DETECTED_PERIOD, 'Daily')
        
        if analysis_hours <= 24:
            return None, "Single day analysis - daily trend not applicable"
        
        # Using self.df (already filtered/cleaned)
        locations = sorted([name for name in self.df['Test Location'].unique() if str(name).startswith(self.config['LOCATION_FILTERS']['LOCATION_PREFIX'])], 
                        key=lambda x: int(x[1:]) if x[1:].isdigit() else float('inf'))
        
        if not locations:
            return None, "No R-locations found"
        
        combined_df = self.df.copy()
        combined_df['Test_Date'] = combined_df['Start Date Time'].dt.date
        combined_df['Day_of_Week'] = combined_df['Start Date Time'].dt.day_name()
        
        daily_stats = []
        
        for test_date in sorted(combined_df['Test_Date'].unique()):
            day_data = combined_df[combined_df['Test_Date'] == test_date]
            day_name = day_data['Day_of_Week'].iloc[0]
            
            total_test_time = day_data['Duration'].sum()
            total_idle_time = 0
            
            # Recalculate idle time within serials for the day
            for pod in day_data['Test Location'].unique():
                pod_data = day_data[day_data['Test Location'] == pod]
                
                for serial_number in pod_data['Serial Number'].unique():
                    serial_data = pod_data[pod_data['Serial Number'] == serial_number].sort_values('Start Date Time')
                    
                    for i in range(len(serial_data) - 1):
                        current_end = serial_data.iloc[i]['End Date Time']
                        next_start = serial_data.iloc[i + 1]['Start Date Time']
                        
                        if current_end < next_start:
                            idle_duration = (next_start - current_end).total_seconds() / 3600
                            total_idle_time += idle_duration
            
            total_active_time = total_test_time + total_idle_time
            active_pods = day_data['Test Location'].nunique()
            total_available_time = 24 * active_pods
            
            total_utilization = (total_active_time / total_available_time) * 100 if total_available_time > 0 else 0
            test_only_utilization = (total_test_time / total_available_time) * 100 if total_available_time > 0 else 0
            
            daily_stats.append({
                'Date': test_date,
                'Day_of_Week': day_name,
                'Total_Utilization': total_utilization,
                'Test_Only_Utilization': test_only_utilization,
                'Total_Test_Time': total_test_time,
                'Total_Idle_Time': total_idle_time,
                'Total_Active_Time': total_active_time,
                'Active_PODs': active_pods,
                'Total_Available_Time': total_available_time
            })
        
        daily_trend_df = pd.DataFrame(daily_stats)
        
        if not daily_trend_df.empty:
            daily_trend_df = daily_trend_df.sort_values('Date')
            return daily_trend_df, None
        else:
            return None, "No daily trend data generated"