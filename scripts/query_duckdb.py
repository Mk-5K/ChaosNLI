from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "warehouse.duckdb"

con = duckdb.connect(str(DB), read_only=True)

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

print("=== tables ===")
print(con.execute("SHOW TABLES").df())

print("\n=== dws_review_priority ===")
print(con.execute("SELECT * FROM dws_review_priority").df())

print("\n=== task_type x review_result ===")
print(con.execute("""
SELECT task_type, review_result, COUNT(*) AS cnt
FROM stg_task
GROUP BY 1, 2
ORDER BY 1, 2
""").df())

print("\n=== tie by task_type ===")
print(con.execute("""
SELECT task_type, SUM(is_tie) AS tie_cnt
FROM stg_task
GROUP BY 1
ORDER BY 1
""").df())

print("\n=== top 10 review queue ===")
print(con.execute("""
SELECT task_id, task_type, majority_label, agree_ratio, entropy,
       is_tie, review_result, error_type
FROM v_review_queue
LIMIT 10
""").df())

con.close()
