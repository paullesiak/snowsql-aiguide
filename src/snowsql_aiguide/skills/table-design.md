---
name: table-design
title: Table Design Best Practices
description: Guidance on table modeling, constraints, and storage layout in Snowflake.
tags: [tables, design, best-practices]
---
Use this skill when designing new Snowflake tables or reviewing schema quality.

Checklist:
- Choose data types with intent; avoid over-wide types that increase storage and scan cost.
- Prefer clustering only when you have selective filters with stable access patterns.
- Keep wide tables manageable by isolating infrequently used columns into satellite tables.
- Use transient or temporary tables for intermediate ETL stages.
- Validate physical design with EXPLAIN and query pruning behavior.
