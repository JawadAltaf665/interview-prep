# 06 — SOLID, Clean Architecture, DDD, CQRS & Design Patterns (Q196–Q225)

---

### Q196. What is SOLID?

**Answer:** Five principles for code that is easy to change and test:

| | Principle | One line |
|---|---|---|
| **S** | Single Responsibility | A class has one reason to change. |
| **O** | Open/Closed | Open for extension, closed for modification. |
| **L** | Liskov Substitution | A subtype must be usable wherever the base type is. |
| **I** | Interface Segregation | Many small interfaces beat one fat one. |
| **D** | Dependency Inversion | Depend on abstractions, not concretions. |

Details and examples in Q197–Q201.

---

### Q197. Single Responsibility Principle — with an example

**Answer:** One class, one job, one reason to change.

```csharp
// ❌ three reasons to change: business rules, email format, persistence
public class CandidateService
{
    public void Hire(Candidate c)
    {
        // validation + DB save + SMTP email + PDF offer letter
    }
}

// ✅ each class has one job
public class HireCandidateHandler(ICandidateRepository repo, INotificationService notify, IOfferLetterGenerator pdf)
{
    public async Task HandleAsync(Guid candidateId, CancellationToken ct)
    {
        var candidate = await repo.GetByIdAsync(candidateId, ct)
                        ?? throw new NotFoundException("Candidate not found");
        candidate.MarkHired();                                 // domain rule lives in the entity
        await repo.SaveAsync(candidate, ct);
        await notify.SendAsync(candidate.Email, "Congratulations!", ct);
    }
}
```

---

### Q198. Open/Closed Principle

**Answer:** You should be able to add behaviour **without editing existing, tested code** — usually via polymorphism or strategies instead of growing a `switch`.

```csharp
// ❌ every new payment method edits this method (and risks breaking the others)
public decimal Fee(string type) => type switch
{
    "card" => 2.5m, "paypal" => 3.0m, _ => 0m
};

// ✅ add a new class, change nothing else
public interface IPaymentMethod { string Key { get; } decimal Fee(decimal amount); }
public class CardPayment   : IPaymentMethod { public string Key => "card";   public decimal Fee(decimal a) => a * 0.025m; }
public class StripePayment : IPaymentMethod { public string Key => "stripe"; public decimal Fee(decimal a) => a * 0.029m + 0.30m; }

public class FeeCalculator(IEnumerable<IPaymentMethod> methods)
{
    public decimal Fee(string key, decimal amount) =>
        methods.First(m => m.Key == key).Fee(amount);
}
```

---

### Q199. Liskov Substitution Principle

**Answer:** A derived class must honour the base class's contract — no strengthening preconditions, weakening postconditions, or throwing where the base didn't.

```csharp
// ❌ classic violation
public class Rectangle { public virtual int Width { get; set; } public virtual int Height { get; set; } }
public class Square : Rectangle
{
    public override int Width  { set { base.Width = base.Height = value; } }   // surprises callers
    public override int Height { set { base.Width = base.Height = value; } }
}
// Code that sets Width=5, Height=4 and expects Area==20 breaks with a Square.

// ❌ also a violation
public class ReadOnlyRepository : IRepository { public void Add(T e) => throw new NotSupportedException(); }
```

