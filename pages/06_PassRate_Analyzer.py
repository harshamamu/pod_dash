import streamlit as st
import pandas as pd
import io
from datetime import datetime
from typing import TYPE_CHECKING
from pod_dash.utils import debug_msg
from pod_dash.core import PODUtilizationDashboard

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_cycles_analysis(dashboard: 'PODUtilizationDashboard'):
    """Show detailed cycle analysis page with test step analysis."""
    st.header("📊 PassRate Analyzer")
    
    if dashboard.cycles_df is None or dashboard.cycles_df.empty:
        st.warning(" No test cycles found in the data")
        return
    
    cycles_df = dashboard.cycles_df.copy()

    # --- 1. Cycle Overview Metrics ---
    st.subheader("📊 Cycle Overview")
    
    total_cycles = len(cycles_df)
    pass_cycles = len(cycles_df[cycles_df['Status'] == 'PASS'])
    fail_cycles = len(cycles_df[cycles_df['Status'] == 'FAIL'])
    avg_duration = cycles_df['Duration'].mean()
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Cycles", total_cycles)
    with col2:
        st.metric("PASS Cycles", pass_cycles, help=f"{pass_cycles/total_cycles*100:.1f}% of total cycles")
    with col3:
        st.metric("FAIL Cycles", fail_cycles, help=f"{fail_cycles/total_cycles*100:.1f}% of total cycles")
    with col4:
        st.metric("Avg Duration", f"{avg_duration:.1f}h" if not pd.isna(avg_duration) else "N/A")
    
    # --- 2. Test Step Pass Rate Analysis ---
    st.subheader("🧪 Test Step Pass Rate Analysis")
    st.markdown("*Individual pass rates and counts for each test step in the manufacturing process*")
    
    col1, col2 = st.columns(2)
    
    with col1:
        pass_rate_chart = dashboard.create_test_step_pass_rate_chart()
        if pass_rate_chart:
            st.plotly_chart(pass_rate_chart, use_container_width=True)
        else:
            st.info("No test step data available for pass rate analysis.")
    
    with col2:
        breakdown_chart = dashboard.create_test_step_detailed_breakdown_chart()
        if breakdown_chart:
            st.plotly_chart(breakdown_chart, use_container_width=True)
        else:
            st.info("No test step data available for breakdown analysis.")
    
    # --- 3. Detailed Cycle Table ---
    st.subheader(" Detailed Cycle Information")
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox("Filter by Status:", ["All", "PASS", "FAIL"])
    with col2:
        pod_options = sorted(cycles_df['POD'].unique().tolist())
        pod_filter = st.selectbox("Filter by POD:", ["All"] + pod_options)
    with col3:
        type_options = cycles_df['Cycle_Type'].unique().tolist()
        type_filter = st.selectbox("Filter by Cycle Type:", ["All"] + type_options)

    # Apply filters
    filtered_cycles = cycles_df.copy()
    if status_filter != "All":
        filtered_cycles = filtered_cycles[filtered_cycles['Status'] == status_filter]
    if pod_filter != "All":
        filtered_cycles = filtered_cycles[filtered_cycles['POD'] == pod_filter]
    if type_filter != "All":
         filtered_cycles = filtered_cycles[filtered_cycles['Cycle_Type'] == type_filter]
    
    # Display filtered cycles
    if not filtered_cycles.empty:
        display_cols = ['Serial Number', 'POD', 'Rack Model', 'Status', 'Duration', 'Steps_Count', 'Starting_Step', 'Ending_Step', 'Cycle_Type']
        
        display_cycles = filtered_cycles[display_cols].copy()
        
        display_cycles.columns = ['Serial Number', 'POD', 'Rack Model', 'Status', 'Duration (h)', 'Steps', 'Start Step', 'End Step', 'Cycle Type']
        
        display_cycles['Duration (h)'] = display_cycles['Duration (h)'].round(2)
        st.dataframe(display_cycles, use_container_width=True)
        
        # Export filtered cycles
        csv_data = display_cycles.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📄 Download Filtered Cycles as CSV",
            data=csv_data,
            file_name=f"test_cycles_filtered_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    else:
        st.info("No cycles match the selected filters.")
