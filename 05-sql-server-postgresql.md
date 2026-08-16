# 05 — SQL Server, T-SQL & PostgreSQL (Q166–Q195)

> Your CV says *"Wrote complex stored procedures and optimized slow queries through execution plan analysis"* — so expect this section to be probed hard. Q183, Q184 and Q194 are the ones that prove the claim.

---

### Q166. Explain the types of JOIN.

**Answer:**

| Join | Returns |
|---|---|
| `INNER JOIN` | Only rows matching in both tables |
| `LEFT JOIN` | All left rows + matches (NULLs where none) |
| `RIGHT JOIN` | All right rows + matches |
| `FULL OUTER JOIN` | All rows from both sides |
| `CROSS JOIN` | Cartesian product (every combination) |
| `SELF JOIN` | A table joined to itself (e.g. employee → manager) |

```sql
-- all job postings, with applicant count even when zero
SELECT  j.title,
        COUNT(a.id) AS application_count
FROM    job_postings j
LEFT JOIN applications a ON a.job_posting_id = j.id
GROUP BY j.title;

-- self join
SELECT e.name AS employee, m.name AS manager
FROM   employees e
LEFT JOIN employees m ON e.manager_id = m.id;
```

**Trap:** putting a filter on the right table in the `WHERE` clause turns a LEFT JOIN into an INNER JOIN. Put it in the `ON` clause instead.

---

### Q167. Primary key vs foreign key vs unique key

**Answer:**
- **Primary key** — uniquely identifies a row; one per table; **not null**; creates a clustered index by default in SQL Server.
- **Unique key** — also enforces uniqueness but allows one NULL (SQL Server) / multiple NULLs (PostgreSQL); many per table.
- **Foreign key** — references a PK/unique key in another table, enforcing **referential integrity** (you cannot insert an orphan, and deletes are restricted or cascaded).

```sql
CREATE TABLE applications (
    id               uuid PRIMARY KEY,
    tenant_id        uuid NOT NULL,
    job_posting_id   uuid NOT NULL REFERENCES job_postings(id) ON DELETE CASCADE,
    candidate_id     uuid NOT NULL REFERENCES candidates(id),
    CONSTRAINT uq_application UNIQUE (job_posting_id, candidate_id)  -- no double-apply
);
```

---

### Q168. `WHERE` vs `HAVING`

**Answer:** `WHERE` filters **rows before** grouping; `HAVING` filters **groups after** aggregation. Filter as early as possible — `WHERE` is cheaper because fewer rows reach the aggregate.

```sql
SELECT   department, COUNT(*) AS headcount
FROM     employees
WHERE    is_active = true          -- before grouping
GROUP BY department
HAVING   COUNT(*) > 5;             -- after grouping
```

---

### Q169. What is the logical execution order of a SELECT?

**Answer:** Not the order you write it:

`FROM` → `JOIN` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `DISTINCT` → `ORDER BY` → `LIMIT/OFFSET`

That's why you cannot use a `SELECT` alias in `WHERE` (the alias doesn't exist yet) but you *can* use it in `ORDER BY`.

---

### Q170. Subquery vs CTE — and what is a recursive CTE?

**Answer:** A **CTE** (`WITH`) is a named temporary result set — more readable than nested subqueries, reusable within the statement, and can be **recursive**.

```sql
WITH ranked AS (
    SELECT c.id, c.full_name, a.score,
           ROW_NUMBER() OVER (PARTITION BY a.job_posting_id ORDER BY a.score DESC) AS rn
    FROM   candidates c
    JOIN   applications a ON a.candidate_id = c.id
)
SELECT * FROM ranked WHERE rn <= 3;      -- top 3 candidates per job

-- recursive: org chart
WITH RECURSIVE org AS (
    SELECT id, name, manager_id, 1 AS level FROM employees WHERE manager_id IS NULL
    UNION ALL
    SELECT e.id, e.name, e.manager_id, o.level + 1
    FROM   employees e JOIN org o ON e.manager_id = o.id
)
SELECT * FROM org ORDER BY level;
```

(SQL Server uses `WITH org AS (...)` — no `RECURSIVE` keyword.)

---

### Q171. What are window functions?

**Answer:** Functions that compute across a set of rows **related to the current row** without collapsing them into one row (unlike `GROUP BY`).

```sql
SELECT  full_name,
        department,
        salary,
        ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) AS rank_in_dept,
        RANK()       OVER (ORDER BY salary DESC)                          AS overall_rank,
        AVG(salary)  OVER (PARTITION BY department)                       AS dept_avg,
        LAG(salary)  OVER (PARTITION BY department ORDER BY hired_at)     AS previous_hire_salary
FROM employees;
```

