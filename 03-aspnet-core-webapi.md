# 03 — ASP.NET Core Web API (Q96–Q140)

---

### Q96. Walk me through what happens when a request hits an ASP.NET Core Web API.

**Answer:**

1. **Kestrel** (the built-in cross-platform web server) accepts the TCP request — possibly behind IIS/Nginx acting as a reverse proxy.
2. It builds an `HttpContext` and pushes it through the **middleware pipeline** (exception handler → HTTPS redirect → routing → CORS → authentication → authorization → endpoints).
3. **Routing** matches the URL/verb to an endpoint (controller action or minimal API).
4. **Model binding** fills action parameters from route/query/body/headers, then **validation** runs.
5. **Filters** run (authorization → resource → action → exception → result).
6. The action executes, usually calling an injected service → repository → EF Core → database.
7. The result is **formatted** (JSON by default) and travels **back out** through the same middleware in reverse.

Saying this structure out loud scores very well — it shows you understand the framework, not just controllers.

---

### Q97. What is ASP.NET Core and how is it different from ASP.NET Framework?

**Answer:** ASP.NET Core is the modern, **cross-platform** (Windows/Linux/macOS), open-source, high-performance rewrite. Differences from classic ASP.NET (.NET Framework 4.x):

| | ASP.NET (Framework) | ASP.NET Core |
|---|---|---|
| Platform | Windows only | Cross-platform |
| Host | IIS + `System.Web` | Kestrel, self-hosted, any reverse proxy, Docker |
| DI | Third-party | **Built in** |
| Config | `web.config` | `appsettings.json` + environment variables + providers |
| Pipeline | HTTP modules/handlers | Middleware |
| MVC/Web API | Separate stacks | Unified |
| Performance | Slower | Much faster; async-first |

---

### Q98. What is in `Program.cs` in a modern .NET app?

**Answer:** Since .NET 6, the **minimal hosting model** merges `Program` and `Startup` into one file: build config + DI, build the app, compose the middleware pipeline, run.

```csharp
var builder = WebApplication.CreateBuilder(args);

// ---- 1. Services (DI container) ----
builder.Services.AddControllers();
builder.Services.AddDbContext<AppDbContext>(o =>
    o.UseNpgsql(builder.Configuration.GetConnectionString("Default")));
builder.Services.AddScoped<ICandidateService, CandidateService>();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

// ---- 2. Middleware pipeline (ORDER MATTERS) ----
app.UseExceptionHandler("/error");
if (app.Environment.IsDevelopment()) { app.UseSwagger(); app.UseSwaggerUI(); }
app.UseHttpsRedirection();
app.UseRouting();
app.UseCors("Default");
app.UseAuthentication();
app.UseAuthorization();
app.MapControllers();

app.Run();
```

Older projects (ASP.NET Zero / .NET 5 and earlier) use `Startup.cs` with `ConfigureServices` + `Configure` — same two responsibilities, different shape.

---

### Q99. What is Kestrel? Why put IIS in front of it?

**Answer:** **Kestrel** is ASP.NET Core's built-in HTTP server — fast and cross-platform. In production it's often placed behind a **reverse proxy** (IIS on Windows, Nginx on Linux) for: TLS/certificate management, port sharing on 80/443, request filtering, connection buffering (slow-client protection), process activation and recycling, and Windows authentication.

On IIS this is the **ASP.NET Core Module (ANCM)** with `web.config`, in either *in-process* (default, faster) or *out-of-process* hosting mode.

---

### Q100. What is middleware? How do you write one?

**Answer:** Middleware is a component in the request pipeline. Each one gets the `HttpContext` and a `next` delegate; it may act before and after `next`, or **short-circuit** by not calling `next`.

```csharp
public class RequestTimingMiddleware
{
    private readonly RequestDelegate _next;
    private readonly ILogger<RequestTimingMiddleware> _logger;

    public RequestTimingMiddleware(RequestDelegate next, ILogger<RequestTimingMiddleware> logger)
        => (_next, _logger) = (next, logger);

    public async Task InvokeAsync(HttpContext context)
    {
        var sw = Stopwatch.StartNew();
        await _next(context);                       // pass to the next middleware
        _logger.LogInformation("{Method} {Path} → {Status} in {Ms}ms",
            context.Request.Method, context.Request.Path,
            context.Response.StatusCode, sw.ElapsedMilliseconds);
    }
}

// register
app.UseMiddleware<RequestTimingMiddleware>();
```

