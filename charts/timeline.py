import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from typing import List, Optional
from pod_dash.utils import get_config_value, get_color_map

def create_cycle_timeline_chart(fig: go.Figure, cycles_df: pd.DataFrame, row: int, col: int, locations: List[str], x_start_index: int):
    """Creates a single swimlane subplot for a given list of POD locations."""
    color_map = get_color_map()
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    
    global_start = cycles_df['Start Date Time'].min()
    global_end = cycles_df['End Date Time'].max()
    
    if global_start is None or global_end is None:
        st.error("Cannot determine global timeline boundaries.")
        return

    for i, location in enumerate(locations):
        # Filter cycles for this location and sort
        location_cycles = cycles_df[cycles_df['POD'] == location].sort_values('Start Date Time')
        x_position = x_start_index + i
        
        pod_first_activity = location_cycles['Start Date Time'].min() if not location_cycles.empty else None
        pod_last_activity = location_cycles['End Date Time'].max() if not location_cycles.empty else None
        
        timeline_segments = []

        # STEP 1: Add INACTIVE segments
        # Before first activity
        if pod_first_activity is not None and global_start < pod_first_activity:
            timeline_segments.append({'start': global_start, 'end': pod_first_activity, 'serial': 'INACTIVE', 'status': 'INACTIVE', 'cycle_info': 'POD Inactive', 'color': color_map['INACTIVE'], 'type': 'inactive', 'duration': (pod_first_activity - global_start).total_seconds() / 3600})
        # After last activity
        if pod_last_activity is not None and pod_last_activity < global_end:
            timeline_segments.append({'start': pod_last_activity, 'end': global_end, 'serial': 'INACTIVE', 'status': 'INACTIVE', 'cycle_info': 'POD Inactive', 'color': color_map['INACTIVE'], 'type': 'inactive', 'duration': (global_end - pod_last_activity).total_seconds() / 3600})
        # If POD has NO activity at all
        if pod_first_activity is None:
            timeline_segments.append({'start': global_start, 'end': global_end, 'serial': 'INACTIVE', 'status': 'INACTIVE', 'cycle_info': 'POD Inactive', 'color': color_map['INACTIVE'], 'type': 'inactive', 'duration': (global_end - global_start).total_seconds() / 3600})

        # STEP 2: Add cycles and rework time (only if POD has cycles)
        if not location_cycles.empty:
            
            active_segments_temp = []
            
            # Group cycles by serial number
            for serial_number, serial_cycles in location_cycles.groupby(SN):
                serial_cycles = serial_cycles.sort_values('Start Date Time')
                
                # Process each cycle for this serial number
                for cycle_idx, (_, cycle) in enumerate(serial_cycles.iterrows()):
                    
                    # Determine cycle color and info
                    cycle_type = cycle.get('Cycle_Type', 'Compute')
                    if cycle_type == 'NW':
                        cycle_color = color_map['NW_RACK']
                        status_text = 'NW Test'
                        info_text = 'Single Test'
                    elif cycle['Status'] == 'PASS':
                        cycle_color = color_map['PASS']
                        status_text = 'PASS'
                        info_text = f"{cycle['Starting_Step']} → {cycle['Ending_Step']} ({cycle['Steps_Count']} steps)"
                    else: # FAIL or other status for Compute
                        cycle_color = color_map['FAIL']
                        status_text = 'FAIL'
                        info_text = f"{cycle['Starting_Step']} → {cycle['Ending_Step']} ({cycle['Steps_Count']} steps)"
                    
                    cycle_segment = {
                        'start': cycle['Start Date Time'], 'end': cycle['End Date Time'],
                        'serial': serial_number, 'status': status_text, 'cycle_info': info_text, 
                        'color': cycle_color, 'type': 'cycle', 'duration': cycle['Duration']
                    }
                    timeline_segments.append(cycle_segment)
                    active_segments_temp.append(cycle_segment)
                    
                    # Add rework time (REWORK/IDLE color) between cycles of the same serial
                    if cycle_idx < len(serial_cycles) - 1:
                        next_cycle = serial_cycles.iloc[cycle_idx + 1]
                        gap_start = cycle['End Date Time']
                        gap_end = next_cycle['Start Date Time']
                        
                        if gap_start < gap_end:
                            rework_segment = {
                                'start': gap_start, 'end': gap_end, 'serial': serial_number,
                                'status': 'REWORK', 'cycle_info': 'Rework Time',
                                'color': color_map['IDLE'], 'type': 'rework',
                                'duration': (gap_end - gap_start).total_seconds() / 3600
                            }
                            timeline_segments.append(rework_segment)
                            active_segments_temp.append(rework_segment)
            
            # STEP 3: Add unoccupied time segments (UNOCCUPIED color) between different serial numbers
            active_segments_temp.sort(key=lambda x: x['start'])
            
            for i_seg, segment in enumerate(active_segments_temp):
                if i_seg < len(active_segments_temp) - 1:
                    current_end = segment['end']
                    next_start = active_segments_temp[i_seg + 1]['start']
                    
                    # Add unoccupied time if there's a gap AND serial numbers are different
                    if current_end < next_start and segment['serial'] != active_segments_temp[i_seg + 1]['serial']:
                        timeline_segments.append({
                            'start': current_end, 'end': next_start, 'serial': 'UNOCCUPIED',
                            'status': 'UNOCCUPIED', 'cycle_info': 'POD Unoccupied',
                            'color': color_map['UNOCCUPIED'], 'type': 'unoccupied',
                            'duration': (next_start - current_end).total_seconds() / 3600
                        })
        
        # Sort ALL segments by start time for proper rendering
        timeline_segments.sort(key=lambda x: x['start'])
        
        # STEP 4: Draw all segments
        for segment in timeline_segments:
            start_time = segment['start']
            end_time = segment['end']
            color = segment['color']
            segment_type = segment['type']
            status = segment['status']
            serial = segment.get('serial', location)
            cycle_info = segment['cycle_info']
            duration = segment['duration']
            
            # Create hover text
            if segment_type == 'cycle':
                hover_text = f'Serial: {serial}<br>Location: {location}<br>Status: {status}<br>Cycle: {cycle_info}<br>Duration: {duration:.1f}h'
            elif segment_type == 'rework':
                hover_text = f'Serial: {serial}<br>Location: {location}<br>Status: REWORK TIME<br>Duration: {duration:.1f}h'
            elif segment_type == 'inactive':
                hover_text = f'Location: {location}<br>Status: POD INACTIVE<br>Duration: {duration:.1f}h'
            else:  # unoccupied
                hover_text = f'Location: {location}<br>Status: POD UNOCCUPIED<br>Duration: {duration:.1f}h'
            
            # Add border color for different segment types
            border_color = 'black'
            border_width = 1
            if segment_type == 'cycle':
                border_width = 2
            
            fig.add_trace(
                go.Scatter(
                    x=[x_position - 0.4, x_position + 0.4, x_position + 0.4, x_position - 0.4, x_position - 0.4],
                    y=[start_time, start_time, end_time, end_time, start_time],
                    fill='toself',
                    fillcolor=color,
                    line=dict(color=border_color, width=border_width),
                    mode='lines',
                    showlegend=False,
                    hoverinfo='text',
                    text=hover_text,
                    hovertemplate=hover_text + "<extra></extra>"
                ),
                row=row, col=col
            )
            
    # Add custom legend entries (Only add once in the first subplot: row=1, col=1)
    if row == 1 and col == 1:
        legend_added = set()
        legend_items = [
            ('PASS CYCLE', color_map['PASS']),
            ('FAIL CYCLE', color_map['FAIL']),
            ('NW RACK TEST', color_map['NW_RACK']), 
            ('REWORK TIME', color_map['IDLE']),
            ('UNOCCUPIED', color_map['UNOCCUPIED']),
            ('POD INACTIVE', color_map['INACTIVE'])
        ]
        
        for status, color in legend_items:
            if status not in legend_added:
                fig.add_trace(
                    go.Scatter(
                        x=[None], 
                        y=[None],
                        mode='markers',
                        marker=dict(
                            size=10, 
                            color=color,
                            line=dict(color='black', width=1) if color in [color_map['UNOCCUPIED'], color_map['INACTIVE']] else dict()
                        ),
                        name=status,
                        legendgroup=status,
                        showlegend=True
                    ),
                    row=row, col=col
                )
                legend_added.add(status)
    
    # Update x-axis with POD locations only
    fig.update_xaxes(
        tickvals=list(range(len(locations))),
        ticktext=locations,
        title_text="POD Locations",
        row=row, col=col,
        tickangle=0
    )
    
    # Update y-axis for time
    fig.update_yaxes(
        tickformat='%H:%M<br>%b %d',
        row=row, col=col,
        autorange=True,
        showticklabels=(col == 1),
        title_text="Timeline" if col == 1 else None
    )

