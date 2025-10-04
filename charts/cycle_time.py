import pandas as pd
import plotly.graph_objects as go
from typing import Optional, Dict, Any, Tuple
from pod_dash.utils import detect_outliers, get_color_map

def create_cycle_time_bar_chart(model_data: pd.DataFrame, model_name: str, exclude_outliers: bool, outlier_method: str) -> Tuple[Optional[go.Figure], Dict[str, Any]]:
    """Create cycle time bar chart for a specific model with optional outlier exclusion."""
    
    colors = get_color_map()
    
    if exclude_outliers:
        valid_indices, outlier_info = detect_outliers(model_data["Test Time (h)"], outlier_method)
        display_data = model_data.loc[valid_indices]
    else:
        display_data = model_data
        outlier_info = {'method': 'None (all data included)', 'outliers_count': 0, 'total_count': len(model_data), 'thresholds': 'N/A', 'reliability': 'All data displayed'}
    
    if len(display_data) == 0:
        return None, outlier_info
        
    fig = go.Figure()
    avg_time = display_data["Test Time (h)"].mean()
    
    fig.add_trace(go.Bar(
        x=display_data["Serial Number"].astype(str),
        y=display_data["Test Time (h)"],
        text=[f"{time:.1f}h" for time in display_data["Test Time (h)"]],
        textposition='auto',
        marker_color='#45B7D1',
        hovertemplate='<b>Serial: %{x}</b><br>' + 'Test Time: %{y:.1f}h<br>' + '<extra></extra>',
        name=f'{model_name} Test Times'
    ))
    
    fig.add_hline(y=avg_time, line_dash="dash", line_color=colors['PASS'], annotation_text=f"Avg: {avg_time:.2f}h", annotation_position="top left")

    fig.update_layout(
        title=f'Cycle Time per Serial - {model_name} (Avg: {avg_time:.2f}h)',
        xaxis_title='Serial Number',
        yaxis_title='Test Time (Hours)',
        height=400,
        showlegend=False,
        xaxis=dict(tickangle=45)
    )
    
    return fig, outlier_info

def create_prefix_overview_chart(cycle_time_df: pd.DataFrame, selected_prefix: str) -> Optional[go.Figure]:
    """Create overview chart showing average cycle time per model within a prefix."""
    
    prefix_data = cycle_time_df[cycle_time_df["Model Prefix"] == selected_prefix]
    
    if len(prefix_data) == 0:
        return None
    
    prefix_summary = []
    for model in sorted(prefix_data["Rack Model"].unique()):
        model_data = prefix_data[prefix_data["Rack Model"] == model]
        avg_time = model_data["Test Time (h)"].mean()
        serial_count = len(model_data)
        prefix_summary.append({"Model": model, "Avg Time (h)": avg_time, "Serials": serial_count})
    
    prefix_summary_df = pd.DataFrame(prefix_summary)
    
    fig = go.Figure()
    colors = get_color_map()
    
    fig.add_trace(go.Bar(
        x=prefix_summary_df["Model"],
        y=prefix_summary_df["Avg Time (h)"],
        text=[f"{time:.1f}h<br>({count} serials)" for time, count in zip(prefix_summary_df["Avg Time (h)"], prefix_summary_df["Serials"])],
        textposition='auto',
        marker_color=colors['PASS'],
        hovertemplate='<b>Model: %{x}</b><br>' + 'Avg Time: %{y:.1f}h<br>' + 'Serials: %{customdata}<br>' + '<extra></extra>',
        customdata=prefix_summary_df["Serials"],
        name=f'{selected_prefix} Models Overview'
    ))
    
    fig.update_layout(
        title=f'Average Cycle Time by {selected_prefix} Model',
        xaxis_title='Rack Model',
        yaxis_title='Average Test Time (Hours)',
        height=500,
        showlegend=False,
        xaxis=dict(tickangle=45)
    )
    
    return fig
