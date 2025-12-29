---
name: recursive-ctes
title: Recursive CTE Best Practices
description: Guidelines for writing and optimizing Recursive Common Table Expressions (CTEs) in Snowflake.
tags: [cte, recursion, hierarchy]
---
Use this skill when querying hierarchical data (e.g., org charts, lineage, bill of materials).

Guidelines:
1) **Structure:**
   - Define the **Anchor Clause**: The starting point of the recursion (non-recursive part).
   - Define the **Recursive Clause**: References the CTE name itself to iterate.
   - Use `UNION ALL` to combine them.

2) **Termination:**
   - Ensure the recursive join condition eventually returns no rows.
   - Use a `depth` counter or `path` tracking to prevent infinite loops if cycles exist (e.g., `WHERE depth < 10` or `NOT ARRAY_CONTAINS(...)`).

3) **Performance:**
   - Filter the Anchor Clause as much as possible to limit the starting set.
   - Avoid complex logic (aggregations, distinct) inside the recursive clause if possible.
   - Project only necessary columns in the recursive steps to minimize memory usage.

4) **Example Pattern:**
   ```sql
   WITH RECURSIVE hierarchy (id, parent_id, path, depth) AS (
       -- Anchor
       SELECT id, parent_id, ARRAY_CONSTRUCT(id), 1
       FROM nodes WHERE parent_id IS NULL
       UNION ALL
       -- Recursive
       SELECT n.id, n.parent_id, ARRAY_APPEND(h.path, n.id), h.depth + 1
       FROM nodes n JOIN hierarchy h ON n.parent_id = h.id
       WHERE h.depth < 20 -- Safety limit
   )
   SELECT * FROM hierarchy;
   ```
