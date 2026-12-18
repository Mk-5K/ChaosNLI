from pathlib import Path
import duckdb
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False

db_path = Path("data/warehouse.duckdb")
out_dir = Path("reports")
out_dir.mkdir(exist_ok=True)

con = duckdb.connect(str(db_path), read_only=True)

# 先查看 dws 表的真实字段
print(con.sql("DESCRIBE dws_review_priority").df())

df = con.sql("SELECT * FROM dws_review_priority").df()
print(df)

# 下面先兼容常见字段名；确认字段后再固定
total_col = "total_tasks"
pass_col = next((c for c in df.columns if c in ["pass_tasks", "approved_tasks", "accepted_tasks"]), None)
rework_col = next((c for c in df.columns if "rework" in c), None)
reject_col = next((c for c in df.columns if "reject" in c), None)
high_risk_col = next((c for c in df.columns if "high_risk" in c), None)

if pass_col is None:
    if None in [rework_col, reject_col]:
        raise SystemExit("没找到通过/返工/驳回字段，先把上面 DESCRIBE 结果发出来")
    df["pass_tasks"] = df[total_col] - df[rework_col] - df[reject_col]
    pass_col = "pass_tasks"

if high_risk_col is None:
    df["high_risk_tasks"] = df[total_col] - df[pass_col]
    high_risk_col = "high_risk_tasks"

df["high_risk_rate"] = df[high_risk_col] / df[total_col]

# 图1：通过 / 返工 / 驳回
fig, ax = plt.subplots(figsize=(9, 5))
ax.bar(df["task_type"], df[pass_col], label="通过")
ax.bar(df["task_type"], df[rework_col], bottom=df[pass_col], label="返工")
ax.bar(
    df["task_type"],
    df[reject_col],
    bottom=df[pass_col] + df[rework_col],
    label="驳回",
)
ax.set_title("各子集标注结果分布")
ax.set_ylabel("样本数")
ax.legend()
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(out_dir / "review_result_stack.png", dpi=300)
plt.close()

# 图2：高风险率
fig, ax = plt.subplots(figsize=(9, 5))
ax.bar(df["task_type"], df["high_risk_rate"], color="#c0392b")
ax.set_title("各子集高风险样本占比")
ax.set_ylabel("高风险率")
ax.set_ylim(0, 1)
for i, value in enumerate(df["high_risk_rate"]):
    ax.text(i, value + 0.02, f"{value:.2%}", ha="center")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(out_dir / "high_risk_rate.png", dpi=300)
plt.close()

# 图3：待复核队列的一致率分布
queue = con.sql(
    "SELECT agree_ratio FROM v_review_queue WHERE is_high_risk = TRUE"
).df()

fig, ax = plt.subplots(figsize=(8, 5))
ax.hist(queue["agree_ratio"], bins=20, color="#2471a3")
ax.set_title("高风险样本一致率分布")
ax.set_xlabel("agree_ratio（多数标注占比）")
ax.set_ylabel("样本数")
plt.tight_layout()
plt.savefig(out_dir / "agree_ratio_distribution.png", dpi=300)
plt.close()

con.close()
print("图表已输出到 reports 文件夹")
