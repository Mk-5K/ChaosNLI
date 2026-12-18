from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "processed" / "chaosnli_tasks.csv"
DB = ROOT / "data" / "warehouse.duckdb"

con = duckdb.connect(str(DB))

# 原始落地层：直接吃转换后的全量 CSV
con.execute("""
CREATE OR REPLACE TABLE raw_chaosnli AS
SELECT *
FROM read_csv_auto(?, header=true, encoding='utf-8')
""", [str(CSV)])

# 标准化层：类型 + 字段规整
con.execute("""
CREATE OR REPLACE TABLE stg_task AS
SELECT
    CAST(task_id AS VARCHAR) AS task_id,
    CAST(task_type AS VARCHAR) AS task_type,
    CAST(task_source AS VARCHAR) AS task_source,
    CAST(premise AS VARCHAR) AS premise,
    CAST(hypothesis AS VARCHAR) AS hypothesis,
    CAST(obs1 AS VARCHAR) AS obs1,
    CAST(obs2 AS VARCHAR) AS obs2,
    CAST(hyp1 AS VARCHAR) AS hyp1,
    CAST(hyp2 AS VARCHAR) AS hyp2,
    CAST(majority_label AS VARCHAR) AS majority_label,
    CAST(majority_label_raw AS VARCHAR) AS majority_label_raw,
    CAST(is_tie AS INTEGER) AS is_tie,
    CAST(tied_labels AS VARCHAR) AS tied_labels,
    CAST(n_annotators AS INTEGER) AS n_annotators,
    CAST(entailment_count AS INTEGER) AS entailment_count,
    CAST(neutral_count AS INTEGER) AS neutral_count,
    CAST(contradiction_count AS INTEGER) AS contradiction_count,
    CAST(hyp1_count AS INTEGER) AS hyp1_count,
    CAST(hyp2_count AS INTEGER) AS hyp2_count,
    CAST(agree_ratio AS DOUBLE) AS agree_ratio,
    CAST(entropy AS DOUBLE) AS entropy,
    CAST(review_result AS VARCHAR) AS review_result,
    CAST(risk_level AS VARCHAR) AS risk_level,
    CAST(is_high_risk AS INTEGER) AS is_high_risk,
    CAST(error_type AS VARCHAR) AS error_type,
    CAST(source_file AS VARCHAR) AS source_file,
    CAST(source_line AS INTEGER) AS source_line
FROM raw_chaosnli
""")

# 汇总层：按子集看复核压力
con.execute("""
CREATE OR REPLACE TABLE dws_review_priority AS
SELECT
    task_type,
    COUNT(*) AS total_tasks,
    ROUND(AVG(agree_ratio), 4) AS avg_agree_ratio,
    ROUND(AVG(entropy), 4) AS avg_entropy,
    SUM(is_high_risk) AS high_risk_tasks,
    ROUND(1.0 * SUM(is_high_risk) / COUNT(*), 4) AS high_risk_rate,
    SUM(is_tie) AS tie_tasks,
    SUM(CASE WHEN review_result = '通过' THEN 1 ELSE 0 END) AS pass_tasks,
    SUM(CASE WHEN review_result = '返工' THEN 1 ELSE 0 END) AS rework_tasks,
    SUM(CASE WHEN review_result = '驳回' THEN 1 ELSE 0 END) AS reject_tasks
FROM stg_task
GROUP BY task_type
ORDER BY high_risk_rate DESC
""")

# 高优先级明细视图：高风险 + 低一致，平局最前
con.execute("""
CREATE OR REPLACE VIEW v_review_queue AS
SELECT *
FROM stg_task
WHERE is_high_risk = 1
ORDER BY is_tie DESC, agree_ratio ASC, entropy DESC
""")

print("raw count:", con.execute("SELECT COUNT(*) FROM raw_chaosnli").fetchone()[0])
print("stg count:", con.execute("SELECT COUNT(*) FROM stg_task").fetchone()[0])
print("\n=== dws_review_priority ===")
print(con.execute("SELECT * FROM dws_review_priority").df())
print("\n=== review queue top 5 ===")
print(con.execute("""
SELECT task_id, task_type, majority_label, agree_ratio, entropy,
       is_tie, review_result, error_type
FROM v_review_queue
LIMIT 5
""").df())

con.close()
print("\nDuckDB:", DB.resolve())
