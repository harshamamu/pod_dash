import streamlit as st
from typing import TYPE_CHECKING
# Note: initialize_session_state_constants is defined here to prevent circular imports.

def initialize_session_state_constants():
    """Sets initial debug state and analysis constants in Streamlit's session state."""
    # Initialize debug flags
    if 'debug_enabled' not in st.session_state:
        st.session_state.debug_enabled = False
        st.session_state.debug_preprocessing = False
        st.session_state.debug_analysis = False
        st.session_state.debug_charts = False
        st.session_state.debug_cycles = False
        
    # Initialize dynamic analysis state
    if 'analysis_hours' not in st.session_state:
        st.session_state.analysis_hours = 24
    if 'detected_period' not in st.session_state:
        st.session_state.detected_period = "Daily Analysis"
    if 'reference_time' not in st.session_state:
        st.session_state.reference_time = None
    if 'cutoff_time' not in st.session_state:
        st.session_state.cutoff_time = None


def debug_msg(message: str, category: str = "analysis"):
    """
    Displays debug messages based on the current session state settings.
    Categories: "general", "preprocessing", "analysis", "charts", "cycles".
    """
    # Ensure session state is initialized before checking flags
    initialize_session_state_constants()
    
    if st.session_state.debug_enabled:
        # General debug messages are always shown if debug is enabled
        if category == "general":
            st.info(f"💡 [GENERAL] {message}")
            return
            
        # Specific category checks
        if category == "preprocessing" and st.session_state.debug_preprocessing:
            st.info(f"⚙️ [PREP] {message}")
        elif category == "analysis" and st.session_session.debug_analysis:
            st.info(f"🔍 [ANLY] {message}")
        elif category == "charts" and st.session_state.debug_charts:
            st.info(f"📈 [CHRT] {message}")
        elif category == "cycles" and st.session_state.debug_cycles:
            st.info(f"🔄 [CYCLE] {message}")
