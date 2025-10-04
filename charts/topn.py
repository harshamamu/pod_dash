import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pod_dash.utils import get_color_map

def create_top_serials_chart(top_serials: pd.DataFrame) -> go.Figure:
    """Create bar chart showing top N serial numbers with longest test time."""
    if top_serials is None or top_serials.empty: return go.Figure()
    
    colors = get_color_map()
    
    serial_labels = [str(serial) for serial in top_serials['Serial_Number']]
    
    # Ensure Total_Tests exists (it might be 1 for NW racks)
    if 'Total_Tests' not in top_serials.columns:
        top_serials['Total_Tests'] = 0

    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=serial_labels,
        y=top_serials['Total_Test_Time'],
        text=[f"{time:.1f}h" for time in top_serials['Total_Test_Time']],
        textposition='auto',
        marker_color=colors['TOP_PERFORMER'],
        width=0.5,
        hovertemplate='<b>Serial: %{x}</b><br>' +
                      'Total Test Time: %{y:.1f}h<br>' +
                      'POD Location: %{customdata[0]}<br>' +
                      'Rack Model: %{customdata[1]}<br>' +
                      'Total Steps/Tests: %{customdata[2]}<br>' +
                      '<extra></extra>',
        customdata=list(zip(top_serials['POD_Location'], 
                        top_serials['Rack_Model'], 
                        top_serials['Total_Tests'].astype(int))),
        name='Worst Performing Serial Numbers'
    ))
    
    analysis_days = getattr(st.session_state, 'analysis_days', 1)
    top_count = 10 if analysis_days >= 7 else 5
    dynamic_title = f'Worst {top_count} Performing Serial Numbers - Longest Test Time (Key Route Steps Only)'

    fig.update_layout(
        title=dynamic_title,
        xaxis_title='Serial Number',
        yaxis_title='Test Time (Hours)',
        height=500,
        showlegend=False,
        bargap=0.2,
        xaxis=dict(
            tickangle=45,
            type='category',
            categoryorder='total descending'
        ),
        margin=dict(b=100)
    )
                
    return fig

def create_top_pods_rework_chart(top_5_pods_rework: pd.DataFrame) -> go.Figure:
    """Create bar chart showing top 5 PODs with most rework time."""
    if top_5_pods_rework is None or top_5_pods_rework.empty: return go.Figure()
        
    # Validation
    required_columns = ['POD_Location', 'Total_Rework_Time', 'Total_Test_Time', 'Unique_Serials']
    if not all(col in top_5_pods_rework.columns for col in required_columns):
        st.error(f"Missing columns in rework data: {required_columns}")
        return go.Figure()
        
    colors = get_color_map()
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=top_5_pods_rework['POD_Location'],
        y=top_5_pods_rework['Total_Rework_Time'],
        text=[f"{time:.1f}h" for time in top_5_pods_rework['Total_Rework_Time']],
        textposition='auto',
        marker_color=colors['TOP_REWORK'],
        hovertemplate='<b>POD: %{x}</b><br>' +
                      'Total Rework Time: %{y:.1f}h<br>' +
                      'Total Test Time: %{customdata[0]:.1f}h<br>' +
                      'Unique Serials: %{customdata[1]}<br>' +
                      '<extra></extra>',
        customdata=list(zip(top_5_pods_rework['Total_Test_Time'], 
                           top_5_pods_rework['Unique_Serials'].astype(int))),
        name='Top 5 PODs by Rework Time'
    ))
    
    fig.update_layout(
        title='Top 5 PODs with Most Rework Time (Within Serial Numbers)',
        xaxis_title='POD Location',
        yaxis_title='Rework Time (Hours)',
        height=500,
        showlegend=False
    )
    
    return fig

def create_top_pods_unoccupied_chart(top_5_pods_unoccupied: pd.DataFrame) -> go.Figure:
    """Create bar chart showing top 5 PODs with most unoccupied time (True POD Idle)."""
    if top_5_pods_unoccupied is None or top_5_pods_unoccupied.empty: return go.Figure()
        
    # Validation
    required_columns = ['POD_Location', 'POD_Unoccupied_Time', 'Total_Active_Time', 'Between_Serials_Time', 'Unique_Serials']
    if not all(col in top_5_pods_unoccupied.columns for col in required_columns):
        st.error(f"Missing columns in unoccupied data: {required_columns}")
        return go.Figure()
        
    colors = get_color_map()
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=top_5_pods_unoccupied['POD_Location'],
        y=top_5_pods_unoccupied['POD_Unoccupied_Time'],
        text=[f"{time:.1f}h" for time in top_5_pods_unoccupied['POD_Unoccupied_Time']],
        textposition='auto',
        marker_color=colors['TOP_UNOCCUPIED'],
        hovertemplate='<b>POD: %{x}</b><br>' +
                      'POD Unoccupied Time: %{y:.1f}h<br>' +
                      'Total Active Time: %{customdata[0]:.1f}h<br>' +
                      'Between Serials Time: %{customdata[1]:.1f}h<br>' +
                      'Unique Serials: %{customdata[2]}<br>' +
                      '<extra></extra>',
        customdata=list(zip(top_5_pods_unoccupied['Total_Active_Time'],
                           top_5_pods_unoccupied['Between_Serials_Time'], 
                           top_5_pods_unoccupied['Unique_Serials'].astype(int))),
        name='Top 5 PODs by Unoccupied Time'
    ))
    
    fig.update_layout(
        title='Top 5 PODs with Most Unoccupied Time (True POD Idle)',
        xaxis_title='POD Location',
        yaxis_title='Unoccupied Time (Hours)',
        height=500,
        showlegend=False
    )
    
    return fig
