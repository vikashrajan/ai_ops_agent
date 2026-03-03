import pyodbc
conn_str = r"Driver={SQL Server};Server=DESKTOP-LKUCA2C\SQLEXPRESS01;Database=ComapnyDB;Trusted_Connection=yes;Connect Timeout=5;"
try:
    conn = pyodbc.connect(conn_str)
    res = "SUCCESS"
    print("Connection successful!")
except Exception as e:
    res = str(e)
with open("py_out.txt", "w", encoding="utf-8") as f:
    f.write(res)
