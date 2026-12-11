---
name: repair-sql
description: Fix a broken read-only SQL report query against a SQLite database so it returns exactly what the report should, and check it by running it.
---

# Repairing a report query

The person has a report query that returns the wrong thing, a copy of the SQLite database it runs on, and says what
the report should show and which columns it has. Fix the query.

## How to work

- Read the database's schema and the query, then find every way the query departs from what the report should
  show. Common faults: a join on the wrong key, an outer join that keeps rows the report must leave out, a filter
  that is missing or compares the wrong value (SQLite compares text case-sensitively), and joins that count a row
  more than once.
- Run your query on the copy (Python's `sqlite3` works) and check its rows against what the report should show,
  worked out by hand from the data.
- If the report takes one row from each group, follow its tie-break rule even when the main sort value is the same.
- The query must be right for any data in this schema, not only for the copy: the report's rules, not the rows you
  see, decide it. It is checked on other databases with the same schema.

## Output format

Put the repaired query in an answer block in your final reply. Put `<answer>` and `</answer>` each on a line of its own,
with just the query between them and no code fence. You can briefly explain the repair outside the block.

Give one read-only `SELECT` statement. It can start with a SQL comment or a `WITH` clause. Return exactly the named
columns in the requested order and the rows the report calls for. Use aliases where needed to give columns their
requested names. Row order is free. Use the attached data and the report's rules, with explicit inputs for any date
arithmetic. The query must run without extensions, randomness, or the machine's current time or time zone.

```
<answer>
SELECT c.name AS name, COUNT(*) AS orders
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.customer_id
GROUP BY c.name
</answer>
```
