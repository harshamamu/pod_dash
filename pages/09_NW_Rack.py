import streamlit as st
import pandas as pd
from typing import TYPE_CHECKING
from pod_dash.core import PODUtilizationDashboard

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_nw_rack_dashboard(dashboard: 'PODUtilizationDashboard'):
    """Standalone dashboard for NW Rack Test records only."""
    st.header("🧪 NW Rack Test Dashboard")
    st.markdown("Focus: Analysis of NW Rack Test records only (single step analysis)")

    df = dashboard.processed_df

    if df is None or df.empty:
        st.warning(" No processed data available.")
        return

    STEP = dashboard.processed_df.columns[dashboard.processed_df.columns.str.contains('Route Step Name')][0]
    STATUS = dashboard.processed_df.columns[dashboard.processed_df.columns.str.contains('Pass Fail')][0]
    
    # Normalize and filter
    nw_rack_df = df[df[STEP] == "NW Rack Test"].copy()

    total_found = len(nw_rack_df)

    if nw_rack_df.empty:
        st.warning(" No NW Rack Test records found in this dataset.")
        return

    # --- Pass/Fail Analysis ---
    st.subheader("📊 Pass/Fail Summary")
    
    total_tests = total_found
    vals = nw_rack_df[STATUS].astype(str).str.strip().str.upper()
    pass_count = vals.str.contains("PASS").sum()
    fail_count = total_tests - pass_count 
    pass_rate = (pass_count / total_tests * 100) if total_tests else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total NW Rack Tests", total_tests)
    with col2:
        st.metric("PASS", pass_count)
    with col3:
        st.metric("FAIL", fail_count)
    with col4:
        st.metric("Pass Rate", f"{pass_rate:.1f}%")

    # --- Test Time Analysis ---
    if 'Duration' in nw_rack_df.columns:
        total_hours = nw_rack_df['Duration'].sum(skipna=True)
        avg_hours = nw_rack_df['Duration'].mean(skipna=True)

        st.subheader("⏱️ Test Time Summary")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Test Time", f"{total_hours:.2f} hours")
        with col2:
            st.metric("Average Test Duration", f"{avg_hours:.2f} hours")
    else:
        st.info("ℹ️ Duration column not found; cannot calculate test times.")
        
    st.markdown("---")
    st.subheader("Details")
    
    display_cols = ['Serial Number', 'Test Location', 'Rack Model', 'Duration', 'Start Date Time', 'End Date Time', 'Pass Fail']
    
    # Filter columns to only those available
    available_cols = [col for col in display_cols if col in nw_rack_df.columns]
    
    display_df = nw_rack_df[available_cols].copy()
    
    # Rename and format for display
    rename_map = {'Test Location': 'POD Location', 'Duration': 'Duration (h)', 'Pass Fail': 'Status'}
    display_df.rename(columns=rename_map, inplace=True)
    if 'Duration (h)' in display_df.columns:
        display_df['Duration (h)'] = display_df['Duration (h)'].round(2)
        
    st.dataframe(display_df, use_container_width=True)
