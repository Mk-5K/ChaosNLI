# 本次工作说明

## 项目定位
基于公开 ChaosNLI 众包标注数据，以及上游仓库 easonnie/ChaosNLI 进行二次实现，用于标注分歧质检、DuckDB 汇总和 Power BI 看板展示。本项目不声称原始数据集为本人原创。

## 数据来源与溯源
- 公开数据：earino/chaosnli
- 上游项目：https://github.com/easonnie/ChaosNLI
- 论文：Nie et al., EMNLP 2020

## 核心处理
- 字段处理与标签分布统计
- 通过：agree_ratio >= 0.8
- 返工：0.5 <= agree_ratio < 0.8
- 驳回：agree_ratio < 0.5
- 最高票并列强制驳回
- 高风险定义：agree_ratio < 0.8
- DuckDB 汇总 dws_review_priority
- 生成复核视图 v_review_queue
- 导出 CSV 供 Power BI 使用

## 下载适配
scripts/download_data.py 使用 hf-mirror 地址和 User-Agent，仅用于国内环境下载公开数据，不改变原始数据内容与 checksum 校验逻辑。
