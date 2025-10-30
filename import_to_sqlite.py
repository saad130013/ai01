
import pandas as pd
import sqlite3
import argparse

def excel_to_sqlite(excel_path, sqlite_path="assets.db", sheet_name=0, header=1):
    df = pd.read_excel(excel_path, sheet_name=sheet_name, header=header)
    # Remove unnamed columns
    keep = [c for c in df.columns if str(c).strip() and not str(c).startswith("Unnamed")]
    df = df[keep].copy()
    conn = sqlite3.connect(sqlite_path)
    df.to_sql("assets", conn, if_exists="replace", index=False)
    # Optional indices for faster lookups
    cur = conn.cursor()
    for cand in ["Tag number","Tag Number","tag","Tag","الوسم","رقم البطاقة","باركود"]:
        try:
            cur.execute(f'CREATE INDEX IF NOT EXISTS idx_assets_tag_{cand.replace(" ","_")} ON assets("{cand}")')
        except Exception:
            pass
    conn.commit()
    conn.close()
    print(f"Imported {len(df)} rows into {sqlite_path} (table: assets)")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--excel", required=True, help="Path to the Excel assets file")
    p.add_argument("--db", default="assets.db", help="Output SQLite path")
    p.add_argument("--sheet", default=0, help="Sheet name or index", type=str)
    p.add_argument("--header", default=1, type=int, help="Header row index (default 1)")
    args = p.parse_args()
    sheet = int(args.sheet) if args.sheet.isdigit() else args.sheet
    excel_to_sqlite(args.excel, args.db, sheet, args.header)
