---
name: migrate-users
description: Migrate legacy user records (a CSV, JSON or JSON Lines export) to the v2 user schema with cleaned, typed fields, saved as users_v2.json.
---

# Migrating legacy users to v2

A legacy export holds user records with the fields `id`, `full_name`, `email`, `active`, `zip` and `country`. It comes as a UTF-8 CSV with a header row and possibly a byte-order mark, a JSON array of objects, or JSON Lines (one object per line). Every value in it is a string as typed into the old system, except that JSON may give the id as an integer. Turn every record into one v2 record. Keep every record and every id, add none, and keep the export's order.

## Field by field

- `user_id`: the legacy `id`, as a whole number.
- `display_name`: `full_name` with leading and trailing whitespace removed and every inner run of whitespace collapsed to one space. Keep accents and letter case.
- `email`: `email` trimmed and lower-cased.
- `enabled`: `true` when trimming and lower-casing `active` gives `yes`, `true` or `1`. Anything else, including `y` or `enabled`, gives `false`.
- `postal_code`: `zip` trimmed and otherwise kept exactly as written, as text: leading zeros, inner spaces and dashes stay.
- `country_code`: `country` trimmed and upper-cased; when that leaves it blank, `US`.

## Output format

Save `users_v2.json` in the working folder. It holds a JSON array with one object per legacy record, in the export's order. Each object has exactly six keys, each written once. Use `user_id` for the integer, `enabled` for the boolean, and `display_name`, `email`, `postal_code` and `country_code` for the strings. An export with no records gives `[]`.
