
import streamlit as st
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

@st.cache_data
def load_data(filename):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        st.error(f"Data file not found: {filename}")
        return pd.DataFrame()

    if file_path.suffix == ".csv":
        return pd.read_csv(file_path)

    if file_path.suffix == ".json":
        return pd.read_json(file_path)

    return pd.DataFrame()
