import sqlite3, sys, glob, os
import pandas as pd

def main(sql_path, out_csv=None):
    con = sqlite3.connect(":memory:")
    for f in glob.glob("data/*.csv") + glob.glob("outputs/*.csv"):
        pd.read_csv(f).to_sql(os.path.splitext(os.path.basename(f))[0], con, index=False)
    out = pd.read_sql_query(open(sql_path).read(), con)
    if out_csv:
        out.to_csv(out_csv, index=False)
    print(out.to_string(index=False, max_rows=40))

if __name__ == "__main__":
    main(*sys.argv[1:])
