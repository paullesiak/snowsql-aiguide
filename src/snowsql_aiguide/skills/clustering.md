---
name: clustering
title: Clustering and Micro-Partition Pruning
description: Best practices for choosing clustering keys and evaluating pruning effectiveness.
tags: [clustering, performance]
---
Use this skill when queries scan too much data or pruning is weak.

Checklist:
- Start with query patterns: clustering must align with common filter predicates.
- Validate with SYSTEM$CLUSTERING_INFORMATION before and after changes.
- Avoid over-clustering: it can add compute overhead for DML and maintenance.
- Prefer natural orderings (e.g., date + tenant) that match selective filters.
- Re-evaluate clustering on large tables as data distributions evolve.
