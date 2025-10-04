import streamlit as st
import pandas as pd
import io
from datetime import datetime
from typing import TYPE_CHECKING
from pod_dash.utils import debug_msg
from pod_dash.core import PODUtilizationDashboard
from pod_dash.utils import detect_outliers

if TYPE_CHECKING:
    from pod_dash.core import PODUtilizationDashboard

def show_cycle_time_analysis(dashboard: 'PODUtilizationDashboard'):
    """Show the cycle time analysis page - strict sequence logic."""
    st.header("⏰ Rack Test Time Analysis")
    st.markdown("**Strict sequence matching:** `Rack Test → K2_L12_3 → RPT → RLT → AUTO_FVT`")
    debug_msg("💡 Note: This analysis requires EXACT sequence with no duplicates or missing steps", "general")
    
    if dashboard.processed_df is None:
        st.warning("No data available. Please load and process a file.")
        return

    with st.spinner("Generating cycle time data..."):
        # Generate cycle time data using strict matching
        cycle_time_df = dashboard.get_cycle_time_data()
        
        if cycle_time_df.empty:
            st.warning(" No complete sequences found with strict matching!")
            debug_msg("Try the flexible 'Rack Analysis' page for partial sequences.", "general")
            return
        
        debug_msg(f" Found {len(cycle_time_df)} complete sequences with strict matching", "analysis")
    
    # Sidebar controls
    st.sidebar.markdown("---")
    st.sidebar.header("### ⏰ Cycle Time Controls")
    
    # Prefix selection
    prefixes = sorted(cycle_time_df["Model Prefix"].dropna().unique())
    selected_prefix = st.sidebar.selectbox("Select Rack Model Prefix", prefixes, key="ct_prefix")
    
    # Get models for selected prefix
    filtered_models = sorted(cycle_time_df[cycle_time_df["Model Prefix"] == selected_prefix]["Rack Model"].unique())
    
    # Model selection
    st.sidebar.markdown("### Select Rack Models:")
    selected_models = []
    
    for model in filtered_models:
        if st.sidebar.checkbox(model, key=f"ct_{model}"):
            selected_models.append(model)
    
    # Outlier detection settings
    st.sidebar.markdown("### Outlier Detection")
    exclude_outliers = st.sidebar.checkbox("Exclude Outliers", value=False, key="ct_outliers")
    
    outlier_method = "Quartile-based (IQR)"
    if exclude_outliers:
        outlier_method = st.sidebar.selectbox(
            "Method:",
            options=[
                "Quartile-based (IQR)",
                "Mean ± Standard Deviation", 
                "Top Percentile Removal",
                "Modified Z-Score",
                "Domain-Specific (Median Multiple)"
            ],
            key="ct_outlier_method"
        )
    
    # --- Download Button for Prefix ---
    st.sidebar.markdown("---")
    prefix_models = cycle_time_df[cycle_time_df["Model Prefix"] == selected_prefix]["Rack Model"].unique()
    
    # Generate summary for download (using IQR for stability)
    all_prefix_summary = []
    for model in sorted(prefix_models):
        model_data = cycle_time_df[cycle_time_df["Rack Model"] == model]
        total = len(model_data)
        
        valid_indices, _ = detect_outliers(model_data["Test Time (h)"], "Quartile-based (IQR)")
        no_outliers_data = model_data.loc[valid_indices]
        
        all_prefix_summary.append({
            "Rack Model": model,
            "Avg Test Time (h) - All": model_data["Test Time (h)"].mean() if total > 0 else 0,
            "Avg Test Time (h) - No Outliers (IQR)": no_outliers_data["Test Time (h)"].mean() if len(no_outliers_data) > 0 else (model_data["Test Time (h)"].mean() if total > 0 else 0),
            "Complete Serials (No Outliers)": len(no_outliers_data),
            "Total Serials (All Data)": total
        })
    
    all_prefix_summary_df = pd.DataFrame(all_prefix_summary)
    all_prefix_detailed_df = cycle_time_df[cycle_time_df["Model Prefix"] == selected_prefix].copy()
    
    # Create download
    prefix_output = io.BytesIO()
    with pd.ExcelWriter(prefix_output, engine="openpyxl") as writer:
        all_prefix_summary_df.to_excel(writer, index=False, sheet_name="Summary")
        all_prefix_detailed_df.to_excel(writer, index=False, sheet_name="All Serials")
    prefix_output.seek(0)
    
    st.sidebar.download_button(
        label=f"📥 Download All {selected_prefix} Data",
        data=prefix_output,
        file_name=f"cycle_time_{selected_prefix}_analysis.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="ct_download_prefix"
    )
    
    # --- Main content area ---
    if not selected_models:
        # Show prefix overview
        st.subheader(f"📊 {selected_prefix} Rack Models Overview")
        
        overview_chart = dashboard.create_prefix_overview_chart(cycle_time_df, selected_prefix)
        if overview_chart:
            st.plotly_chart(overview_chart, use_container_width=True)
        
        # Show summary table
        st.markdown("### Summary Table")
        display_summary = all_prefix_summary_df.copy()
        for col in display_summary.columns:
            if 'Avg Test Time (h)' in col:
                display_summary[col] = display_summary[col].round(2)
        st.dataframe(display_summary, use_container_width=True)
        
        debug_msg(f"💡 Tip: Select individual models from the sidebar to view detailed analysis.", "general")
    
    else:
        # Show detailed analysis for selected models
        for model in selected_models:
            model_data = cycle_time_df[cycle_time_df["Rack Model"] == model]
            
            st.subheader(f"📊 {model}")
            
            # Create bar chart
            chart, outlier_info = dashboard.create_cycle_time_bar_chart(
                model_data, model, exclude_outliers, outlier_method
            )
            
            if chart is not None:
                # Show outlier info
                if exclude_outliers:
                    debug_msg(f"ℹ️ Outlier Detection: {outlier_info['method']} | Found {outlier_info['outliers_count']} outliers | Thresholds: {outlier_info['thresholds']} | Sample: {outlier_info['total_count']} serials | {outlier_info['reliability']}", "analysis")
                else:
                    debug_msg(f"ℹ️ Data Display: All data included | Sample: {outlier_info['total_count']} serials", "analysis")
                
                st.plotly_chart(chart, use_container_width=True)
                
                # Show data table
                if exclude_outliers:
                    valid_indices, _ = detect_outliers(model_data["Test Time (h)"], outlier_method)
                    display_data = model_data.loc[valid_indices]
                else:
                    display_data = model_data
                
                display_cols = ['Serial Number', 'Test Time (h)', 'Start Time', 'End Time']
                display_df = display_data[display_cols].copy()
                display_df['Test Time (h)'] = display_df['Test Time (h)'].round(2)
                st.dataframe(display_df, use_container_width=True)
            else:
                st.warning(" No data to display after outlier removal")
        
        # Summary report for comparison
        if len(selected_models) >= 1:
            st.markdown("---")
            st.subheader(" Summary Report (Selected Models)")
            
            summary_df = dashboard.get_cycle_time_summary(
                cycle_time_df, selected_models, exclude_outliers, outlier_method
            )
            
            # Round numeric columns
            for col in summary_df.columns:
                 if 'Avg Test Time (h)' in col:
                     summary_df[col] = summary_df[col].round(2)
            
            st.dataframe(summary_df, use_container_width=True)
