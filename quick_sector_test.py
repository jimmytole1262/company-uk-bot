# quick_sector_test.py
import pandas as pd
from pathlib import Path

file_path = Path(r"C:\Users\Admin\Desktop\COMPANIES\sectors.xlsx")
if not file_path.exists():
    raise SystemExit(f"ERROR: file not found: {file_path}")

df = pd.read_excel(file_path)
if "Sector" not in df.columns:
    raise SystemExit(f"ERROR: 'Sector' column not found. Columns: {list(df.columns)}")

sectors = df["Sector"].dropna().astype(str).tolist()

print("=== TOTAL SECTORS FOUND ===")
print(len(sectors))
print()

print("=== LIST (first 50 rows) ===")
for i, s in enumerate(sectors[:50], 1):
    print(f"{i:03d}. {s}")

# print full list optionally - uncomment if you want everything
# for s in sectors:
#     print(s)
