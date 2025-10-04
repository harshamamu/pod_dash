import pandas as pd
import streamlit as st
from datetime import timedelta
from typing import Tuple, Dict, Any, Optional
from pod_dash.utils import debug_msg, get_config_value

def _perform_location_inference(df: pd.DataFrame) -> pd.DataFrame:
    """Infers missing Test Locations for K2_L12_3 and AUTO_FVT based on surrounding steps."""
    
    df_temp = df.copy()
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    START = get_config_value("COLUMNS", "START_TIME")
    END = get_config_value("COLUMNS", "END_TIME")
    LOCATION = get_config_value("COLUMNS", "LOCATION")
    STATUS = get_config_value("COLUMNS", "PASS_FAIL")
    STEP = get_config_value("COLUMNS", "STEP_NAME")
    
    K2_L12_3 = 'K2_L12_3'
    RACK_TEST = 'Rack Test'
    RLT = 'RLT'
    RPT = 'RPT'
    AUTO_FVT = 'AUTO_FVT'

    gap_min_1 = get_config_value("THRESHOLDS", "LOCATION_INFERENCE_GAP_MIN", 30)
    gap_min_2 = get_config_value("THRESHOLDS", "K2_FALLBACK_GAP_MIN", 10)
    
    # K2_L12_3 Inference logic (Primary: from PASS Rack Test, Fallback: from RPT)
    k2_missing_loc = df_temp[(df_temp[STEP] == K2_L12_3) & (df_temp[LOCATION].isna())]
    
    for idx, k2_test in k2_missing_loc.iterrows():
        serial_num = k2_test[SN]
        k2_start = k2_test[START]
        k2_end = k2_test[END]
        
        # First Try: Preceding PASS Rack Test
        preceding_rack_tests = df_temp[
            (df_temp[SN] == serial_num) & (df_temp[STEP] == RACK_TEST) &
            (df_temp[STATUS] == 'PASS') & (df_temp[END] < k2_start) &
            (df_temp[LOCATION].notna())
        ].copy()
        
        location_assigned = False
        
        if not preceding_rack_tests.empty:
            preceding_rack_tests['time_gap'] = (k2_start - preceding_rack_tests[END]).dt.total_seconds() / 60
            valid_rack_tests = preceding_rack_tests[preceding_rack_tests['time_gap'] <= gap_min_1]
            
            if not valid_rack_tests.empty:
                closest_rack = valid_rack_tests.loc[valid_rack_tests['time_gap'].idxmin()]
                df_temp.loc[idx, LOCATION] = closest_rack[LOCATION]
                location_assigned = True

        # Fallback: Following RPT (if not assigned)
        if not location_assigned:
            following_rpt_tests = df_temp[
                (df_temp[SN] == serial_num) & (df_temp[STEP] == RPT) &
                (df_temp[START] > k2_end) & (df_temp[LOCATION].notna())
            ].copy()
            
            if not following_rpt_tests.empty:
                following_rpt_tests['time_gap'] = (following_rpt_tests[START] - k2_end).dt.total_seconds() / 60
                valid_rpt_tests = following_rpt_tests[following_rpt_tests['time_gap'] <= gap_min_2]
                
                if not valid_rpt_tests.empty:
                    closest_rpt = valid_rpt_tests.loc[valid_rpt_tests['time_gap'].idxmin()]
                    df_temp.loc[idx, LOCATION] = closest_rpt[LOCATION]

    # AUTO_FVT Inference (from PASS RLT)
    auto_fvt_missing_loc = df_temp[(df_temp[STEP] == AUTO_FVT) & (df_temp[LOCATION].isna())]
    
    for idx, auto_test in auto_fvt_missing_loc.iterrows():
        serial_num = auto_test[SN]
        auto_start = auto_test[START]
        
        preceding_rlt_tests = df_temp[
            (df_temp[SN] == serial_num) & (df_temp[STEP] == RLT) &
            (df_temp[STATUS] == 'PASS') & (df_temp[END] < auto_start) &
            (df_temp[LOCATION].notna())
        ].copy()
        
        if not preceding_rlt_tests.empty:
            preceding_rlt_tests['time_gap'] = (auto_start - preceding_rlt_tests[END]).dt.total_seconds() / 60
            valid_rlt_tests = preceding_rlt_tests[preceding_rlt_tests['time_gap'] <= gap_min_1]
            
            if not valid_rlt_tests.empty:
                closest_rlt = valid_rlt_tests.loc[valid_rlt_tests['time_gap'].idxmin()]
                df_temp.loc[idx, LOCATION] = closest_rlt[LOCATION]
                
    return df_temp