`app.Use(...)` = pass-through, `app.Run(...)` = terminal, `app.Map(...)` = branch by path.

---

### Q101. Middleware vs filters — what's the difference?

**Answer:** Middleware sits in the **HTTP pipeline** and sees every request, including static files and 404s; it knows nothing about MVC (no model binding, no action context). **Filters** run **inside** MVC around action execution and know the controller, action arguments and action result.

| Use middleware for | Use filters for |
|---|---|
| Cross-cutting HTTP: logging, CORS, auth, compression, correlation IDs, global exception handling | MVC concerns: validation, per-action authorization policies, caching an action result, wrapping responses in an envelope |

---

### Q102. Why does middleware order matter? Give an example bug.

**Answer:** Middleware executes in registration order. Wrong order silently breaks behaviour:

- `UseAuthentication()` **must** come before `UseAuthorization()` — otherwise there's no `User` principal to authorize and everything is a 401.
- `UseCors()` must be after `UseRouting()` and before the endpoints, or preflight requests fail.
- `UseExceptionHandler()` should be **first** so it can catch exceptions from everything after it.
- `UseStaticFiles()` early = static files skip auth (usually desirable, sometimes a security bug).

---

### Q103. What is Dependency Injection and why does ASP.NET Core build it in?

**Answer:** DI = a class declares its dependencies through its constructor and a **container** supplies them (Inversion of Control). Benefits: loose coupling, testability (inject a mock), single place to configure lifetimes, and honest dependencies (you can see what a class needs by reading its constructor).

```csharp
public class CandidateController : ControllerBase
{
    private readonly ICandidateService _service;         // depends on abstraction
    public CandidateController(ICandidateService service) => _service = service;

    [HttpGet("{id:guid}")]
    public async Task<IActionResult> Get(Guid id, CancellationToken ct)
        => Ok(await _service.GetAsync(id, ct));
}

// Program.cs
builder.Services.AddScoped<ICandidateService, CandidateService>();
```

---

### Q104. Transient vs Scoped vs Singleton — explain with a real consequence.

**Answer:**

| Lifetime | New instance | Use for |
|---|---|---|
| **Transient** | Every time it's requested | Lightweight, stateless helpers |
| **Scoped** | Once per HTTP request | `DbContext`, repositories, unit of work, per-request tenant context |
| **Singleton** | Once for the app lifetime | Caches, configuration, `IHttpClientFactory`, stateless thread-safe services |

**Real consequence:** `DbContext` must be **Scoped**. If you register it Singleton, all concurrent requests share one context → change-tracker bloat, cross-request data leaks and `A second operation started on this context` exceptions.

---

### Q105. What is a captive dependency?

**Answer:** Injecting a **shorter-lived** service into a **longer-lived** one — e.g. a Scoped `DbContext` into a Singleton service. The singleton captures the first request's context and keeps it forever → stale data and crashes. .NET detects many of these at startup with scope validation in Development.

**Fix:** inject `IServiceScopeFactory` and create a scope per unit of work.

```csharp
public class CleanupJob(IServiceScopeFactory scopeFactory) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        using var scope = scopeFactory.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();  // correct scope
        // ...
    }
}
```

---

### Q106. What are the different ways to register services?

**Answer:**

```csharp
services.AddScoped<IRepo, EfRepo>();                        // interface → implementation
services.AddSingleton<IClock>(new SystemClock());           // instance
services.AddScoped<IRepo>(sp => new EfRepo(sp.GetRequiredService<AppDbContext>())); // factory
services.AddScoped(typeof(IRepository<>), typeof(EfRepository<>));  // open generics
services.TryAddScoped<IRepo, EfRepo>();                     // only if not already registered
services.AddHttpClient<IPayClient, StripeClient>();         // typed HttpClient
services.Configure<JwtOptions>(config.GetSection("Jwt"));   // options pattern
```

---

### Q107. How does configuration work in ASP.NET Core?

**Answer:** Configuration is layered from multiple providers; **later providers override earlier ones**:

`appsettings.json` → `appsettings.{Environment}.json` → User Secrets (Dev) → Environment variables → Command-line args.

```csharp
var conn   = builder.Configuration.GetConnectionString("Default");
var issuer = builder.Configuration["Jwt:Issuer"];                 // colon = nesting
```

The environment comes from `ASPNETCORE_ENVIRONMENT` (`Development`/`Staging`/`Production`).
**Never** commit secrets — use User Secrets locally and environment variables / a vault in production.