`ROW_NUMBER` (always unique) vs `RANK` (ties share a rank, gaps follow) vs `DENSE_RANK` (ties share, no gaps) is a classic follow-up.

---

### Q172. `UNION` vs `UNION ALL`

**Answer:** `UNION` removes duplicates (requires a sort/hash — slower); `UNION ALL` just concatenates. Use `UNION ALL` unless you actually need de-duplication.

---

### Q173. `DELETE` vs `TRUNCATE` vs `DROP`

**Answer:**

| | DELETE | TRUNCATE | DROP |
|---|---|---|---|
| Removes | Selected rows | All rows | The table itself |
| `WHERE` | ✅ | ❌ | ❌ |
| Speed | Slower (row-by-row, logged) | Fast (deallocates pages) | Fast |
| Fires triggers | ✅ | ❌ | ❌ |
| Resets identity | ❌ | ✅ | n/a |
| Rollback in a transaction | ✅ | ✅ (SQL Server/PG) | ✅ (PG) |

---

### Q174. What is normalization? Explain 1NF, 2NF, 3NF.

**Answer:** Organising tables to remove redundancy and update anomalies.

- **1NF** — atomic values, no repeating groups (no `phone1, phone2, phone3` and no comma-separated lists).
- **2NF** — 1NF + every non-key column depends on the **whole** composite key (no partial dependency).
- **3NF** — 2NF + no **transitive** dependency (non-key columns don't depend on other non-key columns).

```text
❌ orders(order_id, customer_id, customer_name, customer_city, product, qty)
   customer_name depends on customer_id, not on order_id → transitive dependency

✅ customers(customer_id, name, city)
   orders(order_id, customer_id, ordered_at)
   order_lines(order_id, product_id, qty)
```

Your CV mentions *"designed normalized schemas for high-volume HR data"* — this is the theory behind that sentence.

---

### Q175. When would you deliberately denormalize?

**Answer:** When read performance matters more than storage/consistency: reporting and analytics tables, caching an expensive aggregate (`application_count` on `job_postings`), storing a snapshot of data that must not change historically (invoice line stores the product name/price at sale time), or avoiding a 6-table join on a hot dashboard.

The trade-off is that you now own keeping the duplicate in sync (triggers, background jobs, or updating in the same transaction).

---

### Q176. Stored procedure vs function vs view

**Answer:**

| | Stored procedure | Function | View |
|---|---|---|---|
| Returns | 0..n result sets, output params | A scalar or a table | A virtual table |
| Can modify data | ✅ | ❌ (mostly) | ❌ (unless updatable/indexed) |
| Usable inside `SELECT` | ❌ | ✅ | ✅ |
| Transactions / error handling | ✅ | ❌ | ❌ |

Use a **view** to simplify/secure a complex query, a **function** for reusable calculations, and a **stored procedure** for multi-step business operations with transactions.

---

### Q177. Write a stored procedure with parameters, transaction and error handling.

**Answer (T-SQL):**

```sql
CREATE OR ALTER PROCEDURE usp_MoveApplicationStage
    @ApplicationId  UNIQUEIDENTIFIER,
    @NewStage       NVARCHAR(50),
    @ChangedBy      UNIQUEIDENTIFIER,
    @RowsAffected   INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;                    -- don't send "n rows affected" chatter

    BEGIN TRY
        BEGIN TRANSACTION;

        IF NOT EXISTS (SELECT 1 FROM applications WHERE id = @ApplicationId)
            THROW 50001, 'Application not found', 1;

        UPDATE applications
           SET stage = @NewStage, updated_at = SYSUTCDATETIME(), updated_by = @ChangedBy
         WHERE id = @ApplicationId;

        SET @RowsAffected = @@ROWCOUNT;

        INSERT INTO application_stage_history (id, application_id, stage, changed_by, changed_at)
        VALUES (NEWID(), @ApplicationId, @NewStage, @ChangedBy, SYSUTCDATETIME());

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;                          -- rethrow, preserving error info
    END CATCH
END
```

**Talking points:** `SET NOCOUNT ON`, explicit transaction, `TRY/CATCH` + `THROW`, output parameter, and an audit-history insert in the same transaction.

---

### Q178. What is a transaction? What is ACID?

**Answer:** A transaction is a unit of work that either fully commits or fully rolls back.

- **Atomicity** — all or nothing.
- **Consistency** — constraints hold before and after.
- **Isolation** — concurrent transactions don't corrupt each other.
- **Durability** — once committed, it survives a crash.

---

### Q179. What are isolation levels? What is a deadlock?

**Answer:**

| Level | Prevents |
|---|---|
| Read Uncommitted | nothing (dirty reads possible) |
| **Read Committed** (default) | dirty reads |
| Repeatable Read | + non-repeatable reads |
| Serializable | + phantom reads |
| Snapshot / RCSI | readers don't block writers (versioning) |

**Deadlock** = two transactions each hold a lock the other needs, so neither can proceed; the engine kills one as the "deadlock victim".

**Avoid deadlocks by:** accessing tables in a consistent order everywhere, keeping transactions short, not doing application work (HTTP calls, user prompts) inside a transaction, using appropriate indexes (fewer rows locked), and using snapshot isolation for read-heavy workloads.

---

### Q180. Clustered vs non-clustered index

**Answer:**
- **Clustered** — defines the **physical order** of the rows; the table *is* the index. Only **one** per table (usually the PK).
- **Non-clustered** — a separate structure with key columns + a pointer/row locator back to the table. Many allowed. May require a **key lookup** to fetch extra columns — avoid with `INCLUDE`.

```sql
CREATE CLUSTERED INDEX ix_apps_created ON applications(created_at);

CREATE NONCLUSTERED INDEX ix_apps_tenant_status
    ON applications(tenant_id, status)
    INCLUDE (candidate_id, job_posting_id);   -- covering index, no key lookup
```

PostgreSQL has no clustered index in the same sense (heap tables + a one-off `CLUSTER` command); its equivalent story is index-only scans with covering `INCLUDE` indexes.

---

### Q181. How do you decide which indexes to create?

**Answer:** Index the columns you **filter (`WHERE`), join (`ON`), sort (`ORDER BY`) and group by**. Composite index column order = **equality columns first, then range, then sort**. Add `INCLUDE` columns to cover the SELECT list.

```sql
-- for: WHERE tenant_id = ? AND status = ? ORDER BY created_at DESC
CREATE INDEX ix_apps_tenant_status_created
    ON applications(tenant_id, status, created_at DESC);
```

In multi-tenant systems `tenant_id` almost always belongs first.

---

### Q182. When do indexes hurt?

**Answer:** Every index must be maintained on `INSERT`/`UPDATE`/`DELETE`, consumes storage and memory, and can slow bulk loads. Too many overlapping indexes also confuse the optimizer. Low-selectivity columns (e.g. a `bit` flag with 50/50 split) rarely benefit unless used in a filtered index.

Watch for: duplicate/near-duplicate indexes, indexes with zero seeks in `sys.dm_db_index_usage_stats`, and fragmented indexes needing rebuild/reorganise.

---

### Q183. How do you read an execution plan?

**Answer:** Turn on the actual plan (SSMS `Ctrl+M`, or `EXPLAIN (ANALYZE, BUFFERS)` in PostgreSQL) and look for:

1. **Table/Index Scan** on a big table where you expected a **Seek** → missing or unusable index.
2. **Key Lookup / Bookmark Lookup** in a loop → add `INCLUDE` columns to make the index covering.
3. **Big arrows** (thick lines) → many rows flowing between operators.
4. **Estimated vs actual rows** far apart → stale statistics or a non-SARGable predicate/parameter sniffing.
5. **Sort / Hash Match spills to tempdb** → memory pressure, often fixed by an index that provides order.
6. The **highest-cost operator** — start there, not at the top.

Say it like this: *"I look for scans where seeks are expected, big estimate-vs-actual gaps, and key lookups; then I fix the predicate or add a covering index and compare logical reads before/after."*

---

### Q184. What makes a query slow? What does "SARGable" mean?

**Answer:** A predicate is **SARGable** (Search-ARGument-able) when the engine can use an index seek. Wrapping a column in a function or doing arithmetic on it kills the index.

```sql
-- ❌ non-SARGable: function on the column → index scan
WHERE YEAR(created_at) = 2026
WHERE UPPER(email) = 'A@B.COM'
WHERE candidate_id + 0 = @id
WHERE email LIKE '%gmail.com'          -- leading wildcard can't seek

-- ✅ SARGable
WHERE created_at >= '2026-01-01' AND created_at < '2027-01-01'
WHERE email = @email                    -- with a case-insensitive collation / stored normalised
WHERE email LIKE 'jawad%'
```

Other common causes: `SELECT *`, missing indexes, N+1 from the app, implicit type conversions (nvarchar vs varchar), stale statistics, huge `OFFSET` pagination, and row-by-row cursors instead of set-based SQL.

---

### Q185. Temp table vs table variable vs CTE

**Answer:**

| | `#temp` table | `@table` variable | CTE |
|---|---|---|---|
| Storage | tempdb, has statistics | tempdb, (mostly) no statistics | No storage — inlined into the query |
| Indexes | ✅ can add | limited | ❌ |
| Best for | Large intermediate sets reused several times | Small sets (< ~100 rows) | Readability, recursion, single use |

A CTE is **not** a temp table — it is not materialised, and referencing it twice may execute it twice.

---

### Q186. What is a trigger? Should you use them?

**Answer:** Code that fires automatically on `INSERT`/`UPDATE`/`DELETE` (`AFTER` or `INSTEAD OF`). Useful for audit trails and enforcing invariants the app can't. Risky because they're invisible to developers, run inside the caller's transaction, can slow bulk operations, and make debugging hard. Prefer application-level logic or built-in temporal tables when possible.

---

### Q187. How does SQL handle NULL?

**Answer:** `NULL` means "unknown", so **any comparison with it is unknown**, not true.

```sql
WHERE column = NULL      -- ❌ never matches
WHERE column IS NULL     -- ✅

SELECT COALESCE(nickname, full_name, 'Unknown');   -- first non-null (ANSI standard)
SELECT ISNULL(nickname, 'Unknown');                -- SQL Server only, 2 args

-- aggregates ignore NULLs
SELECT COUNT(*), COUNT(phone) FROM candidates;     -- different numbers!
```

`NOT IN` with a subquery containing NULLs returns **no rows** — a classic bug; use `NOT EXISTS`.

---

### Q188. How do you do conditional logic in SQL?

**Answer:** `CASE`, including **conditional aggregation** (very handy for dashboards).

```sql
SELECT
    j.title,
    COUNT(*)                                                          AS total,
    SUM(CASE WHEN a.status = 'Hired'    THEN 1 ELSE 0 END)            AS hired,
    SUM(CASE WHEN a.status = 'Rejected' THEN 1 ELSE 0 END)            AS rejected,
    CAST(100.0 * SUM(CASE WHEN a.status = 'Hired' THEN 1 ELSE 0 END)
         / NULLIF(COUNT(*), 0) AS decimal(5,2))                       AS hire_rate_pct
FROM applications a
JOIN job_postings j ON j.id = a.job_posting_id
GROUP BY j.title;
```

`NULLIF(x, 0)` is the standard trick to avoid divide-by-zero.

---

### Q189. `IDENTITY` / sequence vs GUID primary keys

**Answer:**

| | int IDENTITY / serial | GUID (uuid) |
|---|---|---|
| Size | 4–8 bytes | 16 bytes |
| Ordered inserts | ✅ sequential, no page splits | ❌ random → fragmentation (fix with sequential GUIDs) |
| Generated by client | ❌ needs a DB round trip | ✅ before insert |
| Safe to expose in URLs | ❌ enumerable | ✅ non-guessable |
| Merging across databases/tenants | Collisions | Globally unique |

Multi-tenant SaaS (your projects) usually chooses **GUID/uuid** for non-enumerable IDs and easy distributed generation, accepting the size cost.

---

### Q190. How do you paginate in SQL?

**Answer:**

```sql
-- SQL Server 2012+ / PostgreSQL both support this ANSI form
SELECT id, full_name
FROM   candidates
WHERE  tenant_id = @tenantId
ORDER  BY created_at DESC, id DESC          -- deterministic tie-breaker!
OFFSET @skip ROWS FETCH NEXT @take ROWS ONLY;

-- PostgreSQL shorthand
... ORDER BY created_at DESC LIMIT 20 OFFSET 40;
```

**Deep-paging problem:** `OFFSET 100000` still reads and discards 100,000 rows. For large datasets use **keyset (cursor) pagination**:

```sql
WHERE (created_at, id) < (@lastCreatedAt, @lastId)
ORDER BY created_at DESC, id DESC
FETCH NEXT 20 ROWS ONLY;
```

---

### Q191. What is SQL injection and how do you prevent it?

**Answer:** Injecting SQL through unsanitised input so it becomes part of the command.

```csharp
// ❌ vulnerable — input "x'; DROP TABLE users;--" is executed
var sql = $"SELECT * FROM users WHERE email = '{email}'";

// ✅ parameterised — the value is never parsed as SQL
await _db.Users.FromSqlInterpolated($"SELECT * FROM users WHERE email = {email}").ToListAsync();

// ✅ ADO.NET
cmd.CommandText = "SELECT * FROM users WHERE email = @email";
cmd.Parameters.AddWithValue("@email", email);
```

Prevention: **always parameterise** (LINQ does this for you), use least-privilege DB accounts, validate input, and avoid dynamic SQL — if you must build it, whitelist column/sort names rather than concatenating them.

---

### Q192. Key differences between SQL Server and PostgreSQL you've hit in practice.

**Answer:**

| | SQL Server (T-SQL) | PostgreSQL |
|---|---|---|
| Identifier case | Case-insensitive, `[brackets]` | Case-sensitive when quoted; convention is `snake_case` |
| Auto ID | `IDENTITY(1,1)` | `SERIAL` / `GENERATED ALWAYS AS IDENTITY` |
| Top N | `SELECT TOP 10` | `LIMIT 10` |
| String concat | `+` | `||` |
| Now (UTC) | `SYSUTCDATETIME()` | `now() at time zone 'utc'` |
| GUID | `UNIQUEIDENTIFIER`, `NEWID()` | `uuid`, `gen_random_uuid()` |
| Booleans | `BIT` (0/1) | real `boolean` |
| JSON | `nvarchar` + `JSON_VALUE` | native `jsonb` with indexing |
| Concurrency token | `rowversion` | system column `xmin` |
| Case-insensitive compare | Collation-based, often default | Explicit `ILIKE` / `citext` / `lower()` |

You've used both (SQL Server at Solvefy, PostgreSQL in IELTS LMS AI) — mentioning two or three of these concretely lands well.

---

### Q193. How do you design a multi-tenant schema?

**Answer:** Three models:

1. **Shared database, shared schema** with a `tenant_id` column on every tenant-scoped table — cheapest, easiest to operate; isolation depends on always filtering (enforce via EF global query filters and/or PostgreSQL Row-Level Security).
2. **Shared database, schema per tenant** — better isolation, harder migrations.
3. **Database per tenant** — strongest isolation and per-tenant backup/restore; most expensive, and migrations must fan out.

Shared-schema essentials: `tenant_id` on every table, `tenant_id` first in composite indexes and unique constraints (`UNIQUE (tenant_id, email)`), and never trusting a tenant ID that arrives from the client — derive it from the authenticated token.

---

### Q194. A screen takes 20 seconds to load. How do you find and fix the slow query?

**Answer (say it as a method — this is the answer that impresses):**

1. **Measure, don't guess** — check the API logs/timings to confirm it's the database and not the frontend.
2. **Capture the SQL** — EF `LogTo`/`ToQueryString`, Extended Events, `pg_stat_statements`, or the SQL Server "top queries by duration" report.
3. **Reproduce it in SSMS/pgAdmin** with realistic parameters and turn on the **actual execution plan** + `SET STATISTICS IO, TIME ON`.
4. **Read the plan** — scans, key lookups, spills, estimate vs actual gaps (Q183).
5. **Fix the biggest cause first:** rewrite the non-SARGable predicate, add a covering index, remove `SELECT *`, break a giant query up, or fix an N+1 in the application layer.
6. **Verify** — compare logical reads and duration before/after, not just wall-clock on one run.
7. **Guard it** — add the index in a migration, cache reference data, and add pagination so the query can't grow unbounded.

---

### Q195. `EXISTS` vs `IN` vs `JOIN` — which is fastest?

**Answer:** Modern optimizers usually produce the same plan for `EXISTS` and `IN` on simple cases, but:
- **`EXISTS`** short-circuits on the first match and is **NULL-safe** — prefer it for "does a related row exist", and always for `NOT EXISTS`.
- **`IN`** is fine for a small, literal list.
- **`JOIN`** is right when you need columns from the other table — but it can **duplicate rows** if the join isn't unique.

```sql
-- ✅ no duplicates, stops at first match
SELECT j.* FROM job_postings j
WHERE EXISTS (SELECT 1 FROM applications a WHERE a.job_posting_id = j.id);

-- ⚠️ returns one row per application
SELECT j.* FROM job_postings j JOIN applications a ON a.job_posting_id = j.id;
```

---

⬅️ Back: [04 — EF Core](04-entity-framework-core.md) | ➡️ Next: [06 — Architecture, SOLID & Patterns](06-architecture-solid-patterns.md)
