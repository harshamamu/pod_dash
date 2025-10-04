import streamlit as st
import pandas as pd
from typing import TYPE_CHECKING
from pod_dash.utils import debug_msg
from pod_dash.core import PODUtilizationDashboard

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_worst_performers(dashboard: 'PODUtilizationDashboard'):
    """Show the worst performers analysis page."""
    st.header(" Worst Performers Analysis")
    st.markdown("**Focus:** Analysis of longest test times, rework, and unoccupied POD time.")
    
    if dashboard.processed_df is None or dashboard.cycles_df is None:
        st.warning("No processed data available to generate worst performers analytics.")
        return
    
    with st.spinner("Generating performance analytics..."):
        try:
            # Returns: (individual_step_analysis, compute_rack_stats, top_compute_serials, nw_rack_stats, top_nw_serials, top_5_pods_rework, top_5_pods_unoccupied)
            analysis_result = dashboard.get_family_analytics()
            
            if analysis_result is None:
                st.error(" No analysis data available.")
                return
            
            (
                _, _, top_compute_serials, 
                _, top_nw_serials,
                top_5_pods_rework, top_5_pods_unoccupied
            ) = analysis_result

        except Exception as e:
            st.error(f" Error in analysis: {str(e)}")
            debug_msg(f"Error trace: {e}", "general")
            return
        
        # --- 1. Worst Compute Serials ---
        st.markdown("---")
        if top_compute_serials is not None and not top_compute_serials.empty:
            st.subheader("Worst Serial Numbers - Longest Compute Rack Test Time")
            st.markdown("*These serial numbers took the longest time for available route steps in Compute Racks*")
            
            top_serials_chart = dashboard.create_top_serials_chart(top_compute_serials)
            st.plotly_chart(top_serials_chart, use_container_width=True)
            
            st.subheader(" Worst Serial Numbers Details (Compute Racks)")
            display_columns = ['Serial_Number', 'Total_Test_Time', 'POD_Location', 'Total_Tests', 'Rack_Model']
            display_df = top_compute_serials[display_columns].copy()
            display_df.columns = ['Serial Number', 'Total Test Time (h)', 'POD Location', 'Total Steps', 'Rack Model']
            display_df['Total Test Time (h)'] = display_df['Total Test Time (h)'].round(2)
            st.dataframe(display_df, use_container_width=True)
        else:
            st.info(" No complete Compute Rack sequences found for worst performer analysis.")
        
        # --- 2. Worst NW Serials ---
        st.markdown("---")
        if top_nw_serials is not None and not top_nw_serials.empty:
            st.subheader("Worst Serial Numbers - Longest NW Rack Test Time (Single Step)")
            st.markdown("*These serial numbers took the longest time for the NW Rack Test step*")
            
            top_serials_chart = dashboard.create_top_serials_chart(top_nw_serials)
            st.plotly_chart(top_serials_chart, use_container_width=True)
            
            st.subheader(" Worst Serial Numbers Details (NW Racks)")
            display_columns = ['Serial_Number', 'Total_Test_Time', 'POD_Location', 'Rack_Model']
            display_df = top_nw_serials[display_columns].copy()
            display_df.columns = ['Serial Number', 'Test Time (h)', 'POD Location', 'Rack Model']
            display_df['Test Time (h)'] = display_df['Test Time (h)'].round(2)
            st.dataframe(display_df, use_container_width=True)
        else:
            st.info(" No NW Rack Test data found for worst performer analysis.")

        # --- 3. Top PODs with Most Rework Time ---
        st.markdown("---")
        if top_5_pods_rework is not None and not top_5_pods_rework.empty:
            st.subheader(" PODs with Most Rework Time")
            st.markdown("*Time spent between tests within the same serial number (rework/retry time)*")
            
            try:
                top_pods_rework_chart = dashboard.create_top_pods_rework_chart(top_5_pods_rework)
                st.plotly_chart(top_pods_rework_chart, use_container_width=True)
            except Exception as e:
                st.error(f"Error creating rework chart: {str(e)}")
            
            # Rework time table
            if 'POD_Location' in top_5_pods_rework.columns:
                st.subheader(" PODs Rework Time Details")
                display_columns = ['POD_Location', 'Total_Rework_Time', 'Total_Test_Time', 'Unique_Serials']
                display_rework_df = top_5_pods_rework[display_columns].copy()
                
                column_mapping = {
                    'POD_Location': 'POD Location',
                    'Total_Rework_Time': 'Rework Time (h)',
                    'Total_Test_Time': 'Test Time (h)',
                    'Unique_Serials': 'Unique Serials'
                }
                display_rework_df.columns = [column_mapping.get(col, col) for col in display_rework_df.columns]
                
                for col in display_rework_df.columns:
                    if 'Time (h)' in col:
                        display_rework_df[col] = display_rework_df[col].round(2)
                
                st.dataframe(display_rework_df, use_container_width=True)
        else:
            st.info("No rework time data available across PODs.")
        
        # --- 4. Top PODs with Most Unoccupied Time (TRUE POD IDLE) ---
        st.markdown("---")
        if top_5_pods_unoccupied is not None and not top_5_pods_unoccupied.empty:
            st.subheader("⏸️ PODs with Most Unoccupied Time")
            st.markdown("*Time when POD has no activity at all (true POD idle time)*")
            
            try:
                top_pods_unoccupied_chart = dashboard.create_top_pods_unoccupied_chart(top_5_pods_unoccupied)
                st.plotly_chart(top_pods_unoccupied_chart, use_container_width=True)
            except Exception as e:
                st.error(f"Error creating unoccupied chart: {str(e)}")
            
            # Unoccupied time table
            if 'POD_Location' in top_5_pods_unoccupied.columns:
                st.subheader(" PODs Unoccupied Time Details")
                display_columns = ['POD_Location', 'POD_Unoccupied_Time', 'Total_Active_Time', 'Between_Serials_Time', 'Unique_Serials']
                display_unoccupied_df = top_5_pods_unoccupied[display_columns].copy()
                
                column_mapping = {
                    'POD_Location': 'POD Location',
                    'POD_Unoccupied_Time': 'Unoccupied Time (h)',
                    'Total_Active_Time': 'Active Time (h)',
                    'Between_Serials_Time': 'Between Serials (h)',
                    'Unique_Serials': 'Unique Serials'
                }
                display_unoccupied_df.columns = [column_mapping.get(col, col) for col in display_unoccupied_df.columns]
                
                for col in display_unoccupied_df.columns:
                    if 'Time (h)' in col:
                        display_unoccupied_df[col] = display_unoccupied_df[col].round(2)
                
                st.dataframe(display_unoccupied_df, use_container_width=True)
            
            # Explanation of metrics
            with st.expander("📊 Understanding POD Time Metrics"):
                st.markdown("""
                ** Rework Time**: Time between tests within the same serial number (indicates retry attempts, debugging, or process delays).
                **⏸️ POD Unoccupied Time**: Total time POD has no activity (true POD idle time).
                **🔄 Between Serials Time**: Time between different serial numbers (setup time, changeover time, or scheduling gaps).
                **⚡ Active Time**: Test time + rework time within serials (total time POD was engaged with any serial number).
                """)
        else:
            st.info("No unoccupied time data available across PODs.")
