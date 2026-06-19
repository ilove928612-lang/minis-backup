# 📊 编程 - 数据工程 & 分析

> 最后更新: 2026-06-19

---

## 📈 数据工程师技能树

```
                      数据平台
         ┌──────────────┼──────────────┐
         │              │              │
       数据管道       数仓/湖         BI/可视化
     ETL/ELT       ┌────┼────┐     ┌───┼───┐
     Airflow       │    │    │     │   │   │
     dbt        建模 存储 查询  Tableau Metabase
     Dagster    维度 分层 SQL  PowerBI Superset
                (Kimball) (Lakehouse) (Trino)
```

## 数据管线

### 批处理 vs 流处理

| 对比 | 批处理 (Batch) | 流处理 (Stream) |
|------|--------------|---------------|
| 延迟 | 分钟~小时 | 毫秒~秒 |
| 工具 | Airflow / Spark / dbt | Flink / Kafka Streams / RisingWave |
| 适用 | 报表/训练/财务 | 风控/监控/推荐 |
| 准确性 | 精确 | 至少一次/恰好一次 |

### 数据管道示例

```yaml
# dbt 转换 (ELT)
# models/marts/orders.sql
{{
  config(
    materialized = 'incremental',
    unique_key = 'order_id',
    on_schema_change = 'sync_all_columns'
  )
}}
SELECT
  o.order_id,
  o.user_id,
  o.total_amount,
  oi.item_count,
  u.segment as user_segment,
  o.created_at
FROM {{ ref('stg_orders') }} o
JOIN {{ ref('dim_users') }} u USING (user_id)
{% if is_incremental() %}
  WHERE o.created_at > (SELECT max(created_at) FROM {{ this }})
{% endif %}
```

## 数据建模

```
# 数据分层 (Lakehouse)
ODS (操作数据存储) → DWD (明细层) → DWS (汇总层) → ADS (应用层)
    原始数据          清洗后            聚合            报表

# 维度建模 (Kimball)
事实表: orders, events, clicks (可加性度量)
维度表: users, products, time, location (描述性属性)

# 缓慢变化维度 (SCD)
Type 1: 覆盖旧值 — 不在意历史
Type 2: 新增记录 — 保留完整历史
Type 3: 新增列 — 仅保留当前/上一个值
```

## 分析工具

```python
# Python 数据分析栈
import polars as pl  # ⭐ 比 pandas 快 10-30x
import duckdb        # ⭐ 嵌入式 OLAP，直接查 CSV/Parquet
import plotly        # ⭐ 交互式可视化

# Polars 示例
df = pl.read_csv("sales.csv")
result = (
    df
    .filter(pl.col("date") > "2024-01-01")
    .group_by("category")
    .agg([
        pl.col("amount").sum().alias("total"),
        pl.col("amount").mean().alias("avg"),
        pl.count().alias("count")
    ])
    .sort("total", descending=True)
)
print(result)

# DuckDB 直接查文件
result = duckdb.sql("""
    SELECT category, SUM(amount) as total,
           AVG(amount) as avg,
           COUNT(*) as count
    FROM 'sales.parquet'
    WHERE date > '2024-01-01'
    GROUP BY category
    ORDER BY total DESC
""").fetchdf()
print(result)
```

## 数据可视化选择

| 场景 | 工具 | 特点 |
|------|------|------|
| 内部看板 | Metabase / Grafana | 开源，SQL直连 |
| 企业BI | Tableau / PowerBI / Superset | 功能全，贵 |
| 嵌入产品 | Chart.js / ECharts / Plotly | 轻量，可定制 |
| 数据科学 | Matplotlib / Seaborn / Plotly | Python 生态 |
| AI分析 | Evidence / Observable | Markdown+SQL+可视化 |
