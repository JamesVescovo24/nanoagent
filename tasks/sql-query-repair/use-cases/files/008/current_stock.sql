WITH ranked_counts AS (
    SELECT warehouse_id, product_id, units_on_hand,
           ROW_NUMBER() OVER (
               PARTITION BY warehouse_id, product_id
               ORDER BY counted_at DESC, revision
           ) AS count_rank
    FROM stock_counts
)
SELECT p.sku AS sku, w.code AS warehouse, c.units_on_hand AS units_on_hand
FROM ranked_counts AS c
JOIN products AS p ON p.product_id = c.product_id
JOIN warehouses AS w ON w.warehouse_id = c.warehouse_id
WHERE c.count_rank = 1;
