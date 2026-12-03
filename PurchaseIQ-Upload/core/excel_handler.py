from io import BytesIO
import pandas as pd

def read_workbook(uploaded_file):
    data = uploaded_file.getvalue()
    xls = pd.ExcelFile(BytesIO(data))
    return xls, data

def read_sheet(uploaded_file, sheet_name):
    return pd.read_excel(BytesIO(uploaded_file.getvalue()), sheet_name=sheet_name)