---

### Q108. `IOptions<T>` vs `IOptionsSnapshot<T>` vs `IOptionsMonitor<T>`

**Answer:** The **options pattern** binds a config section to a strongly typed class.

| Interface | Lifetime | Reloads on file change |
|---|---|---|
| `IOptions<T>` | Singleton | ❌ |
| `IOptionsSnapshot<T>` | Scoped (per request) | ✅ |
| `IOptionsMonitor<T>` | Singleton + change callbacks | ✅ |

```csharp
public class JwtOptions { public string Issuer { get; set; } = ""; public int ExpiryMinutes { get; set; } }

builder.Services.Configure<JwtOptions>(builder.Configuration.GetSection("Jwt"));

public class TokenService(IOptions<JwtOptions> options)
{
    private readonly JwtOptions _jwt = options.Value;
}
```

---

### Q109. How do you do logging? What is structured logging?

**Answer:** Inject `ILogger<T>` and log with **message templates**, not string interpolation, so properties are captured as structured data (searchable in Seq/ELK/Application Insights).

```csharp
// ✅ structured: CandidateId is a queryable property
_logger.LogInformation("Candidate {CandidateId} moved to {Status}", id, status);

// ❌ just a flat string, unsearchable
_logger.LogInformation($"Candidate {id} moved to {status}");
```

Levels: Trace < Debug < Information < Warning < Error < Critical. **Serilog** is the common provider (sinks to file/console/Seq/DB) with enrichers for correlation ID, user and tenant.

**Say this** (it's on your CV): "I diagnosed production issues by adding structured logs with correlation IDs and tenant IDs, so I could trace a single failing request end to end instead of guessing."

---

### Q110. Controllers vs Minimal APIs — when to use which?

**Answer:** **Controllers** give conventions, filters, model binding attributes and a familiar structure — better for large APIs with many cross-cutting rules. **Minimal APIs** (`app.MapGet(...)`) have less ceremony and slightly less overhead — great for microservices, internal endpoints and small services.

```csharp
app.MapGet("/api/v1/candidates/{id:guid}",
    async (Guid id, ICandidateService svc, CancellationToken ct) =>
        await svc.GetAsync(id, ct) is { } c ? Results.Ok(c) : Results.NotFound());
```

---

### Q111. Attribute routing vs conventional routing; route constraints

**Answer:** Web APIs use **attribute routing** — the route lives on the controller/action. Conventional routing (`{controller}/{action}/{id}`) is an MVC-web-app pattern.

```csharp
[ApiController]
[Route("api/v1/[controller]")]                 // → api/v1/candidates
public class CandidatesController : ControllerBase
{
    [HttpGet("{id:guid}")]                     // GET api/v1/candidates/{guid}
    public Task<IActionResult> GetById(Guid id) => ...;

    [HttpGet("{id:guid}/applications")]        // sub-resource
    public Task<IActionResult> GetApplications(Guid id) => ...;

    [HttpPost("{id:guid}/archive")]            // non-CRUD action
    public Task<IActionResult> Archive(Guid id) => ...;
}
```

Constraints: `{id:int}`, `{id:guid}`, `{slug:alpha}`, `{page:min(1)}`, `{code:length(3)}`.

---

### Q112. What does the `[ApiController]` attribute do?

**Answer:** It opts the controller into API conventions:
1. **Automatic 400** on invalid `ModelState` (no manual `if (!ModelState.IsValid)`).
2. **Inferred binding sources** — complex types from body, simple types from route/query.
3. **`ProblemDetails`** (RFC 7807) responses for errors.
4. Requires attribute routing.
5. Multipart/form-data inference for `IFormFile`.

---

### Q113. What is model binding? Name the binding source attributes.

**Answer:** Model binding maps incoming HTTP data onto action parameters.

```csharp
[HttpPost("{id:guid}/notes")]
public async Task<IActionResult> AddNote(
    [FromRoute]   Guid id,                 // URL segment
    [FromQuery]   bool notify,             // ?notify=true
    [FromBody]    NoteRequest body,        // JSON body
    [FromHeader(Name = "X-Tenant-Id")] string tenant,
    [FromServices] INoteService service,   // from DI
    CancellationToken ct) { ... }

// [FromForm] for multipart / form posts (file uploads)
```

Only **one** `[FromBody]` parameter is allowed per action — the body is read once.

---

### Q114. How do you validate incoming requests?

**Answer:** Two common ways.

**Data annotations** (built in):

```csharp
public class CreateCandidateRequest
{
    [Required, StringLength(100)]      public string FullName { get; set; } = "";
    [Required, EmailAddress]           public string Email { get; set; } = "";
    [Range(0, 60)]                     public int YearsExperience { get; set; }
    [RegularExpression(@"^\+?\d{7,15}$")] public string? Phone { get; set; }
}
```

**FluentValidation** (better for complex/conditional rules and cleaner testing):

```csharp
public class CreateCandidateValidator : AbstractValidator<CreateCandidateRequest>
{
    public CreateCandidateValidator(ICandidateRepository repo)
    {
        RuleFor(x => x.Email).NotEmpty().EmailAddress()
            .MustAsync(async (e, ct) => !await repo.EmailExistsAsync(e, ct))
            .WithMessage("Email already registered.");
        RuleFor(x => x.YearsExperience).InclusiveBetween(0, 60);
    }
}
```

Always validate at the **API boundary** — never trust the client, even if Angular already validated.

---

### Q115. HTTP verbs — meaning, safety and idempotency

**Answer:**

| Verb | Purpose | Safe | Idempotent |
|---|---|---|---|
| GET | Read | ✅ | ✅ |
| POST | Create / non-idempotent action | ❌ | ❌ |
| PUT | Full replace | ❌ | ✅ |
| PATCH | Partial update | ❌ | ❌ (usually) |
| DELETE | Remove | ❌ | ✅ |

**Idempotent** = calling it N times has the same effect as calling it once. This matters for retries: a client can safely retry a `PUT` after a network timeout, but retrying a `POST /payments` may double-charge — which is why payment APIs use an **idempotency key**.

---

### Q116. Which HTTP status codes should an API return?

**Answer:**

| Code | When |
|---|---|
| 200 OK | Successful GET/PUT/PATCH |
| 201 Created | Resource created (+ `Location` header) |
| 202 Accepted | Async/queued work started |
| 204 No Content | Successful DELETE or update with no body |
| 400 Bad Request | Validation/malformed input |
| 401 Unauthorized | Missing/invalid authentication |
| 403 Forbidden | Authenticated but not allowed |
| 404 Not Found | Resource doesn't exist (or isn't yours — see Q139) |
| 409 Conflict | Duplicate / concurrency conflict |
| 422 Unprocessable Entity | Business-rule violation |
| 429 Too Many Requests | Rate limited |
| 500 Internal Server Error | Unhandled failure |

