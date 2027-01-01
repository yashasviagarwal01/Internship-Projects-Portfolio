
from pathlib import Path

dashboard_path = Path(__file__).resolve().parents[1] / "app" / "dashboard.py"

code = dashboard_path.read_text(encoding="utf-8")

start = code.index("# DATABASE CONNECTION")
end = code.index("# REUSABLE DESIGN FUNCTIONS")

replacement = '''# =========================================================
# LOAD DATA FROM CSV FILES
# =========================================================

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


@st.cache_data
def get_weather():

    file_path = DATA_DIR / "weather_daily.csv"

    df = pd.read_csv(file_path)
    df["date_key"] = pd.to_datetime(df["date_key"])

    return df


@st.cache_data
def get_air():

    file_path = DATA_DIR / "air_daily.csv"

    df = pd.read_csv(file_path)
    df["date_key"] = pd.to_datetime(df["date_key"])

    return df


'''

code = code[:start] + replacement + code[end:]

code = code.replace("import pyodbc", "")
code = code.replace("import pandas as pd", "import pandas as pd\nfrom pathlib import Path")

dashboard_path.write_text(code, encoding="utf-8")

print("Dashboard successfully updated!")
print("SQL Server connection removed.")
print("CSV data connection added.")
