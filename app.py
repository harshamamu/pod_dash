import streamlit as st
import pandas as pd
from datetime import datetime
import os
import sys


# --- FIX START: Add project root to path for local execution ---
if "pod_dash" not in sys.modules and os.path.basename(os.getcwd()) == "pod_dash":
    # If we are running from inside the pod_dash directory, add the parent directory to path
    sys.path.append(os.path.abspath(os.path.join(os.getcwd(), os.pardir)))
    
# Import core dashboard class and utility functions
from pod_dash.core import PODUtilizationDashboard
from pod_dash.data import load_static_data
from pod_dash.utils import debug_msg, initialize_session_state_constants
from pod_dash.pages import (
    show_timeline_dashboard, show_utilization_overview, show_rack_model_analysis, 
    show_cycle_time_analysis, show_worst_performers, show_cycles_analysis, 
    show_detailed_breakdown, show_export_data, show_nw_rack_dashboard
)

# Configure the page
st.set_page_config(
    page_title="POD Utilization Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main Streamlit application with navigation and data loading."""
    
    # Initialize all session state variables (including debug flags)
    initialize_session_state_constants()
    
    st.title("📊 Rack And POD Analytics Dashboard")
    st.markdown("---")

    # --- Sidebar Controls ---
    st.sidebar.header(" Controls")
    
    # DEBUG CONTROLS
    st.sidebar.markdown("---")
    st.sidebar.header("🐛 Debug Controls")
    
    debug_enabled = st.sidebar.checkbox(" Enable Debug Mode", value=st.session_state.debug_enabled, key="debug_master", help="Master switch for all debug messages")
    st.session_state.debug_enabled = debug_enabled
    
    if debug_enabled:
        st.sidebar.markdown("**Debug Categories:**")
        st.session_state.debug_preprocessing = st.sidebar.checkbox(" Data Preprocessing", value=st.session_state.debug_preprocessing)
        st.session_state.debug_analysis = st.sidebar.checkbox("🔍 Analysis Functions", value=st.session_state.debug_analysis) 
        st.session_state.debug_charts = st.sidebar.checkbox("📊 Chart Creation", value=st.session_state.debug_charts)
        st.session_state.debug_cycles = st.sidebar.checkbox("🔄 Cycle Extraction", value=st.session_state.debug_cycles)
    else:
        # If master is off, ensure all sub-flags are implicitly false
        st.session_state.debug_preprocessing = False
        st.session_state.debug_analysis = False
        st.session_state.debug_charts = False
        st.session_state.debug_cycles = False
    
    df = None
    
    # --- Data Loading ---
    st.sidebar.header("📂 Data Source")
    st.sidebar.markdown("---")
    
    data_options_map = {
        "Daily (default)": "/mnt/fileshares/Daily",
        "Weekly": "/mnt/fileshares/Weekly",
        "Monthly": "/mnt/fileshares/Monthly",
        "Upload Manually": None
    }
    
    data_option = st.sidebar.radio(
        "Select data source:",
        list(data_options_map.keys()),
        help="Choose to use pre-loaded static data or upload a new file"
    )
    
    if data_option != "Upload Manually":
        folder = data_options_map[data_option]
        
        # Load static data from that folder
        df, static_message = load_static_data(folder)
        
        if df is not None:
            st.sidebar.success(static_message)
            st.sidebar.info(f"📄 {len(df)} rows, {len(df.columns)} columns")
        else:
            st.sidebar.error(static_message)
            st.sidebar.markdown(f"**Error:** Folder `{folder}` not found or no files matched.")
        
    else:  # Upload New File
        uploaded_file = st.sidebar.file_uploader(
            "Upload Excel/CSV File",
            type=['xlsx', 'xls', 'csv'], 
            help="Upload your POD test data Excel or CSV file"
        )
        
        if uploaded_file is not None:
            try:
                if uploaded_file.name.endswith((".csv", ".txt")):
                    # Use utf-8 with error handling for robustness
                    df = pd.read_csv(uploaded_file, encoding="utf-8", errors="ignore") 
                else:
                    df = pd.read_excel(uploaded_file, engine="openpyxl")

                st.sidebar.success(f" File loaded successfully!")
                st.sidebar.info(f"📄 {len(df)} rows, {len(df.columns)} columns")
                
            except Exception as e:
                st.sidebar.error(f" Error loading file: {str(e)}")
    
    # --- Data Processing and Navigation ---
    if df is not None:
        try:
            # Initialize dashboard instance
            dashboard = PODUtilizationDashboard(df)
            
            with st.spinner("Processing data (Smart Detection, Cleaning, Cycle Extraction)..."):
                success, message = dashboard.preprocess_data()
            
            if success:
                st.sidebar.success(" Data processed successfully!")
                
                # Navigation menu logic
                page_options = [
                    ("📊 Timeline", show_timeline_dashboard),
                    ("📈 Utilization", show_utilization_overview), 
                    ("🧠 Rack Analysis", show_rack_model_analysis),
                    ("⏰ Rack Test Time", show_cycle_time_analysis),        
                    (" Worst Performers", show_worst_performers),
                    ("🔄 PassRate Analyzer", show_cycles_analysis),
                    ("🔍 Details", show_detailed_breakdown),
                    ("💾 Export", show_export_data),
                    ("🧪 NW Rack Focus", show_nw_rack_dashboard)
                ]
                
                # Horizontal Navigation Buttons
                st.markdown("### 🧭 Dashboard Navigation")
                cols = st.columns(len(page_options))
                
                page_keys = [item[0] for item in page_options]
                page_funcs = [item[1] for item in page_options]
                
                # Check for cached page selection
                if 'current_page_key' not in st.session_state:
                    st.session_state.current_page_key = page_keys[0] # Default to Timeline

                selected_page_key = st.session_state.current_page_key
                
                for i, page_name in enumerate(page_keys):
                    button_key = f"nav_{page_name.replace(' ', '_')}"
                    with cols[i]:
                        if st.button(page_name, key=button_key, use_container_width=True):
                            st.session_state.current_page_key = page_name
                            selected_page_key = page_name
                            # Rerun to switch page quickly
                            st.experimental_rerun()

                st.markdown("---")
                
                # Show selected page
                try:
                    page_index = page_keys.index(selected_page_key)
                    page_funcs[page_index](dashboard)
                except ValueError:
                    st.error("Error: Selected page not found.")
                
            else:
                st.error(f"Preprocessing failed: {message}")
                st.info("Please check the 'Debug Controls' for detailed logs on column detection or date cleaning errors.")
                
        except Exception as e:
            st.error(f" An unexpected error occurred during processing: {str(e)}")
            debug_msg(f"Full Error Trace: {e}", "general")
            
    else:
        # Welcome page
        st.markdown("""
        ## 🚀 Welcome to the Rack And POD Analytics Dashboard

        Please upload a data file or select a static data source from the sidebar to begin the analysis.

        This dashboard provides modular, cycle-based analytics for your manufacturing test data, focusing on:
        - **Timeline:** Cycle-based swimlane visualization of POD activity.
        - **Utilization:** Detailed analysis of POD activity, rework, and idle time.
        - **PassRate & Rack Analysis:** Performance metrics per test step and rack model.

        **Expected File Format:** The system uses smart detection but requires key columns like Serial Number, Start/End Date Time, Test Location (POD), Pass/Fail status, Route Step Name, and Rack Model.
        """)


if __name__ == "__main__":
    main()