**Fix:** model the real relationship (`IShape` with `Area()`), or split the interface (that's ISP).

---

### Q200. Interface Segregation Principle

**Answer:** Don't force implementers to depend on methods they don't use.

```csharp
// ❌ fat interface
public interface IEmployeeService { void Hire(); void Fire(); void PayBonus(); void GenerateReport(); }

// ✅ segregated
public interface IHiringService  { void Hire(); void Fire(); }
public interface IPayrollService { void PayBonus(); }
public interface IReportService  { void GenerateReport(); }
```

Small role interfaces are also far easier to mock in tests.

---

### Q201. Dependency Inversion Principle — and how is it different from DI?

**Answer:** **DIP** is the *principle*: high-level modules and low-level modules should both depend on **abstractions**, and the abstraction should be owned by the high-level module. **Dependency Injection** is one *technique* to satisfy it; the **IoC container** is the tool that performs the injection.

```csharp
// Application layer owns the abstraction
public interface IEmailSender { Task SendAsync(string to, string subject, string body, CancellationToken ct); }

// Infrastructure implements it (points inward)
public class SendGridEmailSender : IEmailSender { /* ... */ }

// Composition root wires it
builder.Services.AddScoped<IEmailSender, SendGridEmailSender>();
```

---

### Q202. What is Clean Architecture and what is the dependency rule?

**Answer:** A layered design where **all dependencies point inward** toward the domain. Business rules don't know about the database, the web framework or the UI, so those can be swapped or upgraded without touching the core — and the core is unit-testable with no infrastructure at all.

```text
        ┌──────────────────────────────────────────────┐
        │  API / Presentation  (controllers, filters)   │
        │   ┌──────────────────────────────────────┐    │
        │   │  Infrastructure / Persistence        │    │
        │   │   (EF Core, Redis, Stripe, SMTP)     │    │
        │   │   ┌──────────────────────────────┐   │    │
        │   │   │  Application                 │   │    │
        │   │   │  (use cases, CQRS handlers,  │   │    │
        │   │   │   interfaces/ports, DTOs)    │   │    │
        │   │   │   ┌──────────────────────┐   │   │    │
        │   │   │   │      Domain          │   │   │    │
        │   │   │   │ entities, value      │   │   │    │
        │   │   │   │ objects, rules       │   │   │    │
        │   │   │   └──────────────────────┘   │   │    │
        │   │   └──────────────────────────────┘   │    │
        │   └──────────────────────────────────────┘    │
        └──────────────────────────────────────────────┘
                    dependencies point INWARD →
```

The only inward-pointing "trick" you need: Application declares an interface (`IEmailSender`, `ICandidateRepository`), Infrastructure implements it, and the API project wires them up in `Program.cs` (the **composition root**).

---

### Q203. What goes in each layer?

**Answer:**

| Layer | Contains | Never contains |
|---|---|---|
| **Domain** | Entities, value objects, enums, domain events, business rules, domain exceptions | EF attributes, HTTP, DTOs, `DbContext` |
| **Application** | Use cases (commands/queries + handlers), port interfaces, validators, DTOs, mapping | SQL, EF Core, `HttpContext` |
| **Infrastructure/Persistence** | `DbContext`, EF configurations, repositories, external clients (Stripe/SMTP/Redis) | Business rules |
| **API** | Controllers, middleware, filters, DI registration, Swagger | Business rules, direct SQL |

**Interview test they may set:** "Where does validation go?" → *Input shape* validation at the API/Application boundary (FluentValidation); *business invariants* in the Domain entity.

---

### Q204. Why must Domain have zero dependencies?

**Answer:** So the business rules can be tested in milliseconds without a database, and so a technology change (SQL Server → PostgreSQL, EF → Dapper, REST → gRPC) can't force a rewrite of the part that actually encodes the company's value. It also stops persistence concerns from quietly shaping your model.

---

### Q205. Modular monolith vs microservices — what did you choose and why?

**Answer:** A **modular monolith** is one deployable unit with strictly separated modules (own entities, own use cases, communicating through well-defined contracts/events, not through each other's tables).

| | Modular monolith | Microservices |
|---|---|---|
| Deployment | One unit — simple | Many units — needs CI/CD, orchestration |
| Transactions | Local ACID | Distributed / eventual consistency (Saga) |
| Debugging | One process, one log | Distributed tracing needed |
| Scaling | Whole app | Per service |
| Team fit | Small team ✅ | Many independent teams |

**Your answer:** "For IELTS LMS AI I chose a modular monolith — a solo/small team doesn't get microservice benefits but pays the full operational cost. The module boundaries mean I could extract a service later if a specific module needed independent scaling."

---

### Q206. What is DDD? Explain entity, value object, aggregate, repository, domain service, domain event.

**Answer:** Domain-Driven Design puts the **business domain** at the centre, with a shared **ubiquitous language** between developers and domain experts.

| Building block | Meaning | Example |
|---|---|---|
| **Entity** | Has identity that persists over time | `Candidate` (same person even if the name changes) |
| **Value object** | Defined only by its values; immutable; equal by value | `Money`, `Email`, `DateRange` |
| **Aggregate** | A cluster of entities/VOs treated as one consistency unit, with a **root** | `JobPosting` (root) + its `Applications` |
| **Repository** | Collection-like access to aggregate roots | `IJobPostingRepository` |
| **Domain service** | Logic that doesn't naturally belong to one entity | `ApplicationScoringService` |
| **Domain event** | Something meaningful that happened, past tense | `CandidateHired` |

```csharp
public record Email                                    // value object
{
    public string Value { get; }
    public Email(string value)
    {
        if (!value.Contains('@')) throw new ArgumentException("Invalid email");
        Value = value.Trim().ToLowerInvariant();
    }
}
```

---

### Q207. What is an aggregate root and why does it matter?

**Answer:** The single entry point to an aggregate — external code may only hold a reference to the **root**, and all changes inside the boundary go through it. That keeps invariants enforceable in one place and defines the transaction boundary (one aggregate = one transaction, usually).

```csharp
public class JobPosting                       // aggregate root
{
    private readonly List<Application> _applications = new();
    public IReadOnlyCollection<Application> Applications => _applications;   // no direct add
    public JobStatus Status { get; private set; }
    public int Openings { get; private set; }

    public void Apply(Guid candidateId, string coverLetter)   // invariants live here
    {
        if (Status != JobStatus.Open)
            throw new BusinessRuleException("JOB_CLOSED", "This job is no longer accepting applications.");
        if (_applications.Any(a => a.CandidateId == candidateId))
            throw new BusinessRuleException("DUPLICATE_APPLICATION", "Candidate already applied.");

        _applications.Add(new Application(candidateId, coverLetter));
    }
}
```

Note there is **no** public `Applications.Add(...)` — that's the whole point.

---

### Q208. What is CQRS? Do you need separate databases?

**Answer:** **Command Query Responsibility Segregation** — separate the model that **changes** state (commands) from the model that **reads** it (queries). Commands enforce domain rules and return little; queries can bypass the domain and project straight to DTOs for speed.

**No, separate databases are not required.** Most projects (including yours) use one database with separate code paths. Event sourcing and read replicas are optional, advanced additions.

```csharp
public record CreateJobPostingCommand(string Title, int Openings) : IRequest<Guid>;

public class CreateJobPostingHandler(IJobPostingRepository repo) : IRequestHandler<CreateJobPostingCommand, Guid>
{
    public async Task<Guid> Handle(CreateJobPostingCommand cmd, CancellationToken ct)
    {
        var job = JobPosting.Create(cmd.Title, cmd.Openings);   // domain rules
        await repo.AddAsync(job, ct);
        return job.Id;
    }
}

public record GetJobBoardQuery(int Page) : IRequest<IReadOnlyList<JobCardDto>>;
// its handler queries with AsNoTracking + Select — no domain objects needed
```

---

### Q209. What is MediatR and what are pipeline behaviours?

**Answer:** MediatR is an in-process mediator: controllers `Send` a request, and the matching handler runs — so the controller doesn't reference dozens of services and each use case is one small, testable class.

**Pipeline behaviours** are middleware for handlers — perfect for cross-cutting concerns without touching each handler.

```csharp
public class ValidationBehavior<TReq, TRes>(IEnumerable<IValidator<TReq>> validators)
    : IPipelineBehavior<TReq, TRes> where TReq : notnull
{
    public async Task<TRes> Handle(TReq request, RequestHandlerDelegate<TRes> next, CancellationToken ct)
    {
        var failures = validators.Select(v => v.Validate(request))
                                 .SelectMany(r => r.Errors)
                                 .Where(f => f is not null).ToList();
        if (failures.Count > 0) throw new ValidationException(failures);
        return await next();
    }
}
```

Typical behaviours: validation, logging, performance timing, transactions, caching, authorization.

**Balanced view (say this):** "MediatR is great for consistency and cross-cutting behaviours; for a small API it can be indirection without benefit — plain injected services are fine."

---

### Q210. What is the Unit of Work pattern?

**Answer:** It groups multiple repository operations into a single transaction so they commit or roll back together. EF Core's `DbContext` **is** a Unit of Work — `SaveChangesAsync()` is the commit.

```csharp
public interface IUnitOfWork { Task<int> SaveChangesAsync(CancellationToken ct); }
// AppDbContext : DbContext, IUnitOfWork
```

Exposing it as an interface keeps the Application layer free of EF while making the transaction boundary explicit.

---

### Q211. Repository pattern — what and why?

**Answer:** An abstraction that makes data access look like an in-memory collection of aggregate roots, hiding the persistence technology.

```csharp
public interface ICandidateRepository
{
    Task<Candidate?> GetByIdAsync(Guid id, CancellationToken ct);
    Task<IReadOnlyList<Candidate>> GetActiveWithApplicationsAsync(CancellationToken ct);
    Task AddAsync(Candidate candidate, CancellationToken ct);
}
```

**Pros:** testable Application layer, one place for complex queries, no EF leak into the domain.
**Cons:** can degenerate into an anaemic wrapper; may hide EF features you need. See Q164 for the balanced answer.

---

### Q212. What is Inversion of Control?

**Answer:** The framework/container controls object creation and flow, not your code. "Don't call us, we'll call you." DI is the most common form; other examples are template methods, events, and the ASP.NET Core pipeline itself calling your middleware.

---

### Q213. Explain the Singleton pattern — and its problems.

**Answer:** One instance, globally accessible.

```csharp
public sealed class AppConfig
{
    private static readonly Lazy<AppConfig> _instance = new(() => new AppConfig());
    public static AppConfig Instance => _instance.Value;
    private AppConfig() { }
}
```

**Problems:** global mutable state, hidden dependencies (nothing in the constructor tells you it's used), hard to unit test, and thread-safety pitfalls.

**Modern answer:** "I'd register the type as a **singleton in the DI container** instead — same single instance, but injected, mockable and explicit."

---

### Q214. Factory pattern

**Answer:** Encapsulates *which* concrete type to create, so callers depend only on the abstraction.

```csharp
public interface IExportStrategy { byte[] Export(IEnumerable<CandidateDto> rows); }

public class ExportFactory(IServiceProvider sp)
{
    public IExportStrategy Create(string format) => format.ToLowerInvariant() switch
    {
        "csv"  => sp.GetRequiredService<CsvExportStrategy>(),
        "xlsx" => sp.GetRequiredService<ExcelExportStrategy>(),
        _      => throw new NotSupportedException($"Format '{format}' not supported")
    };
}
```

---

### Q215. Strategy pattern

**Answer:** Interchangeable algorithms behind one interface, chosen at runtime. It's the practical way to satisfy the Open/Closed Principle (see Q198). Real uses in your domain: scoring rules, discount rules, export formats, notification channels.

---

### Q216. Observer pattern

**Answer:** A subject notifies many subscribers when something happens. In .NET this is `event`, `IObservable<T>`, MediatR **notifications**, and domain events.

```csharp
public record CandidateHired(Guid CandidateId) : INotification;

public class SendWelcomeEmail(IEmailSender email) : INotificationHandler<CandidateHired>
{
    public Task Handle(CandidateHired n, CancellationToken ct) => email.SendAsync(/*...*/);
}
public class NotifyPayroll : INotificationHandler<CandidateHired> { /* ... */ }
```

One event, many independent reactions, no coupling between them.

---

### Q217. Decorator pattern

**Answer:** Wrap an object to add behaviour without changing it — same interface in, extra behaviour around. Perfect for caching, logging and retries.

```csharp
public class CachedCandidateRepository(ICandidateRepository inner, IMemoryCache cache) : ICandidateRepository
{
    public async Task<Candidate?> GetByIdAsync(Guid id, CancellationToken ct)
        => await cache.GetOrCreateAsync($"candidate:{id}", e =>
        {
            e.AbsoluteExpirationRelativeToNow = TimeSpan.FromMinutes(5);
            return inner.GetByIdAsync(id, ct);
        });
}
```

Register with `services.Decorate<ICandidateRepository, CachedCandidateRepository>()` (Scrutor).

---

### Q218. Adapter and Facade patterns

**Answer:**
- **Adapter** — makes an incompatible third-party API fit your interface. Example: `StripeBillingAdapter : IBillingProvider` translating your domain calls into Stripe SDK calls. It keeps the vendor out of your core.
- **Facade** — one simple entry point over a complicated subsystem, e.g. an `OnboardingFacade` that creates the tenant, seeds roles, sends the invite and starts the trial.

---

### Q219. What is the Specification pattern?

**Answer:** Encapsulates a query/business rule as a reusable, composable object — so "what counts as an active candidate" is defined once.

```csharp
public class ActiveCandidatesSpec : Specification<Candidate>
{
    public ActiveCandidatesSpec(Guid tenantId)
        => Criteria = c => c.TenantId == tenantId && !c.IsDeleted && c.Status == CandidateStatus.Active;
}

var list = await _repo.ListAsync(new ActiveCandidatesSpec(tenantId), ct);
```

Useful when the same filter appears in many places; overkill for a small app.

---

### Q220. Name some anti-patterns you avoid.

**Answer:**

| Anti-pattern | Why it hurts |
|---|---|
| **God class / fat controller** | Thousands of lines, untestable, merge conflicts |
| **Anaemic domain model** | Entities are property bags; rules scatter across services |
| **Service locator** (`GetService` everywhere) | Hides dependencies, breaks compile-time safety |
| **Magic strings/numbers** | Typos become runtime bugs → use constants/enums |
| **Swallowing exceptions** (`catch {}`) | Silent failure, impossible to debug |
| **Premature abstraction** | Interfaces with one implementation "just in case" |
| **Copy-paste programming** | The bug gets fixed in 3 of 5 places |
| **Big ball of mud / circular dependencies** | Nothing can be changed independently |

---

### Q221. What are DRY, KISS and YAGNI?

**Answer:**
- **DRY** — Don't Repeat Yourself: one authoritative place for each piece of knowledge. (But don't over-DRY: two things that merely *look* similar today may diverge tomorrow.)
- **KISS** — Keep It Simple: the boring solution is easier to debug at 3am.
- **YAGNI** — You Aren't Gonna Need It: don't build for imagined future requirements.

A great senior-sounding line: *"I'd rather write the simple version now and refactor when the third real use case appears, than guess an abstraction on day one."*

---

### Q222. How do you implement multi-tenancy in a .NET application?

**Answer:** Three parts.

**1. Tenant resolution** — determine the tenant per request from (a) the JWT claim (most secure), (b) subdomain `acme.app.com`, (c) a header, or (d) a route segment. Store it in a scoped `ITenantContext`.

```csharp
public interface ITenantContext { Guid TenantId { get; } }

public class HttpTenantContext : ITenantContext
{
    public Guid TenantId { get; }
    public HttpTenantContext(IHttpContextAccessor accessor)
        => TenantId = Guid.Parse(accessor.HttpContext!.User.FindFirst("tenant_id")!.Value);
}
```

**2. Data isolation** — `tenant_id` on every tenant-scoped table + an EF **global query filter** so no developer can forget it, plus `tenant_id` first in indexes and unique constraints.

**3. Everything else that leaks** — tenant-prefixed cache keys, tenant ID in logs, tenant-scoped file storage paths, background jobs that carry the tenant, and cross-tenant access returning **404 not 403** (Q139).

**Never** take the tenant ID from a request body or query string — it must come from the authenticated token.

---

### Q223. How would you use Redis in this system?

**Answer:** **Cache-aside** is the default pattern: read cache → miss → read DB → populate cache with a TTL.

```csharp
public async Task<CandidateDto?> GetAsync(Guid id, CancellationToken ct)
{
    var key = $"tenant:{_tenant.TenantId}:candidate:{id}";          // tenant-scoped key!
    var cached = await _cache.GetStringAsync(key, ct);
    if (cached is not null) return JsonSerializer.Deserialize<CandidateDto>(cached);

    var dto = await LoadFromDbAsync(id, ct);
    if (dto is not null)
        await _cache.SetStringAsync(key, JsonSerializer.Serialize(dto),
            new DistributedCacheEntryOptions { AbsoluteExpirationRelativeToNow = TimeSpan.FromMinutes(10) }, ct);
    return dto;
}
```

Also used for: distributed session/refresh-token storage, rate-limit counters, SignalR backplane, and distributed locks.

**Invalidation rules:** delete the key on write, always set a TTL as a safety net, keep keys namespaced (`tenant:{id}:entity:{id}`), and never cache anything the user is authorized to see under a key that doesn't include the authorization scope.

---

### Q224. How do you make an integration (e.g. Stripe billing) reliable?

**Answer:**
1. **Idempotency keys** so a retried "create subscription" doesn't double-charge.
2. **Webhooks over polling**, with **signature verification**, and process each webhook idempotently (store the event ID; ignore duplicates).
3. **Retries with exponential backoff + circuit breaker** (Polly / `AddStandardResilienceHandler`).
4. **Timeouts** on every outbound call — never inherit an infinite default.
5. **Never trust client-side price data** — the server tells Stripe the amount.
6. **Store your own record** of the subscription state so the app works even if the provider is briefly down.
7. **Log the provider's correlation IDs** so support tickets are traceable.

---

### Q225. "Design the hiring/ATS module" — how would you approach a system design question?

**Answer (structure to use for any design question):**

1. **Clarify requirements** — who are the users (recruiter, hiring manager, candidate)? Multi-tenant? Expected volume? Must-have vs nice-to-have?
2. **Model the domain** — `JobPosting` (root) → `Application` → `InterviewStage` → `Offer`; value objects for `Email`, `SalaryRange`; events `ApplicationSubmitted`, `CandidateHired`.
3. **Define the API contract** — `GET /api/v1/job-postings`, `POST /api/v1/job-postings/{id}/applications`, `POST /api/v1/applications/{id}/advance`.
4. **Choose the storage design** — tables + `tenant_id` + indexes on `(tenant_id, status, created_at)`; a stage-history table for the audit trail.
5. **Layer it** — Domain rules in entities; use cases as CQRS handlers; EF repositories in Infrastructure; thin controllers.
6. **Cross-cutting** — JWT auth with role policies (Recruiter vs Hiring Manager), validation, structured logging, global error handling, tenant filter.
7. **Non-functional** — pagination on every list, Redis cache for lookup data, background job for interview reminder emails, rate limits on public apply endpoints, file scanning for CV uploads.
8. **Trade-offs, said out loud** — e.g. "I'd start with a synchronous email send behind an interface, and move it to a queue once volume justifies it."

Finishing with trade-offs is what turns a junior answer into a strong one.

---

⬅️ Back: [05 — SQL](05-sql-server-postgresql.md) | ➡️ Next: [07 — Auth & Security](07-auth-security.md)