def smart_column_detection(df: pd.DataFrame) -> Dict[str, str]:
    """Automatically detects and maps column names to standard names."""
    
    column_variations = {
        'Serial Number': ['SerialNumber', 'Serial_Number', 'serial_number', 'Serial number', 'serialNumber', 'SERIAL_NUMBER', 'SERIALNUMBER', 'SN', 'serial_num', 'SerialNum', 'Serial', 'serial'],
        'Start Date Time': ['StartDateTime', 'Start_Date_Time', 'start_date_time', 'Start Date Time', 'StartDate', 'Start_DateTime', 'start_datetime', 'STARTDATETIME', 'BeginDateTime', 'Begin_Date_Time', 'begin_date_time'],
        'End Date Time': ['EndDateTime', 'End_Date_Time', 'end_date_time', 'End Date Time', 'EndDate', 'End_DateTime', 'end_datetime', 'ENDDATETIME', 'FinishDateTime', 'Finish_Date_Time', 'finish_date_time'],
        'Test Location': ['TestLocation', 'Test_Location', 'test_location', 'Test Location', 'Location', 'POD_Location', 'Pod_Location', 'TESTLOCATION', 'PodLocation', 'pod_location'],
        'Pass Fail': ['PassFail', 'Pass_Fail', 'pass_fail', 'Pass Fail', 'Result', 'Test_Result', 'TestResult', 'PASSFAIL', 'test_result', 'result'],
        'Route Step Name': ['RouteStepName', 'Route_Step_Name', 'route_step_name', 'Route Step Name', 'StepName', 'Step_Name', 'step_name', 'TestStep', 'Test_Step', 'ROUTESTEPNAME', 'test_step'],
        'Rack Model': ['RackModel', 'Rack_Model', 'rack_model', 'Rack Model', 'Model', 'RackType', 'Rack_Type', 'RACKMODEL', 'rack_type', 'model'],
        'History Id': ['HistoryId', 'History_Id', 'history_id', 'History ID', 'RecordId', 'Record_Id', 'RECORDID']
    }
    
    def normalize_column_name(name):
        return str(name).lower().replace(' ', '').replace('_', '').replace('-', '')
    
    actual_columns = list(df.columns)
    mapping = {}
    used_columns = set()
    target_names = list(column_variations.keys())

    for standard_name in target_names:
        variations = column_variations[standard_name]
        found_column = None
        
        for variation in variations:
            for actual_col in actual_columns:
                if actual_col not in used_columns:
                    if normalize_column_name(actual_col) == normalize_column_name(variation):
                        found_column = actual_col
                        break
            if found_column:
                break
        
        is_mandatory = standard_name not in ['History Id', 'Duration']
        
        if found_column:
            mapping[found_column] = standard_name
            used_columns.add(found_column)
        elif is_mandatory:
            st.error(f"Unrecognized column structure: Cannot find mandatory column '{standard_name}'")
            debug_msg(f"Available columns: {', '.join(actual_columns)}", "preprocessing")
            return {}
    
    debug_msg("Smart Column Detection Complete", "preprocessing")
    return mapping

def detect_and_clean_timeframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, str, int]:
    """Detects the analysis timeframe, and clips excess data if the span exceeds."""
    
    df_temp = df.copy()
    start_col = get_config_value("COLUMNS", "START_TIME")
    end_col = get_config_value("COLUMNS", "END_TIME")
    
    df_temp = df_temp.dropna(subset=[start_col, end_col])
    
    if len(df_temp) == 0:
        raise Exception("No valid datetime records remain after cleaning.")
    
    latest_end = df_temp[end_col].max()
    earliest_start = df_temp[start_col].min()
    
    actual_span_hours = (latest_end - earliest_start).total_seconds() / 3600
    detected_days = round(actual_span_hours / 24)
    expected_hours = detected_days * 24
    excess_hours = actual_span_hours - expected_hours
    
    threshold_excess_hours = get_config_value("THRESHOLDS", "THRESHOLD_EXCESS_HOURS", 2.0)
    
    if excess_hours > threshold_excess_hours:
        debug_msg(f"Excess Data Detected: {excess_hours:.1f}h > {threshold_excess_hours}h threshold", "preprocessing")
        cutoff_time = latest_end - pd.Timedelta(hours=expected_hours)
        df_temp = df_temp[df_temp[end_col] > cutoff_time].copy()
        
        if len(df_temp) == 0:
            st.error("Cleaning Error: No records remain after filtering based on excess time!")
            detected_days = 1
            expected_hours = 24
            
        if len(df_temp) > 0:
            cleaned_latest = df_temp[end_col].max()
            latest_end = cleaned_latest

    # Classify period based on detected days
    if detected_days == 1:
        detected_period = "Daily Analysis"
        analysis_hours = 24
    elif detected_days == 2:
        detected_period = "2-Day Analysis"
        analysis_hours = 48
    elif detected_days == 7:
        detected_period = "Weekly Analysis"
        analysis_hours = 168
    elif detected_days == 14:
        detected_period = "Fortnight Report"
        analysis_hours = 336
    elif 28 <= detected_days <= 31:
        detected_period = "Monthly Report"
        analysis_hours = detected_days * 24
    elif detected_days % 7 == 0 and detected_days >= 21:
        weeks = detected_days // 7
        detected_period = f"{weeks}-Week Report"
        analysis_hours = detected_days * 24
    else:
        detected_period = f"{detected_days}-Day Report"
        analysis_hours = detected_days * 24
    
    # Store analysis info in session state
    st.session_state.detected_period = detected_period
    st.session_state.analysis_hours = analysis_hours
    st.session_state.analysis_days = detected_days
    st.session_state.reference_time = latest_end
    st.session_state.cutoff_time = latest_end - pd.Timedelta(hours=analysis_hours)
    
    debug_msg(f"Final Data for Charts: {len(df_temp)} records over {detected_days} day(s)", "preprocessing")
    
    return df_temp, detected_period, analysis_hours


