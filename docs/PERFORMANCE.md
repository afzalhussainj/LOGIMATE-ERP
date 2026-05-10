# Performance notes

## Database indexes

- Composite indexes support common filters (e.g. **`AccountingAuditLog`**: `tenant` + `created_at` for audit timelines).
- Operational models (jobs, invoices, etc.) include tenant-scoped indexes where listing/report filters require them.
- **Operational finance:** `Invoice` and `Expense` include `(tenant, status, document_date)` for draft/posted lists and aging-style reports (see migration `opfinance.0008`).

## Query optimization

- **`select_related`** / **`prefetch_related`** are used on hot paths (e.g. exchange rates with currencies; unified audit trail with `select_related("user")`).
- Reporting services aggregate in SQL where possible; avoid unbounded in-Python joins on large tables without limits.

## N+1 avoidance

- List endpoints should prefetch FKs used by serializers.
- If a new serializer touches related objects, add **`select_related`** / **`prefetch_related`** on the corresponding **`get_queryset()`**.
