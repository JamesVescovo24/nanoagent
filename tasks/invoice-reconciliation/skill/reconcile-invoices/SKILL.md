---
name: reconcile-invoices
description: Reconcile a business's invoices against the payments received and give the balance left on every invoice, refunds and overpayments included.
---

# Reconcile invoices against payments

The person gives you two exports from their accounting or billing system: `invoices.csv`, one row per invoice
(`Invoice`, `Customer`, `Date`, `Amount`, the amount billed), and `payments.csv`, one row per payment received
(`Date`, `Invoice`, `Customer`, `Method`, `Amount`). Work out what is left to pay on every invoice.

Each invoice number appears once in the invoice export, and every payment refers to an invoice in that export.
When there are no payments, `payments.csv` contains just the header. The exports are UTF-8 and may have a byte-order mark.

## The rules

1. **Balance**: an invoice's balance is its billed amount minus the sum of the amounts of all its payment rows.
   Match on the exact invoice number. Count every row, even if two rows look the same or a deposit was received
   before the invoice was issued.
2. **Refunds**: a payment row with a negative amount is money sent back to the customer. Subtracting it raises the
   balance again; never treat it as another payment.
3. **Overpayments**: when a customer paid more than the invoice, the balance is negative (a credit the customer
   holds). Report it as the negative number it is, not as zero.
4. **Every invoice**: report every invoice in `invoices.csv` once, including those fully paid (balance 0.00), those
   with no payment at all, and those billed at 0.00.
5. **Exact money**: amounts are in dollars and represent whole cents. Billed amounts are zero or positive.
   Calculate in cents to keep the balances exact.
6. **Invoice numbers**: copy each invoice number exactly as `invoices.csv` writes it, leading zeros included.

## Output format

Put the balances in an answer block in your final reply. Open it with `<answer>` on a line of its own, list one
line per invoice in the order of `invoices.csv`, and close it with `</answer>` on a line of its own. Each invoice
line gives the invoice number, a space, and its balance in dollars with exactly two decimals. Use a minus sign
before a negative balance and omit currency signs and thousands separators. You can include a brief note outside
the answer block.

```
<answer>
B-100 0.00
B-101 1250.40
B-102 -15.00
</answer>
```