def extract_compute_rack_cycles(df: pd.DataFrame) -> pd.DataFrame:
    """Extract test cycles for Compute Racks (5-step sequence focused)."""
    expected_sequence_str = get_config_value("SEQUENCES", "COMPUTE_RACK_STEPS")
    expected_sequence = [s.strip() for s in expected_sequence_str.split(',')]
    
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    START = get_config_value("COLUMNS", "START_TIME")
    END = get_config_value("COLUMNS", "END_TIME")
    LOCATION = get_config_value("COLUMNS", "LOCATION")
    STATUS = get_config_value("COLUMNS", "PASS_FAIL")
    STEP = get_config_value("COLUMNS", "STEP_NAME")
    RACK_MODEL = get_config_value("COLUMNS", "RACK_MODEL")

    cycles = []
    df = df.sort_values(by=[SN, START])

    for serial in df[SN].unique():
        serial_df = df[df[SN] == serial].sort_values(by=START)
        i = 0
        
        while i < len(serial_df):
            current_row = serial_df.iloc[i]
            current_step = current_row[STEP]
            
            try:
                start_index = expected_sequence.index(current_step)
            except ValueError:
                i += 1
                continue
            
            # Start building a cycle from this step
            cycle_steps = []
            cycle_start = current_row[START]
            pod = current_row[LOCATION]
            rack_model = current_row[RACK_MODEL]
            
            j = i
            sequence_index = start_index
            cycle_failed = False
            
            while j < len(serial_df) and sequence_index < len(expected_sequence):
                row = serial_df.iloc[j]
                
                if row[STEP] == expected_sequence[sequence_index]:
                    cycle_steps.append(row)
                    
                    if row[STATUS] != 'PASS':
                        cycle_failed = True
                    
                    sequence_index += 1
                    j += 1
                elif row[STEP] in expected_sequence:
                    break 
                else:
                    j += 1
            
            if cycle_steps:
                cycle_end = cycle_steps[-1][END]
                duration = (cycle_end - cycle_start).total_seconds() / 3600
                
                if cycle_failed:
                    status = 'FAIL'
                elif sequence_index == len(expected_sequence): 
                    status = 'PASS'
                else:
                    status = 'FAIL' 
                
                cycles.append({
                    SN: serial, 'POD': pod, RACK_MODEL: rack_model, START: cycle_start, END: cycle_end, 
                    'Status': status, 'Duration': duration, 'Steps_Count': len(cycle_steps),
                    'Starting_Step': expected_sequence[start_index], 'Ending_Step': cycle_steps[-1][STEP],
                    'Cycle_Type': 'Compute'
                })
                i = j 
            else:
                i += 1

    return pd.DataFrame(cycles)

