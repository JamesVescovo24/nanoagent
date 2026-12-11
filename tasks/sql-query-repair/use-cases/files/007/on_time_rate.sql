SELECT d.name AS depot,
       ROUND(100 * (SUM(s.delivered_at <= s.promised_by) / COUNT(*))) AS on_time_pct
FROM depots AS d
JOIN deliveries AS s ON s.depot_id = d.depot_id
WHERE s.delivered_at IS NOT NULL
GROUP BY d.depot_id;
