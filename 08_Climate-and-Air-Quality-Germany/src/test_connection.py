
import pyodbc

try:
    connection = pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=YASHASVI;"
        "DATABASE=Climate_Germany;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    print("SQL SERVER CONNECTED SUCCESSFULLY!")

    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM dim_city")
    print("Total Cities:", cursor.fetchone()[0])

    connection.close()

except Exception as e:
    print("Connection Error:", e)
