SELECT posted_on AS day,
       SUM(SUM(amount_cents)) OVER (ORDER BY posted_on) AS closing_cents
FROM cash_entries
WHERE posted_on BETWEEN '2026-09-01' AND '2026-09-07'
GROUP BY posted_on;
