import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from typing import TYPE_CHECKING
from pod_dash.utils import debug_msg
from pod_dash.core import PODUtilizationDashboard

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_rack_model_analysis(dashboard: 'PODUtilizationDashboard'):
    """"Show the rack model analysis page."""
    st.header("🧠 Rack Model Analysis")
    st.markdown("**Analysis based on available test steps in your data**")

    if dashboard.processed_df is None:
        st.warning("No data available. Please load and process a file.")
        return

    with st.spinner("Generating rack model analytics..."):
        try:
            # Returns: (individual_step_analysis, compute_rack_stats, top_compute_serials, nw_rack_stats, top_nw_serials, top_5_pods_rework, top_5_pods_unoccupied)
            analysis_result = dashboard.get_family_analytics()
            
            if analysis_result is None:
                st.error("No analysis data available.")
                return
                
            (
                individual_step_analysis, compute_rack_stats, top_compute_serials, 
                nw_rack_stats, top_nw_serials, _, _
            ) = analysis_result

        except Exception as e:
            st.error(f"Error in analysis: {str(e)}")
            debug_msg(f"Error trace: {e}", "general")
            return
        
        # --- 1. Individual Step Analysis ---
        if individual_step_analysis:
            st.subheader("📊 Average Time per Route Step by Rack Model")
            st.markdown("*Individual analysis for each route step found in your data*")
            
            st.markdown("""
            <style>
            .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
                font-size: 20px !important;
                font-weight: 600 !important;
            }
            .stTabs [data-baseweb="tab-list"] button {
                height: 50px !important;
                padding: 0px 15px !important;
            }
            </style>
            """, unsafe_allow_html=True)
            
            step_names = list(individual_step_analysis.keys())
            tabs = st.tabs(step_names)
            
            for i, (step_name, step_data) in enumerate(individual_step_analysis.items()):
                with tabs[i]:
                    st.markdown(f"**Average time for '{step_name}' by Rack Model:**")
                    
                    if not step_data.empty:
                        fig = go.Figure()
                        
                        fig.add_trace(go.Bar(
                            x=step_data['Rack Model'],
                            y=step_data['Avg_Duration'],
                            text=[f"{time:.1f}h" for time in step_data['Avg_Duration']],
                            textposition='auto',
                            marker_color='#45B7D1',
                            hovertemplate='<b>Rack Model: %{x}</b><br>' +
                                        f'Avg {step_name} Time: ' + '%{y:.1f}h<br>' +
                                        'Test Count: %{customdata}<br>' +
                                        '<extra></extra>',
                            customdata=step_data['Count'],
                            name=f'{step_name} Time'
                        ))
                        
                        fig.update_layout(
                            title=f'Average {step_name} Time by Rack Model',
                            xaxis_title='Rack Model',
                            yaxis_title='Average Time (Hours)',
                            height=400,
                            showlegend=False
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                        
                        display_df = step_data.copy()
                        display_df.columns = ['Rack Model', 'Avg Time (h)', 'Test Count']
                        st.dataframe(display_df, use_container_width=True)
                    else:
                        st.info(f"No data available for {step_name}.")
                            
        # --- 2. Compute Rack Combined Analysis ---
        st.markdown("---")
        if not compute_rack_stats.empty:
            st.subheader("📈 Compute Rack Analysis - Combined Sequence")
            st.markdown("*Average time to complete a multi-step sequence per Rack Model*")
            
            # Rack Model Average Test Time Chart
            rack_chart = dashboard.create_family_test_time_chart(compute_rack_stats)
            if rack_chart:
                st.plotly_chart(rack_chart, use_container_width=True)
            
            # Rack stats table
            st.subheader(" Compute Rack Statistics")
            display_df = compute_rack_stats.copy()
            display_columns = ['Rack Model', 'Average_Test_Time', 'Complete_Serials', 'Incomplete_Serials', 'Total_Serials']
            
            display_df = display_df[display_columns].copy()
            display_df.columns = ['Rack Model', 'Avg Test Time (h)', 'Complete Serials', 'Incomplete Serials', 'Total Serials']
            display_df['Avg Test Time (h)'] = display_df['Avg Test Time (h)'].round(2)
            st.dataframe(display_df, use_container_width=True)
            
            # Summary info
            total_complete = compute_rack_stats['Complete Serials'].sum()
            total_incomplete = compute_rack_stats['Incomplete Serials'].sum()
            total_processed = total_complete + total_incomplete
            completion_rate = (total_complete / total_processed * 100) if total_processed > 0 else 0
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Complete Sequences", int(total_complete))
            with col2:
                st.metric("Incomplete Sequences", int(total_incomplete))
            with col3:
                st.metric("Overall Completion Rate", f"{completion_rate:.1f}%")
        
        else:
            st.info("No complete multi-step sequences found for Compute Racks.")
            
        # --- 3. NW Rack Analysis ---
        st.markdown("---")
        if not nw_rack_stats.empty:
            st.subheader("🌐 NW Rack Test Analysis (Single Step)")
            st.markdown("*Analysis for the single 'NW Rack Test' step by Rack Model*")
            
            nw_chart = dashboard.create_nw_rack_summary_chart(nw_rack_stats)
            if nw_chart:
                st.plotly_chart(nw_chart, use_container_width=True)
            
            st.subheader(" NW Rack Statistics")
            display_df = nw_rack_stats.copy()
            display_df.columns = ['Rack Model', 'Total Tests', 'Avg Duration (h)']
            display_df['Avg Duration (h)'] = display_df['Avg Duration (h)'].round(2)
            st.dataframe(display_df, use_container_width=True)
            
        else:
            st.info("No NW Rack Test data found for analysis.")
