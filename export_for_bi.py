from pathlib import Path
import duckdb

Path("reports").mkdir(exist_ok=True)

con = duckdb.connect("data/warehouse.duckdb", read_only=True)

con.sql("""
    COPY dws_review_priority
    TO 'reports/dws_review_priority.csv'
    (HEADER, DELIMITER ',')
""")

con.sql("""
    COPY v_review_queue
    TO 'reports/v_review_queue.csv'
    (HEADER, DELIMITER ',')
""")

con.close()
print("已导出到 reports 文件夹：")
print("dws_review_priority.csv")
print("v_review_queue.csv")