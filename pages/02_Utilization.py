import streamlit as st
import pandas as pd
from typing import TYPE_CHECKING
from pod_dash.utils import debug_msg
from pod_dash.core import PODUtilizationDashboard

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_utilization_overview(dashboard: 'PODUtilizationDashboard'):
    """Show the utilization overview page with daily trend analysis."""
    st.header("📈 POD Utilization Overview")
    
    if dashboard.processed_data is None:
        st.warning("No processed data available for utilization analysis.")
        return

    with st.spinner("Calculating utilization metrics..."):
        # Get individual POD stats and list data for charts
        stats, pod_utilization_data = dashboard.get_utilization_stats()
        
        # Get daily trend data (only if period > 24h)
        daily_trend_df, trend_error = dashboard.get_daily_utilization_trend()
        
        # --- 1. Daily Utilization Trend ---
        if daily_trend_df is not None:
            st.subheader("📈 Daily Utilization Trend - Combined All PODs")
            st.markdown("""
            **Daily Trend Analysis:** Shows total utilization across **all active PODs combined** for each day.
            - Helps identify weekday patterns and utilization trends.
            """)
            
            trend_chart = dashboard.create_daily_utilization_trend_chart(daily_trend_df)
            if trend_chart:
                st.plotly_chart(trend_chart, use_container_width=True)
            
            # Daily Breakdown Table
            st.subheader(" Daily Breakdown Details")
            breakdown_table = dashboard.create_daily_breakdown_table(daily_trend_df)
            if breakdown_table is not None:
                st.dataframe(breakdown_table, use_container_width=True)
            
            # Daily trend insights
            if len(daily_trend_df) > 1:
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    best_day = daily_trend_df.loc[daily_trend_df['Total_Utilization'].idxmax()]
                    st.metric("Best Utilization Day", f"{best_day['Day_of_Week']}: {best_day['Total_Utilization']:.1f}%")
                
                with col2:
                    worst_day = daily_trend_df.loc[daily_trend_df['Total_Utilization'].idxmin()]
                    st.metric("Lowest Utilization Day", f"{worst_day['Day_of_Week']}: {worst_day['Total_Utilization']:.1f}%")
                
                with col3:
                    utilization_range = daily_trend_df['Total_Utilization'].max() - daily_trend_df['Total_Utilization'].min()
                    st.metric("Daily Variation", f"{utilization_range:.1f}%", help="Difference between highest and lowest daily utilization")
        
        else:
            if trend_error: debug_msg(f"ℹ️ Daily Trend: {trend_error}", "analysis")
            st.info("Daily trend not applicable for single-day analysis or limited data.")
        
        # --- 2. Individual POD Utilization ---
        st.subheader("📊 Individual POD Utilization")
        st.markdown(f"Analysis Period: **{getattr(st.session_state, 'detected_period', 'N/A')}**")
        
        if pod_utilization_data:
            utilization_fig = dashboard.create_utilization_bar_chart(pod_utilization_data)
            st.plotly_chart(utilization_fig, use_container_width=True)
        else:
            st.warning("No POD utilization data generated.")

        
        # --- 3. Overall Key Metrics Summary ---
        st.subheader("📊 Overall Summary")
        col1, col2, col3, col4 = st.columns(4)
        total_pods = len(pod_utilization_data)
        
        if total_pods > 0:
            avg_utilization = sum(item['Total_Utilization'] for item in pod_utilization_data) / total_pods
            avg_test_utilization = sum(item['Test_Only_Utilization'] for item in pod_utilization_data) / total_pods
            total_test_time = sum(item['Total_Test_Time'] for item in pod_utilization_data)
            
            with col1:
                st.metric("Average POD Utilization", f"{avg_utilization:.1f}%")
            with col2:
                st.metric("Average Test Utilization", f"{avg_test_utilization:.1f}%")
            with col3:
                st.metric("Total Test Time (Throughput)", f"{total_test_time:.1f}h")
            with col4:
                st.metric("Active PODs", f"{total_pods}")
        else:
            st.info("No active PODs found in the current timeframe.")
