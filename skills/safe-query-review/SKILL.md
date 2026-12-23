---
name: safe-query-review
description: Validate SQL queries for read-only safety, mutation blocking, LIMIT enforcement, and SELECT * warnings before execution.
tools:
  - validate_sql_readonly
guardrails:
  - read_only_only
  - enforce_limit
---

# Safe Query Review Skill

1. Run `validate_sql_readonly(sql)` before passing any generated SQL to a database tool.
2. Reject DDL/DML mutations (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`).
3. Require an explicit bounded `LIMIT` and flag `SELECT *`.
