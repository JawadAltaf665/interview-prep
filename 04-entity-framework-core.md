# 04 — Entity Framework Core (Q141–Q165)

---

### Q141. What is EF Core and what is a `DbContext`?

**Answer:** EF Core is Microsoft's **ORM** — it maps C# classes to database tables and translates LINQ into SQL, so you work with objects instead of ADO.NET commands and data readers.

The **`DbContext`** is the entry point: it represents a session with the database, exposes `DbSet<T>` collections, tracks changes, and saves them in one transaction (it's a **Unit of Work**; each `DbSet<T>` is a **Repository**).

```csharp
public class AppDbContext : DbContext
{
    public AppDbContext(DbContextOptions<AppDbContext> options) : base(options) { }

    public DbSet<Candidate> Candidates => Set<Candidate>();
    public DbSet<JobPosting> JobPostings => Set<JobPosting>();

    protected override void OnModelCreating(ModelBuilder b)
        => b.ApplyConfigurationsFromAssembly(typeof(AppDbContext).Assembly);
}
```

`DbContext` is registered **Scoped** — one per HTTP request — and is **not thread-safe**.

---

### Q142. How does a LINQ query become SQL?

**Answer:** `DbSet<T>` implements `IQueryable<T>`. LINQ operators build an **expression tree** rather than running code. When you materialise (`ToListAsync`, `FirstOrDefaultAsync`, `CountAsync`), the provider (Npgsql, SQL Server) translates that tree into SQL, executes it, and materialises entities.

```csharp
var list = await _db.Candidates
    .Where(c => c.IsActive && c.YearsExperience >= 3)
    .OrderBy(c => c.FullName)
    .Take(20)
    .ToListAsync(ct);
// SELECT ... FROM candidates WHERE is_active AND years_experience >= 3
// ORDER BY full_name LIMIT 20
```

If an operator can't be translated, EF Core 3+ **throws** instead of silently pulling everything into memory (that used to be a huge performance trap).

---

### Q143. Code First vs Database First

**Answer:**
- **Code First** — you write entities and configuration; migrations generate the schema. Best for new projects; the model is versioned in git alongside code. (You used this in IELTS LMS AI.)
- **Database First** — you scaffold entities from an existing database (`dotnet ef dbcontext scaffold`). Best for legacy databases or DBA-owned schemas.

---

### Q144. What are migrations? Which commands do you use?

**Answer:** A migration is a versioned, code-generated diff between the current model and the last snapshot, with `Up()` and `Down()` methods.

```bash
dotnet ef migrations add AddCandidateStatus -p src/Infrastructure -s src/Api
dotnet ef database update
dotnet ef migrations remove                 # undo the last, unapplied one
dotnet ef migrations script v1 v2 -o up.sql # generate SQL for a DBA / release pipeline
dotnet ef database update PreviousMigration # roll back
```

EF tracks applied migrations in the `__EFMigrationsHistory` table.

---

### Q145. What is change tracking?

**Answer:** The `DbContext` keeps a snapshot of every entity it loaded. On `SaveChanges()` it compares current values to the snapshot and generates only the needed INSERT/UPDATE/DELETE statements. Entity states: `Added`, `Unchanged`, `Modified`, `Deleted`, `Detached`.

```csharp
var candidate = await _db.Candidates.FirstAsync(c => c.Id == id, ct);
candidate.Status = CandidateStatus.Hired;   // no explicit Update() needed
await _db.SaveChangesAsync(ct);             // EF detects the change → UPDATE ... SET status
```

---

### Q146. What is `AsNoTracking()` and when should you use it?

**Answer:** It tells EF not to snapshot/track the results — faster and lower memory. Use it for **read-only** queries (list screens, reports, API GETs). Don't use it if you intend to modify and save the entity.

```csharp
var rows = await _db.Candidates.AsNoTracking()
    .Where(c => c.IsActive)
    .ToListAsync(ct);
```

You can make it the default: `optionsBuilder.UseQueryTrackingBehavior(QueryTrackingBehavior.NoTracking)`.

---

### Q147. What does `SaveChangesAsync()` do? Is it transactional?

**Answer:** It writes all tracked changes to the database **inside a single implicit transaction** — if any statement fails, everything rolls back. It returns the number of affected rows. One `SaveChanges` per use case is the goal; that's the Unit of Work in practice.

---

### Q148. Data annotations vs Fluent API — which do you prefer?

**Answer:** Annotations are quick and readable but pollute domain entities with persistence concerns and can't express everything. The **Fluent API** in `IEntityTypeConfiguration<T>` keeps the domain clean and supports everything (composite keys, filters, conversions, indexes).

```csharp
public class CandidateConfiguration : IEntityTypeConfiguration<Candidate>
{
    public void Configure(EntityTypeBuilder<Candidate> b)
    {
        b.ToTable("candidates");
        b.HasKey(c => c.Id);
        b.Property(c => c.FullName).HasMaxLength(200).IsRequired();
        b.Property(c => c.Email).HasMaxLength(256).IsRequired();
        b.HasIndex(c => new { c.TenantId, c.Email }).IsUnique();      // tenant-scoped uniqueness
        b.Property(c => c.Status).HasConversion<string>();
        b.HasQueryFilter(c => !c.IsDeleted);
    }
}
```

In Clean Architecture the Fluent API is the right answer — Domain stays free of EF attributes.

---

### Q149. How do you configure relationships?

**Answer:**

```csharp
// One-to-many: a JobPosting has many Applications
b.HasMany(j => j.Applications)
 .WithOne(a => a.JobPosting)
 .HasForeignKey(a => a.JobPostingId)
 .OnDelete(DeleteBehavior.Cascade);

// One-to-one
b.HasOne(c => c.Profile)
 .WithOne(p => p.Candidate)
 .HasForeignKey<CandidateProfile>(p => p.CandidateId);

// Many-to-many (EF Core 5+ auto join table)
b.HasMany(c => c.Skills).WithMany(s => s.Candidates)
 .UsingEntity<CandidateSkill>();          // explicit join entity when it carries data
```

`DeleteBehavior`: `Cascade`, `Restrict`, `SetNull`, `NoAction`. For soft-deleted domains, `Restrict` is usually safer.

---

### Q150. Eager vs lazy vs explicit loading — and what is the N+1 problem?

**Answer:**

```csharp
// EAGER — one query with JOINs
var job = await _db.JobPostings.Include(j => j.Applications)
                                   .ThenInclude(a => a.Candidate)
                               .FirstOrDefaultAsync(j => j.Id == id, ct);

// EXPLICIT — load on demand, deliberately
await _db.Entry(job).Collection(j => j.Applications).LoadAsync(ct);

// LAZY — needs proxies + virtual navigation properties; loads on property access
```

**N+1 problem:** you fetch a list (1 query), then touch a navigation property inside a loop, firing one query **per row** (N queries). 500 jobs → 501 round trips.

```csharp
// ❌ N+1
var jobs = await _db.JobPostings.ToListAsync();
foreach (var j in jobs) Console.WriteLine(j.Applications.Count);   // query per job (lazy loading)

// ✅ one query
var jobs = await _db.JobPostings
    .Select(j => new { j.Title, Count = j.Applications.Count })
    .ToListAsync();
```

**This is the #1 EF interview question** — know the term and the fix. It's also why lazy loading is usually disabled in web APIs.

---

### Q151. `Include` vs projection with `Select` — which is better?

**Answer:** `Include` materialises **whole entities** (all columns, tracked). A **projection** selects only the columns you need and produces a flat DTO — less data, no tracking, no cartesian explosion from multiple `Include`s.

```csharp
// ✅ best for read APIs
var dto = await _db.JobPostings
    .Where(j => j.Id == id)
    .Select(j => new JobDetailDto(
        j.Id, j.Title,
        j.Applications.Count,
        j.Applications.OrderByDescending(a => a.CreatedAt)
                      .Take(5)
                      .Select(a => a.Candidate.FullName).ToList()))
    .FirstOrDefaultAsync(ct);
```

Rule: **`Include` when you need to modify the graph; `Select` when you need to display it.**

---

### Q152. How do you run raw SQL or a stored procedure from EF Core?

**Answer:**

```csharp
// Query returning entities (parameterised — NEVER string-concatenate)
var hot = await _db.Candidates
    .FromSqlInterpolated($"SELECT * FROM candidates WHERE score > {minScore}")
    .AsNoTracking()
    .ToListAsync(ct);

// Query returning a keyless/DTO type
var stats = await _db.Database
    .SqlQuery<HiringStatDto>($"EXEC usp_GetHiringStats @TenantId = {tenantId}")
    .ToListAsync(ct);

// Non-query
await _db.Database.ExecuteSqlInterpolatedAsync(
    $"UPDATE candidates SET is_active = false WHERE last_login < {cutoff}", ct);
```

Your CV mentions complex stored procedures — the reason to reach for them is heavy set-based reporting or logic that would be slow/awkward in LINQ.

---

### Q153. How do you use an explicit transaction?

**Answer:** `SaveChanges` is already transactional; use an explicit transaction when you need **multiple** `SaveChanges` calls or raw SQL to be atomic.

```csharp
await using var tx = await _db.Database.BeginTransactionAsync(ct);
try
{
    _db.JobPostings.Add(job);
    await _db.SaveChangesAsync(ct);

    await _db.Database.ExecuteSqlInterpolatedAsync($"EXEC usp_AuditJob {job.Id}", ct);

    await tx.CommitAsync(ct);
}
catch
{
    await tx.RollbackAsync(ct);
    throw;
}
```

---

### Q154. How do you handle concurrency conflicts?

**Answer:** **Optimistic concurrency** with a version/rowversion column. EF adds it to the `WHERE` clause; if 0 rows are affected, another user changed the row and EF throws `DbUpdateConcurrencyException` → return **409 Conflict**.

```csharp
public class Candidate { public uint Version { get; set; } /* xmin in PostgreSQL */ }

// SQL Server
b.Property(c => c.RowVersion).IsRowVersion();
// PostgreSQL
b.UseXminAsConcurrencyToken();

try { await _db.SaveChangesAsync(ct); }
catch (DbUpdateConcurrencyException)
{
    return Conflict(new { code = "CONCURRENCY_CONFLICT",
                          message = "Record was modified by another user. Reload and retry." });
}
```

---

### Q155. What are global query filters? (soft delete + multi-tenancy)

**Answer:** A predicate EF appends to **every** query for that entity — the cleanest way to implement soft delete and tenant isolation so a developer can't forget the `WHERE`.

```csharp
protected override void OnModelCreating(ModelBuilder b)
{
    b.Entity<Candidate>().HasQueryFilter(c =>
        !c.IsDeleted && c.TenantId == _tenantContext.CurrentTenantId);
}

// bypass deliberately (admin/reporting only)
var all = await _db.Candidates.IgnoreQueryFilters().ToListAsync(ct);
```

This is the mechanism behind the "cross-tenant access returns 404" rule — the row simply isn't visible.

---

### Q156. How do you seed data?

**Answer:** `HasData` for static reference data (participates in migrations), or a runtime seeder for dynamic/environment data.

```csharp
b.HasData(
    new Role { Id = 1, Name = "Admin" },
    new Role { Id = 2, Name = "Recruiter" });
```

For per-tenant or hashed-password seed data, use a hosted startup seeder inside a scope instead — `HasData` requires fixed, deterministic values.

---

### Q157. How do you define keys, indexes and constraints?

**Answer:**

```csharp
b.HasKey(x => x.Id);                                          // PK
b.HasKey(x => new { x.TenantId, x.Code });                    // composite PK
b.HasIndex(x => x.Email).IsUnique();                          // unique index
b.HasIndex(x => new { x.TenantId, x.CreatedAt });             // composite covering index
b.HasIndex(x => x.Email).HasFilter("is_deleted = false");     // filtered index
b.Property(x => x.Amount).HasPrecision(18, 2);                // decimal precision
b.Property(x => x.CreatedAt).HasDefaultValueSql("now()");
b.ToTable(t => t.HasCheckConstraint("ck_positive", "amount >= 0"));
```

**Multi-tenant tip:** put `TenantId` **first** in composite indexes — every query filters on it.

---

### Q158. What are value conversions and owned types?

**Answer:** **Value conversions** translate a property between the CLR and the database (enum ↔ string, list ↔ JSON). **Owned types** map a value object into the same table as columns.

```csharp
b.Property(c => c.Status).HasConversion<string>();      // store "Hired" not 3

b.OwnsOne(c => c.Address, a =>                          // value object → columns
{
    a.Property(p => p.City).HasColumnName("city");
    a.Property(p => p.Country).HasColumnName("country");
});
```

Storing enums as strings makes the database readable and immune to re-ordering mistakes.

---

### Q159. What are `ExecuteUpdate` / `ExecuteDelete` (EF Core 7+)?

**Answer:** Bulk operations that run **one SQL statement** without loading entities into memory.

```csharp
// ❌ old way: loads 50,000 rows, tracks them, sends 50,000 UPDATEs
var stale = await _db.Sessions.Where(s => s.ExpiresAt < now).ToListAsync();
_db.Sessions.RemoveRange(stale);
await _db.SaveChangesAsync();

// ✅ one statement
await _db.Sessions.Where(s => s.ExpiresAt < now).ExecuteDeleteAsync(ct);

await _db.JobPostings.Where(j => j.ClosesAt < now)
    .ExecuteUpdateAsync(s => s.SetProperty(j => j.IsOpen, false), ct);
```

**Caveat:** they bypass the change tracker, so interceptors/audit logic in `SaveChanges` won't run.

---

### Q160. How do you update a detached entity (e.g. one coming from an HTTP request)?

**Answer:** Prefer **load → modify → save** so only changed columns are updated and validation/audit logic runs. `Update()` marks every property modified and can wipe columns the client didn't send.

```csharp
// ✅ safe
var entity = await _db.Candidates.FirstOrDefaultAsync(c => c.Id == req.Id, ct);
if (entity is null) return NotFound();
entity.FullName = req.FullName;
entity.Email    = req.Email;
await _db.SaveChangesAsync(ct);

// ⚠️ overwrites everything, including fields not in the DTO
_db.Candidates.Update(mappedEntity);
```

---

### Q161. What is connection resiliency?

**Answer:** Automatic retry on transient failures (network blips, cloud database failovers).

```csharp
options.UseNpgsql(conn, o => o.EnableRetryOnFailure(
    maxRetryCount: 5, maxRetryDelay: TimeSpan.FromSeconds(10), errorCodesToAdd: null));
```

**Note:** with retries enabled you must wrap manual transactions in an execution strategy (`db.Database.CreateExecutionStrategy().ExecuteAsync(...)`).

---

### Q162. How do you see the SQL EF generates?

**Answer:**

```csharp
options.UseNpgsql(conn)
       .LogTo(Console.WriteLine, LogLevel.Information)
       .EnableSensitiveDataLogging()      // DEV ONLY — logs parameter values
       .EnableDetailedErrors();

// or per query
var sql = query.ToQueryString();
```

Then check the plan in SSMS/pgAdmin (see [05](05-sql-server-postgresql.md)). "I read the generated SQL and the execution plan" is a great thing to say — it matches your CV's execution-plan work.

---

### Q163. Give an EF Core performance checklist.

**Answer:**

1. `AsNoTracking()` for reads.
2. **Project** with `Select` — don't fetch columns you won't use.
3. Fix **N+1** with `Include` or projections.
4. Filter and page **in the database** (`Where`/`Skip`/`Take` before `ToList`).
5. Avoid multiple `Include`s on collections (cartesian explosion) → use `AsSplitQuery()`.
6. Use `ExecuteUpdate`/`ExecuteDelete` for bulk changes.
7. Index what you filter/sort/join on.
8. `Any()` instead of `Count() > 0`.
9. Batch work into one `SaveChanges`.
10. Cache reference data (Redis/`IMemoryCache`) rather than re-querying it.

---

### Q164. Do you need a repository pattern on top of EF Core?

**Answer:** Balanced answer (this is often a trap question): `DbContext` **is already** a Unit of Work and `DbSet<T>` **is already** a repository, so a thin pass-through repository adds no value. A repository is worth it when you want to (a) keep EF out of the Application layer for Clean Architecture, (b) centralise complex/reused queries as named methods (`GetActiveCandidatesWithApplicationsAsync`), or (c) make unit testing easier without an in-memory provider.

What to avoid: a generic `IRepository<T>` that just re-exposes `IQueryable` — that leaks EF anyway while removing its useful features.

---

### Q165. How do you apply migrations in production?

**Answer:** Not with `db.Database.Migrate()` on startup in a multi-instance deployment — two instances can race, and the app needs schema-altering DB permissions.

Preferred: generate an **idempotent SQL script** in CI (`dotnet ef migrations script --idempotent`) and apply it in a controlled release step, or run `dotnet ef database update` from a single deployment job. Also: keep migrations **backwards compatible** (add column → deploy code → backfill → drop old column) so a rolling deployment never breaks the running version.

---

⬅️ Back: [03 — ASP.NET Core](03-aspnet-core-webapi.md) | ➡️ Next: [05 — SQL Server & PostgreSQL](05-sql-server-postgresql.md)