---

### Q117. `IActionResult` vs `ActionResult<T>` vs returning `T`

**Answer:**
- `IActionResult` — flexible on status codes, but Swagger can't infer the response type.
- `ActionResult<T>` — **best of both**: multiple status codes *and* a typed body for OpenAPI.
- `T` — simplest, always 200, no way to return 404.

```csharp
[HttpGet("{id:guid}")]
[ProducesResponseType(typeof(CandidateDto), StatusCodes.Status200OK)]
[ProducesResponseType(StatusCodes.Status404NotFound)]
public async Task<ActionResult<CandidateDto>> Get(Guid id, CancellationToken ct)
{
    var dto = await _service.GetAsync(id, ct);
    return dto is null ? NotFound() : Ok(dto);
}
```

---

### Q118. What makes an API RESTful?

**Answer:** REST constraints: **client–server**, **stateless** (no server session; the token carries identity), **cacheable**, **uniform interface** (resources identified by URIs, manipulated via standard verbs, self-descriptive messages, HATEOAS), and a **layered system**.

Practically for an interview: resource-oriented plural nouns (`/api/v1/candidates`), verbs for actions, correct status codes, no verbs in URLs (`/getCandidates` ❌), stateless auth, and consistent JSON with camelCase.

---

### Q119. How do you version an API?

**Answer:** Four common strategies — URL path is the most common and most cache/debug friendly.

```csharp
// 1. URL:      /api/v1/candidates          ✅ most used
// 2. Query:    /api/candidates?api-version=1.0
// 3. Header:   X-Api-Version: 1.0
// 4. Media:    Accept: application/json;v=1.0

builder.Services.AddApiVersioning(o =>
{
    o.DefaultApiVersion = new ApiVersion(1, 0);
    o.AssumeDefaultVersionWhenUnspecified = true;
    o.ReportApiVersions = true;
});
```

