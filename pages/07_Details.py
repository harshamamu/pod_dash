import streamlit as st
from typing import TYPE_CHECKING, Dict, Any
if TYPE_CHECKING:
    from pod_dash.core.dashboard import PODUtilizationDashboard
from pod_dash.utils import debug_msg
import pandas as pd

def show_location_details(location: str, location_stats: Dict[str, Any]):
    """Show detailed statistics for a specific location."""
    # Display POD overall utilization
    st.subheader(f"📍 {location} - Overall Summary")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total POD Utilization", location_stats['Total_POD_Utilization'])
    with col2:
        st.metric("Test-Only Utilization", location_stats['Test_Only_Utilization'])
    with col3:
        st.metric("Total Test Time", location_stats['Total_Test_Time'])
    
    st.write("---")
    
    col4, col5, col6 = st.columns(3)
    with col4:
        st.metric("Total Active Time", location_stats['Total_Active_Time'])
    with col5:
        st.metric("Rework Time (Internal Idle)", location_stats['Total_Idle_Time_Within_Serials'])
    with col6:
        st.metric("Unoccupied Time (True Idle)", location_stats['Unoccupied_Time'])

    # Display serial number statistics (if available, currently empty in generation)
    serial_stats = location_stats.get('Serial_Stats', {})
    if serial_stats:
        st.markdown("#### Individual Serial Number Performance")
        
        serial_df = pd.DataFrame(serial_stats).T
        serial_df.index.name = 'Serial Number'
        st.dataframe(serial_df, use_container_width=True)
    else:
        debug_msg(f"No detailed serial stats available for {location}", "general")

def show_detailed_breakdown(dashboard: 'PODUtilizationDashboard'):
    """Show the detailed breakdown page."""
    st.header("🔍 Detailed Serial Number Breakdown")
    
    with st.spinner("Calculating detailed metrics..."):
        stats, pod_utilization_data = dashboard.generate_utilization_stats()
        
        if not stats:
            st.warning("No utilization statistics available to display.")
            return

        # Location selector
        locations = list(stats.keys())
        selected_location = st.selectbox(
            "Select POD Location for Detailed Analysis:",
            options=["All Locations"] + locations,
            index=0,
            key="detailed_loc_select"
        )
        
        if selected_location == "All Locations":
            # Show all locations in expanders
            for location, location_stats in sorted(stats.items()):
                with st.expander(f"📍 {location} - Detailed Breakdown"):
                    show_location_details(location, location_stats)
        else:
            # Show selected location directly
            location_stats = stats[selected_location]
            show_location_details(selected_location, location_stats)
