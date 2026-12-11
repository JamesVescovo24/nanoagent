SELECT a.article_id AS article_id, a.title AS title
FROM articles AS a
JOIN sections AS s ON a.section_id = s.section_id
LEFT JOIN sections AS parent ON s.parent_id = parent.section_id
WHERE (s.parent_id IS NULL AND s.name = 'Account and Billing')
   OR (parent.parent_id IS NULL AND parent.name = 'Account and Billing');