Version when you make a **breaking** change (removing/renaming a field, changing a type). Adding an optional field is not breaking.

---

### Q120. Why should you not return EF entities directly from a controller?

**Answer:**
1. **Over-exposure** — leaks internal columns (`PasswordHash`, `TenantId`, `IsDeleted`).
2. **Coupling** — a DB rename becomes a breaking API change.
3. **Serialization cycles** — navigation properties loop (`Job → Applications → Job`).
4. **Over-fetching** — you send the whole entity graph.
5. **Over-posting** — binding straight to an entity lets a client set fields you never intended.

Use **DTOs / request-response records** at the boundary and project with `.Select(...)`.

```csharp
public record CandidateDto(Guid Id, string FullName, string Email, string Status);

var dto = await _db.Candidates
    .Where(c => c.Id == id)
    .Select(c => new CandidateDto(c.Id, c.FullName, c.Email, c.Status.ToString()))
    .FirstOrDefaultAsync(ct);       // SELECT only 4 columns
```

---

### Q121. How do you map between entities and DTOs?

**Answer:** Either **manual mapping** (explicit, fastest, no magic) or **AutoMapper/Mapster** (less boilerplate, but hidden behaviour and runtime errors if a profile is wrong).

```csharp
// Manual (preferred for small projects and inside LINQ projections)
public static CandidateDto ToDto(this Candidate c) => new(c.Id, c.FullName, c.Email, c.Status.ToString());

// AutoMapper
public class CandidateProfile : Profile
{
    public CandidateProfile() => CreateMap<Candidate, CandidateDto>();
}
```

If asked which you prefer: "Manual for small/critical paths since it's explicit and works inside `IQueryable` projections; AutoMapper when there are dozens of near-identical mappings."

---

### Q122. How do you handle exceptions globally?

**Answer:** One exception-handling middleware that maps exception types to consistent **`ProblemDetails`** responses, logs the detail, and never leaks stack traces to clients.

```csharp
app.UseExceptionHandler(a => a.Run(async context =>
{
    var ex = context.Features.Get<IExceptionHandlerFeature>()?.Error;

    var (status, code, title) = ex switch
    {
        NotFoundException          => (404, "NOT_FOUND",     "Resource not found"),
        BusinessRuleException b    => (422, b.Code,          "Business rule violated"),
        ValidationException        => (400, "VALIDATION_ERROR", "Validation failed"),
        UnauthorizedAccessException=> (403, "FORBIDDEN",     "Access denied"),
        _                          => (500, "SERVER_ERROR",  "An unexpected error occurred")
    };

    logger.LogError(ex, "Unhandled {Code} on {Path}", code, context.Request.Path);

    context.Response.StatusCode = status;
    context.Response.ContentType = "application/problem+json";
    await context.Response.WriteAsJsonAsync(new ProblemDetails
    {
        Status = status, Title = title, Type = $"https://errors.myapi.com/{code}",
        Extensions = { ["code"] = code, ["traceId"] = context.TraceIdentifier }
    });
}));
```

.NET 8+ also offers `IExceptionHandler` + `AddProblemDetails()` for the same thing more cleanly.

---

### Q123. What kinds of filters exist in ASP.NET Core MVC?

**Answer, in execution order:**

1. **Authorization filters** — first; decide if the caller may proceed.
2. **Resource filters** — before model binding; good for caching/short-circuiting.
3. **Action filters** — around action execution; can inspect/modify arguments and result.
4. **Exception filters** — handle unhandled exceptions from actions.
5. **Result filters** — around result execution (formatting the response).

```csharp
public class AuditActionFilter : IAsyncActionFilter
{
    public async Task OnActionExecutionAsync(ActionExecutingContext ctx, ActionExecutionDelegate next)
    {
        var sw = Stopwatch.StartNew();
        var executed = await next();                 // action runs here
        Log($"{ctx.ActionDescriptor.DisplayName} took {sw.ElapsedMilliseconds}ms " +
            $"→ {executed.Result?.GetType().Name}");
    }
}
```

Apply globally (`options.Filters.Add<T>()`), per controller, or per action (`[ServiceFilter(typeof(T))]`).

---

### Q124. What is CORS and how do you configure it?

**Answer:** Browsers block cross-origin requests by the **same-origin policy**. CORS is the server telling the browser which origins may call it. For an Angular app on `localhost:4200` calling an API on `localhost:5001`, you must enable CORS or every request fails at the preflight (`OPTIONS`).

