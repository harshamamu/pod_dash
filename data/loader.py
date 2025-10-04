import pandas as pd
import streamlit as st
import os
import glob
from datetime import datetime
from pod_dash.utils import debug_msg
from typing import Tuple, Optional

@st.cache_data(show_spinner=False)
def load_static_data(folder: str) -> Tuple[Optional[pd.DataFrame], str]:
    """Load the most recent ProcessYield_* file in the given folder."""
    
    search_patterns = [
        os.path.join(folder, "ProcessYield_*.xlsx"),
        os.path.join(folder, "ProcessYield_*.csv"),
        os.path.join(folder, "ProcessYield_*.txt"),
    ]

    all_files = []
    for pattern in search_patterns:
        for file_path in glob.glob(pattern):
            try:
                mod_time = os.path.getmtime(file_path)
                all_files.append((file_path, mod_time))
            except Exception as e:
                debug_msg(f"Error accessing {file_path}: {str(e)}", category="general")

    if not all_files:
        return None, f"No ProcessYield_* files found in {folder}"

    all_files.sort(key=lambda x: x[1], reverse=True)
    most_recent_file = all_files[0][0]

    df = None
    try:
        if most_recent_file.endswith((".csv", ".txt")):
            encodings_to_try = ["utf-8", "utf-8-sig", "latin1", "cp1252"]
            for enc in encodings_to_try:
                try:
                    df = pd.read_csv(most_recent_file, encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
        else:
            engines_to_try = ["openpyxl", "xlrd"]
            for eng in engines_to_try:
                try:
                    df = pd.read_excel(most_recent_file, engine=eng)
                    break
                except Exception:
                    continue

        if df is None:
            raise Exception("No suitable encoding/engine could read the file.")

        file_date = datetime.fromtimestamp(all_files[0][1]).strftime("%Y-%m-%d %H:%M:%S")
        return df, f"Loaded most recent file: {os.path.basename(most_recent_file)} (Modified: {file_date})"

    except Exception as e:
        return None, f"Error loading {most_recent_file}: {str(e)}"