def create_swim_lane_diagram(cycles_df: pd.DataFrame, all_locations: List[str]) -> Optional[go.Figure]:
    """Create the main swim lane diagram, divided into two RTR panels (Stacked)."""
    
    RTR1_MAX = get_config_value("RACKS", "RTR1_MAX", 22)
    RTR2_MAX = get_config_value("RACKS", "RTR2_MAX", 38)
    
    # Group PODs for visualization
    rtr1_locations = [loc for loc in all_locations if loc.startswith('R') and loc[1:].isdigit() and 1 <= int(loc[1:]) <= RTR1_MAX]
    rtr2_locations = [loc for loc in all_locations if loc.startswith('R') and loc[1:].isdigit() and (RTR1_MAX + 1) <= int(loc[1:]) <= RTR2_MAX]

    if not rtr1_locations and not rtr2_locations:
        st.warning("No R-locations detected or configured for visualization.")
        return None

    # Use 2 rows and 1 column for the STACKED view
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('RTR – Rack Test Room 1 (R1 - R22)', 'RTR – Rack Test Room 2 (R23 - R38)'),
        specs=[[{"secondary_y": False}], [{"secondary_y": False}]],
        vertical_spacing=0.08
    )
    
    # Update font size for subplot titles
    fig.update_annotations(
        font=dict(size=26, color="darkblue")
    )
    
    # Populate the first subplot (RTR-1)
    create_cycle_timeline_chart(fig, cycles_df, row=1, col=1, locations=rtr1_locations, x_start_index=0)
                                        
    # Populate the second subplot (RTR-2)
    create_cycle_timeline_chart(fig, cycles_df, row=2, col=1, locations=rtr2_locations, x_start_index=0)
    
    # Update layout
    fig.update_layout(
        height=1200, 
        showlegend=True,
        legend=dict(
            orientation="h", 
            yanchor="bottom",
            y=1.02, 
            xanchor="right",
            x=1
        )
    )
    
    return fig