```csharp
builder.Services.AddCors(o => o.AddPolicy("Spa", p => p
    .WithOrigins("https://app.mycompany.com", "http://localhost:4200")
    .AllowAnyHeader()
    .AllowAnyMethod()
    .AllowCredentials()));      // required for cookies; cannot be combined with AllowAnyOrigin

app.UseCors("Spa");             // after UseRouting, before UseAuthorization
```

**Never** ship `AllowAnyOrigin()` on an authenticated API.

---

### Q125. What is Swagger / OpenAPI and why is it useful?

**Answer:** OpenAPI is a machine-readable description of your API; Swagger UI renders it as interactive docs where you can call endpoints. Benefits: living documentation, frontend client generation (`ng-openapi-gen`/NSwag for Angular), and contract-first collaboration.

```csharp
builder.Services.AddSwaggerGen(c =>
{
    c.SwaggerDoc("v1", new OpenApiInfo { Title = "PMS API", Version = "v1" });
    c.AddSecurityDefinition("Bearer", new OpenApiSecurityScheme
    {
        Type = SecuritySchemeType.Http, Scheme = "bearer", BearerFormat = "JWT"
    });
});
```

Usually enabled only in non-production environments.

---

### Q126. Should controller actions be async? Why?

**Answer:** Yes for anything doing I/O. An async action releases the thread while the database/HTTP call is in flight, so the same thread pool serves far more concurrent requests. Sync I/O under load causes **thread-pool starvation** — requests queue and latency explodes even though CPU is idle.

---

### Q127. What caching options does ASP.NET Core give you?

**Answer:**

| Type | What | Use |
|---|---|---|
| **Response caching** | `[ResponseCache]` / middleware, HTTP cache headers | Public, cacheable GETs |
| **In-memory** | `IMemoryCache` | Single-instance, fast, per-server |
| **Distributed** | `IDistributedCache` + **Redis** | Multi-instance/load-balanced apps |
| **Output caching** (.NET 7+) | Server-side full response cache | Replaces most response caching |

```csharp
public async Task<IReadOnlyList<CountryDto>> GetCountriesAsync()
    => await _cache.GetOrCreateAsync("countries", async e =>
    {
        e.AbsoluteExpirationRelativeToNow = TimeSpan.FromHours(6);
        return await _db.Countries.Select(c => new CountryDto(c.Id, c.Name)).ToListAsync();
    }) ?? [];
```

**Multi-tenant caution** (your projects): always include the tenant ID in the cache key — `$"tenant:{tenantId}:countries"` — otherwise one tenant sees another tenant's data.

---

### Q128. How do you rate limit an API?

**Answer:** .NET 7+ has built-in rate limiting middleware with fixed-window, sliding-window, token-bucket and concurrency limiters.

```csharp
builder.Services.AddRateLimiter(o =>
{
    o.AddFixedWindowLimiter("login", opt =>
    {
        opt.PermitLimit = 5;
        opt.Window = TimeSpan.FromMinutes(1);
        opt.QueueLimit = 0;
    });
    o.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
});
app.UseRateLimiter();

[EnableRateLimiting("login")]
[HttpPost("login")] public Task<IActionResult> Login(...) => ...;
```

Rate limiting login endpoints is a basic defence against brute-force/credential stuffing.

---

### Q129. What are health checks?

**Answer:** Endpoints that report whether the app and its dependencies are alive — consumed by load balancers, Kubernetes probes and IIS monitoring.

```csharp
builder.Services.AddHealthChecks()
    .AddNpgSql(conn, name: "postgres")
    .AddRedis(redisConn, name: "redis");

app.MapHealthChecks("/health/live");    // is the process up?
app.MapHealthChecks("/health/ready");   // are dependencies reachable?
```

---

### Q130. How do you run background/scheduled work?

**Answer:**
- **`IHostedService` / `BackgroundService`** — in-process long-running loops.
- **Hangfire / Quartz** — persistent, retryable, scheduled jobs with a dashboard (survives restarts).
- **Message queue + worker service** — for scale-out.

```csharp
public class ExpiredJobPostingCleaner(IServiceScopeFactory scopes, ILogger<ExpiredJobPostingCleaner> log)
    : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            using var scope = scopes.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
            await db.JobPostings.Where(j => j.ClosesAt < DateTime.UtcNow && j.IsOpen)
                                .ExecuteUpdateAsync(s => s.SetProperty(j => j.IsOpen, false), ct);
            await Task.Delay(TimeSpan.FromHours(1), ct);
        }
    }
}
```

