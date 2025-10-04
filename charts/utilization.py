import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from typing import List, Dict, Any
from pod_dash.utils import get_color_map
import numpy as np

def create_utilization_bar_chart(pod_utilization_data: List[Dict[str, Any]]) -> go.Figure:
    """Create utilization bar chart with total and test-only utilization per POD."""
    
    colors = get_color_map()
    
    locations = [item['Location'] for item in pod_utilization_data]
    total_utilizations = [item['Total_Utilization'] for item in pod_utilization_data]
    test_utilizations = [item['Test_Only_Utilization'] for item in pod_utilization_data]
    
    detected_period = getattr(st.session_state, 'detected_period', 'Daily')
    analysis_hours = getattr(st.session_state, 'analysis_hours', 24)
    
    fig = go.Figure()
    
    # Total POD Utilization (Test + Rework/Idle within serial)
    fig.add_trace(go.Bar(
        x=locations,
        y=total_utilizations,
        name='Total POD Utilization',
        text=[f"{util:.1f}%" for util in total_utilizations],
        textposition='auto',
        marker_color=colors['UTIL_TOTAL'],
        hovertemplate='<b>%{x}</b><br>' +
                      'Total Utilization: %{y:.1f}%<br>' +
                      'Active Time: %{customdata[0]:.1f}h<br>' +
                      'Analysis Hours: %{customdata[1]}h<br>' +
                      '<extra></extra>',
        customdata=list(zip([item['Total_Active_Time'] for item in pod_utilization_data], 
                            [analysis_hours] * len(locations)))
    ))
    
    # Test-Only Utilization (Time spent actively running tests)
    fig.add_trace(go.Bar(
        x=locations,
        y=test_utilizations,
        name='Test-Only Utilization',
        text=[f"{util:.1f}%" for util in test_utilizations],
        textposition='auto',
        marker_color=colors['UTIL_TEST_ONLY'],
        hovertemplate='<b>%{x}</b><br>' +
                      'Test-Only Utilization: %{y:.1f}%<br>' +
                      'Test Busy Time: %{customdata[0]:.1f}h<br>' +
                      'Analysis Hours: %{customdata[1]}h<br>' +
                      '<extra></extra>',
        customdata=list(zip([item['Total_Test_Time'] for item in pod_utilization_data], 
                            [analysis_hours] * len(locations)))
    ))
    
    fig.update_layout(
        title=f'POD Utilization - {detected_period} Analysis ({analysis_hours}h baseline)',
        xaxis_title='POD Locations',
        yaxis_title='Utilization (%)',
        yaxis=dict(range=[0, 100]),
        height=500,
        barmode='group',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    return fig

def create_daily_utilization_trend_chart(daily_trend_df: pd.DataFrame) -> Optional[go.Figure]:
    """Create a BAR chart showing daily utilization trend combined across all PODs."""
    if daily_trend_df.empty: return None
    
    colors = get_color_map()
    
    fig = go.Figure()
    
    # Create x-axis labels with both day name and date
    x_labels = [f"{row['Day_of_Week']}<br>{row['Date'].strftime('%m/%d')}" 
                for _, row in daily_trend_df.iterrows()]
    
    # Total Utilization BARS
    fig.add_trace(go.Bar(
        x=x_labels,
        y=daily_trend_df['Total_Utilization'],
        name='Total POD Utilization',
        marker_color=colors['UTIL_TOTAL'],
        text=[f"{util:.1f}%" for util in daily_trend_df['Total_Utilization']],
        textposition='auto',
        hovertemplate='<b>%{x}</b><br>' +
                    'Total Utilization: %{y:.1f}%<br>' +
                    'Active PODs: %{customdata[0]}<br>' +
                    'Total Test Time: %{customdata[1]:.1f}h<br>' +
                    'Total Idle Time: %{customdata[2]:.1f}h<br>' +
                    '<extra></extra>',
        customdata=list(zip(daily_trend_df['Active_PODs'], 
                        daily_trend_df['Total_Test_Time'],
                        daily_trend_df['Total_Idle_Time']))
    ))
    
    # Test-Only Utilization BARS
    fig.add_trace(go.Bar(
        x=x_labels,
        y=daily_trend_df['Test_Only_Utilization'],
        name='Test-Only Utilization',
        marker_color=colors['UTIL_TEST_ONLY'],
        text=[f"{util:.1f}%" for util in daily_trend_df['Test_Only_Utilization']],
        textposition='auto',
        hovertemplate='<b>%{x}</b><br>' +
                    'Test-Only Utilization: %{y:.1f}%<br>' +
                    'Active PODs: %{customdata[0]}<br>' +
                    'Total Test Time: %{customdata[1]:.1f}h<br>' +
                    '<extra></extra>',
        customdata=list(zip(daily_trend_df['Active_PODs'], 
                        daily_trend_df['Total_Test_Time']))
    ))
    
    # Average reference lines
    avg_total = daily_trend_df['Total_Utilization'].mean()
    avg_test_only = daily_trend_df['Test_Only_Utilization'].mean()
    
    fig.add_hline(
        y=avg_total, 
        line_dash="dash", 
        line_color=colors['UTIL_TOTAL'],
        annotation_text=f"Avg Total: {avg_total:.1f}%",
        annotation_position="top right"
    )
    
    fig.add_hline(
        y=avg_test_only, 
        line_dash="dash", 
        line_color=colors['UTIL_TEST_ONLY'],
        annotation_text=f"Avg Test-Only: {avg_test_only:.1f}%",
        annotation_position="bottom right"
    )
    
    fig.update_layout(
        title='Daily POD Utilization Trend - Combined All PODs (R1-R38+)',
        xaxis_title='Day of Week',
        yaxis_title='Utilization (%)',
        yaxis=dict(range=[0, 100]),
        height=500,
        barmode='group',
        hovermode='x unified',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    return fig

def create_daily_breakdown_table(daily_trend_df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """Create a detailed breakdown table for daily utilization."""
    if daily_trend_df.empty: return None
    
    # Create display dataframe
    display_df = daily_trend_df.copy()
    display_df['Date_Display'] = display_df['Date'].apply(lambda x: x.strftime('%Y-%m-%d'))
    
    # Select and rename columns for display
    display_columns = [
        'Date_Display', 'Day_of_Week', 'Total_Utilization', 'Test_Only_Utilization',
        'Total_Test_Time', 'Total_Idle_Time', 'Active_PODs'
    ]
    
    display_df = display_df[display_columns]
    display_df.columns = [
        'Date', 'Day', 'Total Util (%)', 'Test Only (%)', 
        'Test Time (h)', 'Idle Time (h)', 'Active PODs'
    ]
    
    # Round numeric columns
    numeric_columns = ['Total Util (%)', 'Test Only (%)', 'Test Time (h)', 'Idle Time (h)']
    for col in numeric_columns:
        display_df[col] = display_df[col].round(1)
    
    return display_df
