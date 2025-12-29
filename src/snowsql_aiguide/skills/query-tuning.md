---
name: query-tuning
title: Query Performance Tuning
description: Workflow for diagnosing and improving query performance by inspecting query structure and logic first, using EXPLAIN as a secondary verification tool.
tags: [performance, optimization, sql-inspection]
---
Use this skill when a query is slow, complex, or warehouse cost is high.

Workflow:
1) **Static Inspection (Primary Step):** Analyze the query text for common performance pitfalls before running it.
   - **Cartesian Products:** Check for `JOIN`s without `ON` clauses or with overly broad conditions (e.g., `1=1`).
   - **Data Explosion:** Identify `JOIN`s on non-unique keys (many-to-many) that might multiply row counts unexpectedly.
   - **Early Filtering:** Verify that `WHERE` clauses are applied as early as possible to reduce the dataset size before joins or aggregations.
   - **Column Pruning:** Ensure only necessary columns are selected; avoid `SELECT *` especially on wide tables.
   - **Function Usage:** Look for functions on filter columns (e.g., `WHERE YEAR(date_col) = 2023`) that prevent partition pruning; prefer direct range comparisons.
   - **CTE Materialization:** Assess if CTEs are just for readability or if they are reducing the result set significantly; Snowflake might inline them, but complex ones might benefit from explicit handling.

2) **Execution Plan Analysis (Secondary Step):** Use `EXPLAIN` or the Query Profile if static inspection doesn't reveal the issue.
   - Look for "TableScan" with low pruning (high partitions scanned).
   - Identify "Spill to Local/Remote Disk" indicating memory pressure (often due to huge joins or sorts).
   - Check for "Join" operators producing significantly more rows than their inputs.

3) **Optimization Actions:**
   - Rewrite predicates to be sargable (search argument able) to enable pruning.
   - Use window functions instead of self-joins where appropriate.
   - Consider clustering keys if specific filter patterns are dominant and pruning is poor.
