import streamlit as st
import pandas as pd
import io
import tempfile
import os
from datetime import datetime
from typing import TYPE_CHECKING
from pod_dash.core import PODUtilizationDashboard

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_export_data(dashboard: 'PODUtilizationDashboard'):
    """Show the data export page."""
    st.header("💾 Export & Download Data")
    
    if dashboard.processed_df is None or dashboard.cycles_df is None:
        st.warning("No processed data available for export.")
        return

    with st.spinner("Preparing export data..."):
        # Re-run analytics to get the necessary summary dataframes for the Excel export
        try:
            (
                _, compute_rack_stats, _, 
                nw_rack_stats, _, _, _
            ) = dashboard.get_family_analytics()
            
            # Get POD summary list data
            _, pod_utilization_data = dashboard.get_utilization_stats()
            
        except Exception as e:
            st.error(f"Error preparing summary data for export: {e}")
            return
            
        # Prepare the main cycles dataframe
        export_df = dashboard.cycles_df.copy()
        export_df.rename(columns={'POD':'POD_Location', 'Duration':'Duration_h', 'Steps_Count':'Total_Steps', 'Starting_Step':'Start_Step', 'Ending_Step':'End_Step', 'Serial Number':'Serial_Number'}, inplace=True)
        
        # --- Preview the export data ---
        if not export_df.empty:
            st.subheader(" Export Data Preview (Cycles)")
            st.dataframe(export_df[['Serial_Number', 'POD_Location', 'Rack Model', 'Status', 'Duration_h', 'Cycle_Type']].head(), use_container_width=True)
        else:
            st.info("No Cycles data available for export.")
            return
            
        # --- Export Options ---
        st.subheader("📄 Download Options")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # CSV download for cycles data
            cycles_csv = export_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="🔄 Download Cycles Data as CSV",
                data=cycles_csv,
                file_name=f"test_cycles_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                help="Download test cycles data as CSV file"
            )
        
        with col2:
            # Excel download with multiple sheets
            try:
                # Use tempfile to write the Excel file
                with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_file:
                    temp_filepath = tmp_file.name
                    with pd.ExcelWriter(temp_filepath, engine='openpyxl') as writer:
                        
                        # 1. Cycles sheet
                        if not export_df.empty:
                            export_df.to_excel(writer, sheet_name='Test_Cycles', index=False)
                        
                        # 2. Compute Rack Summary
                        if compute_rack_stats is not None and not compute_rack_stats.empty:
                            compute_rack_stats.to_excel(writer, sheet_name='Compute_Rack_Summary', index=False)
                        
                        # 3. NW Rack Summary
                        if nw_rack_stats is not None and not nw_rack_stats.empty:
                            nw_rack_stats.to_excel(writer, sheet_name='NW_Rack_Summary', index=False)

                        # 4. POD Utilization Summary
                        summary_data = []
                        if pod_utilization_data:
                            for item in pod_utilization_data:
                                summary_data.append({
                                    'POD_Location': item['Location'],
                                    'Total_POD_Utilization': f"{item['Total_Utilization']:.1f}%",
                                    'Test_Only_Utilization': f"{item['Test_Only_Utilization']:.1f}%",
                                    'Total_Test_Time': f"{item['Total_Test_Time']:.1f}h",
                                    'Total_Idle_Time_Within_Serials': f"{item['Total_Idle_Time_Within_Serials']:.1f}h",
                                    'Total_Active_Time': f"{item['Total_Active_Time']:.1f}h",
                                    'Unoccupied_Time': f"{item['Unoccupied_Time']:.1f}h"
                                })
                        
                        summary_df = pd.DataFrame(summary_data)
                        summary_df.to_excel(writer, sheet_name='POD_Utilization_Summary', index=False)
                    
                    # Read the file content
                    with open(temp_filepath, 'rb') as f:
                        excel_data = f.read()
                    
                    # Clean up the temporary file
                    os.unlink(temp_filepath)
                
                st.download_button(
                    label="📊 Download Complete Analysis as Excel",
                    data=excel_data,
                    file_name=f"complete_pod_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    help="Download complete analysis with multiple sheets"
                )
            except Exception as e:
                st.error(f"Error creating Excel file: {e}")


        # --- Data summary ---
        st.subheader("📊 Export Summary")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Records", len(export_df))
        with col2:
            st.metric("Unique PODs", int(export_df['POD_Location'].nunique()))
        with col3:
            st.metric("Unique Serials", int(export_df['Serial_Number'].nunique()))
        with col4:
            st.metric("Total Cycles", len(dashboard.cycles_df) if dashboard.cycles_df is not None else 0)
