import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "chaosNLI_v1.0"
OUT_DIR = ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "nli_snli": "chaosNLI_snli.jsonl",
    "nli_mnli_m": "chaosNLI_mnli_m.jsonl",
    "nli_alphanli": "chaosNLI_alphanli.jsonl",
}

NLI_NAMES = ["entailment", "neutral", "contradiction"]
NLI_SHORT_TO_NAME = {"e": "entailment", "n": "neutral", "c": "contradiction"}

# alphaNLI: index 0 = label 1 (hyp1), index 1 = label 2 (hyp2)
ALPHA_NAMES = ["hyp1", "hyp2"]
ALPHA_INT_TO_NAME = {1: "hyp1", 2: "hyp2"}


def calc_entropy(counts):
    total = sum(counts)
    value = 0.0
    for count in counts:
        if count > 0:
            p = count / total
            value -= p * math.log2(p)
    return value


def decide_review(agree_ratio):
    if agree_ratio >= 0.8:
        return "通过", "low"
    if agree_ratio >= 0.5:
        return "返工", "high"
    return "驳回", "high"


rows = []

for task_type, filename in FILES.items():
    path = DATA_DIR / filename

    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue

            obj = json.loads(line)
            example = obj["example"]
            counts = [int(x) for x in obj["label_count"]]
            n_annotators = int(sum(counts))
            max_count = int(max(counts))
            agree_ratio = max_count / n_annotators
            stored_majority = obj.get("majority_label")

            tied_idx = [i for i, cnt in enumerate(counts) if cnt == max_count]
            is_tie = len(tied_idx) > 1

            stored_entropy = float(obj["entropy"])
            recomputed_entropy = calc_entropy(counts)

            assert abs(stored_entropy - recomputed_entropy) < 1e-9, (
                obj["uid"],
                stored_entropy,
                recomputed_entropy,
            )

            # 按子集解析标签
            if task_type in ("nli_snli", "nli_mnli_m"):
                majority = NLI_SHORT_TO_NAME[stored_majority]
                majority_raw = stored_majority
                tied_labels = "|".join(NLI_NAMES[i] for i in tied_idx)
                label_cols = {
                    "entailment_count": counts[0],
                    "neutral_count": counts[1],
                    "contradiction_count": counts[2],
                    "hyp1_count": None,
                    "hyp2_count": None,
                }
            else:  # alphanli
                majority_int = int(stored_majority)
                majority = ALPHA_INT_TO_NAME[majority_int]
                majority_raw = stored_majority
                tied_labels = "|".join(ALPHA_NAMES[i] for i in tied_idx)
                label_cols = {
                    "entailment_count": None,
                    "neutral_count": None,
                    "contradiction_count": None,
                    "hyp1_count": counts[0],
                    "hyp2_count": counts[1],
                }

            review_result, risk_level = decide_review(agree_ratio)

            if is_tie:
                review_result = "驳回"
                risk_level = "high"
                error_type = "并列最高票/无唯一共识"
            elif agree_ratio >= 0.8:
                error_type = "无明显分歧"
            elif agree_ratio >= 0.5:
                error_type = "中等分歧"
            else:
                error_type = "高度分歧"

            rows.append({
                "task_id": obj["uid"],
                "task_type": task_type,
                "task_source": example.get("source", ""),
                "premise": example.get("premise", ""),
                "hypothesis": example.get("hypothesis", ""),
                "obs1": example.get("obs1", ""),
                "obs2": example.get("obs2", ""),
                "hyp1": example.get("hyp1", ""),
                "hyp2": example.get("hyp2", ""),
                "majority_label": majority,
                "majority_label_raw": majority_raw,
                "is_tie": int(is_tie),
                "tied_labels": tied_labels,
                "n_annotators": n_annotators,
                **label_cols,
                "agree_ratio": round(agree_ratio, 6),
                "entropy": round(recomputed_entropy, 6),
                "review_result": review_result,
                "risk_level": risk_level,
                "is_high_risk": int(agree_ratio < 0.8),
                "error_type": error_type,
                "source_file": filename,
                "source_line": line_no,
            })

out_csv = OUT_DIR / "chaosnli_tasks.csv"
fields = list(rows[0].keys())

with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print("rows:", len(rows))
print("output:", out_csv.resolve())

for task_type in FILES:
    subset = [r for r in rows if r["task_type"] == task_type]
    avg_agree = sum(r["agree_ratio"] for r in subset) / len(subset)
    high_risk = sum(r["is_high_risk"] for r in subset)
    ties = sum(r["is_tie"] for r in subset)
    print(
        task_type,
        len(subset),
        "avg_agree=", round(avg_agree, 4),
        "high_risk=", high_risk,
        "high_risk_rate=", round(high_risk / len(subset), 4),
        "ties=", ties,
    )