---

### Q131. How do you handle file uploads?

**Answer:** Use `IFormFile` with `[FromForm]`, and **always validate**: size limit, allowed extension **and** content type, and a generated storage name (never trust the client filename — path traversal).

```csharp
[HttpPost("{id:guid}/cv")]
[RequestSizeLimit(5 * 1024 * 1024)]                     // 5 MB
public async Task<IActionResult> UploadCv(Guid id, IFormFile file, CancellationToken ct)
{
    if (file.Length == 0) return BadRequest("Empty file");

    var ext = Path.GetExtension(file.FileName).ToLowerInvariant();
    if (ext is not (".pdf" or ".docx")) return BadRequest("Only PDF/DOCX allowed");

    var storedName = $"{Guid.NewGuid()}{ext}";           // never use file.FileName
    await using var stream = System.IO.File.Create(Path.Combine(_uploadRoot, storedName));
    await file.CopyToAsync(stream, ct);

    return Ok(new { fileName = storedName });
}
```

---

### Q132. How would you design list endpoints with filtering, sorting and pagination?

**Answer:** Query-string parameters bound to a request object, always with a **max page size**, a whitelisted sort field (to prevent injection through dynamic ordering), and a response envelope containing pagination metadata.

```csharp
public record CandidateQuery(string? Search, string? Status, string Sort = "createdAt",
                             bool Desc = true, int Page = 1, int PageSize = 20);

[HttpGet]
public async Task<ActionResult<PagedResponse<CandidateDto>>> Get([FromQuery] CandidateQuery q,
                                                                 CancellationToken ct)
{
    var size = Math.Clamp(q.PageSize, 1, 100);            // hard cap

    var query = _db.Candidates.Where(c => !c.IsDeleted);
    if (!string.IsNullOrWhiteSpace(q.Search))
        query = query.Where(c => c.FullName.Contains(q.Search) || c.Email.Contains(q.Search));
    if (q.Status is not null)
        query = query.Where(c => c.Status == Enum.Parse<CandidateStatus>(q.Status));

    query = q.Sort switch                                  // whitelist, never string-concat SQL
    {
        "name"      => q.Desc ? query.OrderByDescending(c => c.FullName)  : query.OrderBy(c => c.FullName),
        _           => q.Desc ? query.OrderByDescending(c => c.CreatedAt) : query.OrderBy(c => c.CreatedAt)
    };

    var total = await query.CountAsync(ct);
    var items = await query.Skip((q.Page - 1) * size).Take(size)
                           .Select(c => new CandidateDto(c.Id, c.FullName, c.Email, c.Status.ToString()))
                           .ToListAsync(ct);

    return Ok(new PagedResponse<CandidateDto>(items, total, q.Page, size));
}
```

---

### Q133. Why `IHttpClientFactory` instead of `new HttpClient()`?

**Answer:** `new HttpClient()` per request exhausts sockets (each instance holds a connection in `TIME_WAIT`); a static `HttpClient` never picks up DNS changes. `IHttpClientFactory` pools and rotates handlers, supports named/typed clients and integrates with Polly for retry/circuit-breaker.

```csharp
builder.Services.AddHttpClient<IStripeClient, StripeClient>(c =>
{
    c.BaseAddress = new Uri("https://api.stripe.com/");
    c.Timeout = TimeSpan.FromSeconds(10);
})
.AddStandardResilienceHandler();       // retries + circuit breaker + timeout
```

---

### Q134. How do you behave differently per environment?

**Answer:** `IWebHostEnvironment` + environment-specific config files.

```csharp
if (app.Environment.IsDevelopment())
{
    app.UseDeveloperExceptionPage();        // full stack traces — dev only
    app.UseSwagger(); app.UseSwaggerUI();
}
else
{
    app.UseExceptionHandler("/error");      // generic error, nothing leaked
    app.UseHsts();
}
```

---

### Q135. How would you trace a single failing request in production?

**Answer (a story you can tell from your CV):**
1. Add a **correlation ID** middleware — read `X-Correlation-Id` or generate one, push it into the log scope, and return it in the response header.
2. Log **structured** properties: correlation ID, tenant ID, user ID, route, duration, status.
3. Ship logs to a searchable sink (Serilog → Seq/ELK/App Insights).
4. When a user reports an error, ask for the correlation ID from the error toast and query it → you get the whole request chain including the exception.

