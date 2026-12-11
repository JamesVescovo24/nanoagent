SELECT i.invoice_number AS invoice_number, i.customer_name AS customer_name
FROM invoices AS i
WHERE i.invoice_id NOT IN (
    SELECT r.invoice_id
    FROM receipts AS r
    WHERE r.status = 'posted'
);
