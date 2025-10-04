import pandas as pd
import streamlit as st
import numpy as np
from typing import Tuple, Dict, Any, List
from pod_dash.utils import debug_msg, get_config_value

def generate_individual_step_analysis(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Generate average time per route step per rack model."""
    step_analysis = {}
    
    compute_steps_str = get_config_value("SEQUENCES", "COMPUTE_RACK_STEPS")
    nw_step = get_config_value("SEQUENCES", "NW_RACK_STEP")
    target_steps = [s.strip() for s in compute_steps_str.split(',')] + [nw_step]
    
    STEP = get_config_value("COLUMNS", "STEP_NAME")
    RACK_MODEL = get_config_value("COLUMNS", "RACK_MODEL")

    for step in target_steps:
        step_data = df[df[STEP] == step].copy()
        if not step_data.empty:
            rack_averages = step_data.groupby(RACK_MODEL)['Duration'].agg(['mean', 'count']).reset_index()
            rack_averages.columns = [RACK_MODEL, 'Avg_Duration', 'Count']
            rack_averages['Avg_Duration'] = rack_averages['Avg_Duration'].round(2)
            rack_averages = rack_averages.sort_values('Avg_Duration', ascending=False)
            step_analysis[step] = rack_averages
        
    return step_analysis

def generate_family_analytics(df: pd.DataFrame, cycles_df: pd.DataFrame) -> Tuple[
    Dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame, 
    pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
]:
    """Generate analytics for Compute, NW Racks, and POD rework/unoccupied time."""
    
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    LOCATION = get_config_value("COLUMNS", "LOCATION")
    RACK_MODEL = get_config_value("COLUMNS", "RACK_MODEL")
    START = get_config_value("COLUMNS", "START_TIME")
    END = get_config_value("COLUMNS", "END_TIME")

    # 1. Individual Step Analysis (uses raw data)
    individual_step_analysis = generate_individual_step_analysis(df)
    
    empty_df = pd.DataFrame()
    if cycles_df.empty:
        return (individual_step_analysis, empty_df, empty_df, empty_df, empty_df, empty_df, empty_df)

    # 2. Compute Rack Analytics
    compute_cycles_df = cycles_df[cycles_df.get('Cycle_Type', 'Compute') == 'Compute'].copy()
    compute_rack_stats, top_compute_serials = pd.DataFrame(), pd.DataFrame()
    
    if not compute_cycles_df.empty:
        serial_agg = compute_cycles_df.groupby(SN).agg(
            Total_Test_Time=('Duration', 'sum'),
            POD_Location=('POD', lambda x: x.mode().iat[0]),
            Rack_Model=(RACK_MODEL, lambda x: x.mode().iat[0]),
            Total_Tests=('Steps_Count', 'sum')
        ).reset_index()
        serial_agg.rename(columns={SN: 'Serial_Number'}, inplace=True)

        complete_cycles = compute_cycles_df[compute_cycles_df['Steps_Count'] == 5]
        if not complete_cycles.empty:
            compute_rack_stats = complete_cycles.groupby(RACK_MODEL).agg(
                Average_Test_Time=('Duration', 'mean'),
                Complete_Serials=(SN, 'nunique')
            ).reset_index()
            total_serials = compute_cycles_df.groupby(RACK_MODEL)[SN].nunique().reset_index(name='Total_Serials')
            compute_rack_stats = pd.merge(compute_rack_stats, total_serials, on=RACK_MODEL)
            compute_rack_stats['Incomplete_Serials'] = (compute_rack_stats['Total_Serials'] - compute_rack_stats['Complete_Serials'])
            compute_rack_stats = compute_rack_stats.sort_values('Average_Test_Time', ascending=False)

        analysis_days = getattr(st.session_state, 'analysis_days', 1)
        top_count = 10 if analysis_days >= 7 else 5
        top_compute_serials = serial_agg.nlargest(top_count, 'Total_Test_Time').copy()

    # 3. NW Rack Analytics
    nw_cycles_df = cycles_df[cycles_df.get('Cycle_Type', 'Compute') == 'NW'].copy()
    nw_rack_stats, top_nw_serials = pd.DataFrame(), pd.DataFrame()

    if not nw_cycles_df.empty:
        nw_rack_stats = nw_cycles_df.groupby(RACK_MODEL).agg(
            Total_Tests=(SN, 'count'),
            Avg_Duration=('Duration', 'mean')
        ).reset_index().sort_values('Total_Tests', ascending=False)

        top_nw_serials = nw_cycles_df.sort_values('Duration', ascending=False).head(5).copy()
        top_nw_serials.rename(columns={
            'Duration': 'Total_Test_Time', 'POD': 'POD_Location', SN: 'Serial_Number', RACK_MODEL: 'Rack_Model'
        }, inplace=True)
        top_nw_serials['Total_Tests'] = 1 


    # 4. POD Rework & Unoccupied (uses raw data)
    analysis_hours = getattr(st.session_state, 'analysis_hours', 24)

    def _pod_metrics(g: pd.DataFrame):
        g = g.sort_values(START)
        total_test = g['Duration'].sum()
        
        rework = 0.0
        for _, sg in g.groupby(SN):
            sg = sg.sort_values(START)
            if len(sg)>1:
                gaps = (sg[START].iloc[1:].values - sg[END].iloc[:-1].values)
                gaps_h = [max(0, x.astype('timedelta64[s]').astype(float)/3600.0) for x in gaps]
                rework += sum(gaps_h)
        
        spans = g.groupby(SN).agg(start=(START,'min'), end=(END,'max')).sort_values('start')
        between = 0.0
        if len(spans)>1:
            starts, ends = spans['start'].tolist()[1:], spans['end'].tolist()[:-1]
            diffs = [(s-e).total_seconds()/3600.0 for e,s in zip(ends,starts)]
            between = sum(d for d in diffs if d>0)
            
        total_active = total_test + rework
        unoccupied = max(analysis_hours - total_active, 0.0)
        
        return pd.Series({
            'POD_Location': g[LOCATION].iloc[0], 'Total_Rework_Time': rework,
            'Total_Test_Time': total_test, 'Total_Active_Time': total_active,
            'Between_Serials_Time': between, 'POD_Unoccupied_Time': unoccupied,
            'Unique_Serials': g[SN].nunique()
        })

    pod_agg = df.groupby(LOCATION).apply(_pod_metrics).reset_index(drop=True)
    top_5_pods_rework = pod_agg.sort_values('Total_Rework_Time',ascending=False).head(5).copy()
    top_5_pods_unoccupied = pod_agg.sort_values('POD_Unoccupied_Time',ascending=False).head(5).copy()

    return (
        individual_step_analysis, compute_rack_stats, top_compute_serials,
        nw_rack_stats, top_nw_serials, top_5_pods_rework, top_5_pods_unoccupied
    )

def generate_cycle_time_data(df: pd.DataFrame) -> pd.DataFrame:
    """Generate cycle time data using STRICT sequence matching for Rack Test Time page."""
    
    required_sequence_str = get_config_value("SEQUENCES", "STRICT_SEQUENCE")
    required_sequence = [s.strip() for s in required_sequence_str.split(',')]
    
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    START = get_config_value("COLUMNS", "START_TIME")
    END = get_config_value("COLUMNS", "END_TIME")
    STATUS = get_config_value("COLUMNS", "PASS_FAIL")
    STEP = get_config_value("COLUMNS", "STEP_NAME")
    RACK_MODEL = get_config_value("COLUMNS", "RACK_MODEL")

    df_filtered = df[df[STEP].isin(required_sequence) & (df[STATUS] == "PASS")]
    df_filtered = df_filtered.sort_values(by=[SN, START])
    
    serial_test_times = []
    
    for serial, group in df_filtered.groupby(SN):
        steps = list(group[STEP])
        
        if steps == required_sequence:
            start_time = group.iloc[0][START]
            end_time = group.iloc[-1][END]
            duration_hours = (end_time - start_time).total_seconds() / 3600
            rack_model = group.iloc[0][RACK_MODEL]
            
            serial_test_times.append({
                "Serial Number": serial, "Rack Model": rack_model, "Test Time (h)": duration_hours,
                "Start Time": start_time, "End Time": end_time
            })
    
    cycle_time_df = pd.DataFrame(serial_test_times)
    
    if not cycle_time_df.empty:
        cycle_time_df["Model Prefix"] = cycle_time_df[RACK_MODEL].astype(str).str.extract(r'^([A-Z]+)')
    
    return cycle_time_df


def generate_cycle_time_summary(cycle_time_df: pd.DataFrame, selected_models: List[str], exclude_outliers: bool, outlier_method: str) -> pd.DataFrame:
    """Generate summary report for selected models from cycle time analysis."""
    from pod_dash.utils.outlier import detect_outliers

    summary = []
    for model in selected_models:
        model_data = cycle_time_df[cycle_time_df["Rack Model"] == model]
        total = len(model_data)
        
        avg_all = model_data["Test Time (h)"].mean() if len(model_data) > 0 else 0
        
        if exclude_outliers:
            valid_indices, _ = detect_outliers(model_data["Test Time (h)"], outlier_method)
            no_outliers = model_data.loc[valid_indices]
            avg_no_outliers = no_outliers["Test Time (h)"].mean() if len(no_outliers) > 0 else avg_all
            complete_serials = len(no_outliers)
        else:
            valid_indices, _ = detect_outliers(model_data["Test Time (h)"], "Quartile-based (IQR)")
            no_outliers = model_data.loc[valid_indices]
            avg_no_outliers = no_outliers["Test Time (h)"].mean() if len(no_outliers) > 0 else avg_all
            complete_serials = len(no_outliers)
            
        summary.append({
            "Rack Model": model,
            "Avg Test Time (h) - All": avg_all,
            "Avg Test Time (h) - No Outliers": avg_no_outliers,
            "Complete Serials (No Outliers)": complete_serials, 
            "Total Serials (All Data)": total
        })
    
    return pd.DataFrame(summary)
