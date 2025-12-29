---
name: dynamic-tables
title: Dynamic Tables Performance
description: Best practices for defining and operating dynamic tables at scale.
tags: [dynamic-tables, performance]
---
Use this skill when dynamic tables are slow to refresh or costly.

Checklist:
- Keep source queries selective; avoid unnecessary joins or wide projections.
- Use clear refresh targets and measure refresh lag.
- Prefer incremental-friendly logic where possible.
- Monitor refresh history and adjust warehouse sizing to meet SLAs.
- Validate changes with EXPLAIN and measure scanned bytes per refresh.
