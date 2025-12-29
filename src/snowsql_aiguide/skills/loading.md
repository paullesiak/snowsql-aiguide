---
name: loading
title: Data Loading Best Practices
description: Guidance on COPY INTO usage, staging, and transforming during load.
tags: [loading, copy-into]
---
Use this skill for bulk loads or when troubleshooting load performance.

Checklist:
- Choose the right file format options and compression for your data type.
- Validate staging and COPY options in a small test batch before full loads.
- Use COPY INTO <table> with explicit column lists and casts when needed.
- Handle errors with ON_ERROR settings and review load history.
- Consider transforming data during load only when it keeps pipelines simple and traceable.