def extract_nw_rack_cycles(df: pd.DataFrame) -> pd.DataFrame:
    """Extract cycles for NW Racks, where each 'NW Rack Test' is a single cycle."""
    NW_RACK_STEP = get_config_value("SEQUENCES", "NW_RACK_STEP")
    SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
    START = get_config_value("COLUMNS", "START_TIME")
    END = get_config_value("COLUMNS", "END_TIME")
    LOCATION = get_config_value("COLUMNS", "LOCATION")
    STATUS = get_config_value("COLUMNS", "PASS_FAIL")
    STEP = get_config_value("COLUMNS", "STEP_NAME")
    RACK_MODEL = get_config_value("COLUMNS", "RACK_MODEL")

    nw_rack_df = df[df[STEP] == NW_RACK_STEP].copy()
    
    cycles = []
    if not nw_rack_df.empty:
        for _, row in nw_rack_df.iterrows():
            duration = row.get('Duration')
            if duration is None or duration <= 0:
                duration = (row[END] - row[START]).total_seconds() / 3600

            cycles.append({
                SN: row[SN], 'POD': row[LOCATION], RACK_MODEL: row[RACK_MODEL],
                START: row[START], END: row[END], 'Status': row[STATUS], 
                'Duration': duration, 'Steps_Count': 1,
                'Starting_Step': NW_RACK_STEP, 'Ending_Step': NW_RACK_STEP,
                'Cycle_Type': 'NW'
            })
    
    return pd.DataFrame(cycles)

def generate_all_cycles(df: pd.DataFrame) -> pd.DataFrame:
    """Consolidate cycles from all rack types."""
    compute_cycles_df = extract_compute_rack_cycles(df)
    nw_rack_cycles_df = extract_nw_rack_cycles(df)
    
    if compute_cycles_df.empty and nw_rack_cycles_df.empty:
        return pd.DataFrame()
        
    all_cycles_df = pd.concat([compute_cycles_df, nw_rack_cycles_df], ignore_index=True)
    all_cycles_df = all_cycles_df.sort_values(by=[get_config_value("COLUMNS", "SERIAL_NUMBER"), get_config_value("COLUMNS", "START_TIME")])
    
    debug_msg(f"Total Cycles Extracted: {len(all_cycles_df)}", "cycles")
    
    return all_cycles_df

def preprocess_data(df: pd.DataFrame) -> Tuple[Optional[pd.DataFrame], Optional[pd.DataFrame], Optional[pd.core.groupby.generic.DataFrameGroupBy], str, bool]:
    """Smart preprocessing pipeline: column detection, cleaning, inference, and cycle extraction."""
    
    df_working = df.copy()
    
    try:
        # 1. SMART COLUMN DETECTION
        column_mapping = smart_column_detection(df_working)
        if not column_mapping:
            return None, None, None, "Cannot automatically detect required columns", False
        df_working.rename(columns=column_mapping, inplace=True)
        
        SN = get_config_value("COLUMNS", "SERIAL_NUMBER")
        START = get_config_value("COLUMNS", "START_TIME")
        END = get_config_value("COLUMNS", "END_TIME")
        LOCATION = get_config_value("COLUMNS", "LOCATION")
        HISTORY_ID = get_config_value("COLUMNS", "HISTORY_ID")
        STEP = get_config_value("COLUMNS", "STEP_NAME")

        # 2. CONVERT DATETIME COLUMNS & REMOVE NA
        df_working[START] = pd.to_datetime(df_working[START], errors='coerce')
        df_working[END] = pd.to_datetime(df_working[END], errors='coerce')
        df_working = df_working.dropna(subset=[START, END]).copy()
        
        # 3. SMART TIME PERIOD DETECTION & EXCESS CLEANING
        df_working, period_type, analysis_hours = detect_and_clean_timeframe(df_working)
        
        # 4. CLEANING (Duplicates, Location Filtering, Inference)
        if HISTORY_ID in df_working.columns:
            df_working.drop_duplicates(subset=[SN, HISTORY_ID], keep='first', inplace=True)
        
        df_working[STEP] = df_working[STEP].astype(str).str.strip()
        df_working = _perform_location_inference(df_working)
        
        df_working = df_working[df_working[LOCATION].notna()].copy()
        df_working = df_working[df_working[LOCATION].astype(str).str.startswith('R', na=False)].copy()

        # Sort and calculate duration
        df_working.sort_values([LOCATION, SN, START], inplace=True)
        valid_datetime_mask = (df_working[END] >= df_working[START])
        df_working = df_working[valid_datetime_mask].copy()
        df_working['Duration'] = (df_working[END] - df_working[START]).dt.total_seconds() / 3600
        df_working = df_working[df_working['Duration'] > 0].copy()
        
        # 5. Generate Cycles
        cycles_df = generate_all_cycles(df_working)
        
        # 6. Group by test location for utilization analysis
        grouped_data = df_working.groupby(LOCATION)
        
        return df_working, cycles_df, grouped_data, f"Smart Analysis Complete: {len(df_working)} records, {period_type} ({analysis_hours}h baseline)", True
        
    except Exception as e:
        import traceback
        st.error(f"Preprocessing Failed: {str(e)}")
        debug_msg(traceback.format_exc(), "general")
        return None, None, None, f"Preprocessing failed: {str(e)}", False