```csharp
app.Use(async (ctx, next) =>
{
    var cid = ctx.Request.Headers["X-Correlation-Id"].FirstOrDefault() ?? Guid.NewGuid().ToString();
    ctx.Response.Headers["X-Correlation-Id"] = cid;
    using (logger.BeginScope(new Dictionary<string, object> { ["CorrelationId"] = cid }))
        await next();
});
```

---

### Q136. How do you test an ASP.NET Core API?

**Answer:**
- **Unit tests** — services/handlers with mocked dependencies (xUnit + Moq/NSubstitute + FluentAssertions).
- **Integration tests** — the real pipeline via `WebApplicationFactory<Program>`, usually with an in-memory or Testcontainers database.

```csharp
public class CandidatesApiTests : IClassFixture<WebApplicationFactory<Program>>
{
    private readonly HttpClient _client;
    public CandidatesApiTests(WebApplicationFactory<Program> factory) => _client = factory.CreateClient();

    [Fact]
    public async Task Get_unknown_candidate_returns_404()
    {
        var res = await _client.GetAsync($"/api/v1/candidates/{Guid.NewGuid()}");
        res.StatusCode.Should().Be(HttpStatusCode.NotFound);
    }
}
```

AAA pattern: **Arrange, Act, Assert**.

---

### Q137. Authentication vs authorization in ASP.NET Core (short version)

**Answer:** **Authentication** = who are you (validate the JWT/cookie and build a `ClaimsPrincipal`). **Authorization** = what may you do (`[Authorize]`, roles, policies). `UseAuthentication()` must run before `UseAuthorization()`. Full detail in [07 — Auth & Security](07-auth-security.md).

---

### Q138. What is `ModelState` and when do you still check it manually?

**Answer:** `ModelState` holds binding + validation results. With `[ApiController]` a failed `ModelState` automatically returns a 400 `ValidationProblemDetails`, so you rarely check it. You still check manually when you add errors yourself, or when you want to customise the response.

```csharp
if (await _repo.EmailExistsAsync(req.Email, ct))
{
    ModelState.AddModelError(nameof(req.Email), "Email already registered.");
    return ValidationProblem(ModelState);        // 400 with a consistent shape
}
```

---

### Q139. In a multi-tenant API, should cross-tenant access return 403 or 404?

**Answer:** **404.** A 403 confirms the resource exists in another tenant, which leaks information (an enumeration oracle). Returning 404 makes "not yours" indistinguishable from "doesn't exist".

Implement it by filtering **every** query by tenant (EF Core global query filter), so a wrong-tenant ID naturally returns `null` → `NotFound()`. This is exactly what you did in the PMS multi-tenant SaaS and IELTS LMS — a strong thing to mention.

---

### Q140. Walk me through building a new endpoint end to end.

**Answer (use this as your storytelling template):**

1. **Contract first** — `POST /api/v1/job-postings/{id}/applications`, request/response DTOs, status codes (201, 400, 404, 409, 422).
2. **Request DTO + validator** — required fields, formats, size caps.
3. **Application layer** — a command/handler (`CreateApplicationCommand`) holding the use case; no HTTP types in it.
4. **Domain rules** — the job must be open, the candidate can't apply twice → throw a `BusinessRuleException` with a stable code.
5. **Persistence** — repository/`DbContext` inside a transaction; tenant ID applied automatically.
6. **Controller** — thin: bind → call handler → map result to `CreatedAtAction(...)`.
7. **Cross-cutting** — `[Authorize]` with the right policy, structured logging, global exception mapping.
8. **Docs & tests** — `[ProducesResponseType]` for Swagger, one unit test per rule, one integration test for the happy path.

```csharp
[HttpPost("{jobId:guid}/applications")]
[ProducesResponseType(typeof(ApplicationDto), 201)]
[ProducesResponseType(422)]
public async Task<ActionResult<ApplicationDto>> Apply(Guid jobId,
    CreateApplicationRequest req, CancellationToken ct)
{
    var dto = await _mediator.Send(new CreateApplicationCommand(jobId, req.CandidateId, req.CoverLetter), ct);
    return CreatedAtAction(nameof(GetApplication), new { jobId, id = dto.Id }, dto);
}
```

---

⬅️ Back: [02 — C# Language](02-csharp-language.md) | ➡️ Next: [04 — EF Core](04-entity-framework-core.md)
