from pathlib import Path
import pandas as pd

output = Path(__file__).parent / "sample_data" / "purchase_cost_saving.xlsx"
output.parent.mkdir(parents=True, exist_ok=True)

rows = [
    ["PO-1001","Ball Bearing","Precision Parts",100,"Nos",120,108,12000,10800,1200,10],
    ["PO-1001","Industrial Grease","LubeWorks",20,"Kg",300,285,6000,5700,300,5],
    ["PO-1002","Hydraulic Hose","Flow Tech",15,"Mtr",850,790,12750,11850,900,7.06],
    ["PO-1003","Control Valve","Process Systems",8,"Nos",4500,4200,36000,33600,2400,6.67],
    ["PO-1004","Safety Gloves","Industrial Supplies",200,"Pair",95,95,19000,19000,0,0],
    ["PO-1005","Mild Steel Plate","MetalCore",500,"Kg",82,78,41000,39000,2000,4.88],
]
columns = ["PO No.","Material / Item","Vendor","Required Qty","UOM","Quoted Rate","Negotiated Rate",
           "Quoted Value","Final Value","Savings","Savings %"]
pd.DataFrame(rows, columns=columns).to_excel(output, sheet_name="Purchase Cost & Saving", index=False)
print(output)
