# 02 — C# Language, Collections, LINQ & Async (Q46–Q95)

---

### Q46. Value types vs reference types

**Answer:** A **value type** variable holds the data itself; a **reference type** variable holds a reference (pointer) to data on the heap. Assigning a value type **copies the data**; assigning a reference type **copies the reference** (both names point to one object).

- Value types: `int`, `double`, `bool`, `char`, `decimal`, `struct`, `enum`, `DateTime`, `Guid`.
- Reference types: `class`, `string`, `object`, `array`, `delegate`, `interface`.

```csharp
struct P { public int X; }
class  C { public int X; }

var p1 = new P { X = 1 }; var p2 = p1; p2.X = 9;
Console.WriteLine(p1.X);   // 1 — copy

var c1 = new C { X = 1 }; var c2 = c1; c2.X = 9;
Console.WriteLine(c1.X);   // 9 — same object
```

---

### Q47. Stack vs heap

**Answer:** The **stack** is a fast LIFO region holding method frames, parameters and local value types; it unwinds automatically when a method returns. The **heap** holds reference-type objects and is cleaned by the **garbage collector**.

Nuance worth saying: "a value type lives on the stack" is only true for locals — a `struct` field inside a class lives on the heap with its owner.

---

### Q48. `const` vs `readonly` vs `static readonly`

**Answer:**

| | `const` | `readonly` |
|---|---|---|
| When set | Compile time | Runtime (declaration or constructor) |
| Allowed types | Primitives + `string` only | Any type |
| Implicitly static | Yes | No (use `static readonly`) |
| Cross-assembly | **Baked into callers** — changing it needs a recompile of consumers | Read at runtime, safe to change |

```csharp
public class Config
{
    public const int MaxRetries = 3;                          // compile-time literal
    public static readonly DateTime StartedAt = DateTime.UtcNow;  // runtime, once
    private readonly string _connectionString;                // per-instance, set in ctor
    public Config(string cs) => _connectionString = cs;
}
```

**Rule:** use `const` only for things that will never change (math constants); `static readonly` for everything else.

---

### Q49. `var` vs `dynamic` vs `object`

**Answer:**
- `var` — **compile-time** type inference. Still strongly typed; IntelliSense works; type can't change.
- `object` — the base type; you must cast to use members; casting errors are runtime.
- `dynamic` — type checks are **deferred to runtime** (DLR). No IntelliSense, errors blow up at runtime. Use only for COM/JSON dynamic scenarios.

```csharp
var    a = "hello";   a.Length;             // ✅ compile-time known as string
object b = "hello"; // b.Length;            // ❌ won't compile, needs cast
dynamic c = "hello";  c.Length;             // compiles; c.Lenght would crash at runtime
```

---

### Q50. Nullable value types and nullable reference types

**Answer:**
- `int?` (`Nullable<int>`) lets a **value type** hold `null`. Access with `.HasValue`/`.Value` or `??`.
- **Nullable reference types** (C# 8, enabled via `<Nullable>enable</Nullable>`) are a *compile-time* feature: `string` means "should never be null", `string?` means "may be null". The compiler warns when you might dereference null.

```csharp
int? age = null;
int actual = age ?? 0;                 // 0
if (age.HasValue) Console.WriteLine(age.Value);

string? name = null;
Console.WriteLine(name?.Length ?? 0);  // safe navigation
```

---

### Q51. Why is `string` immutable in .NET?

**Answer:** Every "modification" creates a **new** string; the original is untouched. Reasons: thread safety, safe use as dictionary keys/hash codes, and **string interning** (identical literals share one instance to save memory).

```csharp
string s = "hello";
s.ToUpper();                 // result discarded — original unchanged!
s = s.ToUpper();             // must reassign
Console.WriteLine(s);        // HELLO
```

---

### Q52. `string` vs `StringBuilder` — when to use which?

**Answer:** Because strings are immutable, concatenating in a loop allocates a new string every iteration → O(n²) garbage. `StringBuilder` keeps a mutable buffer → O(n).

```csharp
// ❌ 10,000 allocations
string s = "";
for (int i = 0; i < 10_000; i++) s += i;

// ✅ one growing buffer
var sb = new StringBuilder();
for (int i = 0; i < 10_000; i++) sb.Append(i);
string result = sb.ToString();
```

**Rule:** a handful of concatenations → `+` or interpolation is fine and more readable. Loops / unknown counts → `StringBuilder`.

---

### Q53. How do you compare and format strings correctly?

**Answer:**

```csharp
// Comparison
bool same    = string.Equals(a, b, StringComparison.OrdinalIgnoreCase); // ✅ explicit, fast
bool blank   = string.IsNullOrWhiteSpace(a);
int  ordered = string.Compare(a, b, StringComparison.Ordinal);

// Formatting
string msg = $"User {name} has {count:N0} items on {date:yyyy-MM-dd}";  // interpolation
string joined = string.Join(", ", new[] { "a", "b" });
```

**Rule:** use `Ordinal`/`OrdinalIgnoreCase` for IDs, keys, codes and API values; use culture-aware comparison only for user-facing sorting. Never use `a.ToLower() == b.ToLower()` — it allocates and is culture-buggy.

---

### Q54. `ref`, `out` and `in` parameters

**Answer:**
- `ref` — pass by reference; must be initialised before the call; callee may read and write.
- `out` — pass by reference; need not be initialised; callee **must** assign it.
- `in` — pass by reference but **read-only** (used to avoid copying large structs).

```csharp
void Double(ref int x) => x *= 2;
bool TryParseAge(string s, out int age) => int.TryParse(s, out age);

int n = 5; Double(ref n);                       // n = 10
if (TryParseAge("42", out var parsed)) { /* parsed = 42 */ }
```

---

### Q55. What is `params`?

**Answer:** Allows a variable number of arguments as the **last** parameter.

```csharp
public int Sum(params int[] numbers) => numbers.Sum();

Sum(1, 2, 3);           // 6
Sum();                  // 0
Sum(new[] { 4, 5 });    // 9
```

---

### Q56. Array vs `List<T>`

**Answer:** An array is **fixed-size**, contiguous, slightly faster, and its length is set at creation. `List<T>` wraps an array and grows automatically (doubling capacity), with `Add`/`Remove`/`Insert`.

```csharp
int[] arr = new int[3];      arr[0] = 1;    // fixed length 3
List<int> list = new();      list.Add(1);   // grows on demand
```

Use `List<T>` by default; use arrays for fixed-size buffers or hot performance paths.

---

### Q57. `IEnumerable` vs `ICollection` vs `IList` vs `IQueryable`

**Answer:**

| Interface | Gives you | Notes |
|---|---|---|
| `IEnumerable<T>` | Forward iteration only | Lazy; **LINQ to Objects** — filtering happens in memory |
| `ICollection<T>` | + `Count`, `Add`, `Remove`, `Contains` | |
| `IList<T>` | + index access, `Insert`, `RemoveAt` | |
| `IQueryable<T>` | Expression trees | **LINQ to Entities** — filtering is translated to SQL and runs in the DB |

**The interview point:**

```csharp
IEnumerable<User> a = db.Users.AsEnumerable().Where(u => u.IsActive);
// ❌ SELECT * FROM Users  → filters 1,000,000 rows in memory

IQueryable<User> b = db.Users.Where(u => u.IsActive);
// ✅ SELECT * FROM Users WHERE IsActive = 1 → filtered by SQL Server
```

Return `IEnumerable<T>`/`IReadOnlyList<T>` from repositories so callers can't accidentally keep composing DB queries — unless composition is the goal.

---

### Q58. `List` vs `Dictionary` vs `HashSet` — complexity and use

**Answer:**

| Type | Lookup | Insert | Use when |
|---|---|---|---|
| `List<T>` | O(n) by value, O(1) by index | O(1) amortised | Ordered sequence, duplicates allowed |
| `Dictionary<K,V>` | O(1) average | O(1) | Key → value lookup |
| `HashSet<T>` | O(1) | O(1) | Unique values, fast `Contains` |

```csharp
// ❌ O(n*m)
var missing = allIds.Where(id => !existingIds.Contains(id));       // existingIds is a List

// ✅ O(n)
var set = existingIds.ToHashSet();
var fast = allIds.Where(id => !set.Contains(id));
```

---

### Q59. What are `Queue<T>`, `Stack<T>`, `LinkedList<T>`?

**Answer:** `Queue<T>` = FIFO (`Enqueue`/`Dequeue`) — job/message processing. `Stack<T>` = LIFO (`Push`/`Pop`) — undo, DFS, expression parsing. `LinkedList<T>` = doubly-linked nodes, O(1) insert/remove at a known node but O(n) lookup and poor cache locality — rarely the right answer.

---

### Q60. What are generics and why do we use them?

**Answer:** Generics let you write type-parameterised code that is **type-safe** and **allocation-free** (no boxing) and avoids duplicating the same class for every type.

```csharp
public class Repository<T> where T : class
{
    private readonly List<T> _items = new();
    public void Add(T item) => _items.Add(item);
    public T? Get(int i) => i < _items.Count ? _items[i] : null;
}

var repo = new Repository<Candidate>();
repo.Add(new Candidate());
// repo.Add("string");   ❌ compile error — type safety
```

Before generics you used `ArrayList` with `object`: casts everywhere, boxing, runtime errors.

---

### Q61. What are generic constraints?

**Answer:** `where` clauses restrict what `T` can be, unlocking members on `T`.

```csharp
where T : class            // reference type
where T : struct           // value type
where T : new()            // has a public parameterless constructor
where T : BaseEntity       // derives from
where T : IEntity          // implements
where T : notnull
where T : unmanaged

public T Create<T>() where T : BaseEntity, new()
{
    var e = new T();
    e.CreatedAt = DateTime.UtcNow;   // allowed because of the BaseEntity constraint
    return e;
}
```

---

### Q62. What are covariance and contravariance?

**Answer:** Rules for using a more-derived (`out`, covariant) or less-derived (`in`, contravariant) type argument than declared.

```csharp
IEnumerable<string> strings = new List<string>();
IEnumerable<object> objects = strings;      // ✅ covariance (out T) — read-only

Action<object> printObj = o => Console.WriteLine(o);
Action<string> printStr = printObj;         // ✅ contravariance (in T) — write-only
```

Mnemonic: **out = producer = covariant**, **in = consumer = contravariant**. `List<T>` is invariant because it both reads and writes.

---

### Q63. What is a delegate?

**Answer:** A type-safe function pointer — a type that holds references to methods with a matching signature. It's the basis of events, callbacks and LINQ.

```csharp
public delegate decimal DiscountRule(decimal amount);

DiscountRule tenPercent = amt => amt * 0.9m;
DiscountRule flatFive   = amt => amt - 5;

decimal Apply(decimal amount, DiscountRule rule) => rule(amount);
Console.WriteLine(Apply(100, tenPercent));   // 90
```

**Multicast:** delegates can chain with `+=` and invoke all targets in order.

---

### Q64. `Func`, `Action`, `Predicate`

**Answer:** Built-in generic delegates so you rarely need to declare your own.

```csharp
Func<int, int, int> add   = (a, b) => a + b;   // last type param = return type
Action<string>      log   = m => Console.WriteLine(m);   // returns void
Predicate<int>      isEven = n => n % 2 == 0;            // returns bool (== Func<int,bool>)

Console.WriteLine(add(2, 3));    // 5
log("done");
```

---

### Q65. What is an event? How is it different from a delegate?

**Answer:** An `event` is a **restricted delegate**: outside code may only `+=`/`-=` handlers — it cannot invoke or overwrite the invocation list. That protects the publisher.

```csharp
public class OrderService
{
    public event EventHandler<Guid>? OrderPlaced;                 // publisher

    public void Place(Guid id)
    {
        // ... save order
        OrderPlaced?.Invoke(this, id);                            // raise safely
    }
}

var svc = new OrderService();
svc.OrderPlaced += (s, id) => Console.WriteLine($"Order {id} placed");   // subscriber
```

**Memory-leak trap:** a subscriber that never unsubscribes keeps the publisher alive — always `-=` in long-lived objects.

---

### Q66. What are `async` and `await`, and what actually happens?

**Answer:** `async`/`await` is **asynchronous, non-blocking** code. When you `await` an incomplete task, the method **returns to the caller** and the current thread is released back to the thread pool. When the I/O completes, the rest of the method resumes as a continuation.

The point in a web API: threads aren't parked waiting on the database or HTTP calls, so the server handles far more concurrent requests with the same thread pool.

```csharp
public async Task<IReadOnlyList<Candidate>> GetActiveAsync(CancellationToken ct)
{
    var list = await _db.Candidates.Where(c => c.IsActive).ToListAsync(ct);  // thread freed
    return list;
}
```

**Rules:** async all the way up; return `Task`/`Task<T>` (never `async void` except event handlers); name methods `...Async`; pass a `CancellationToken`.

---

### Q67. `Task` vs `Thread`

**Answer:** A `Thread` is an OS-level thread you create and manage — expensive (~1 MB stack). A `Task` is a **promise of future work**, scheduled on the shared **thread pool** by the TPL, supports continuations, cancellation, exceptions and results. In modern C# you use `Task`; you almost never `new Thread(...)`.

---

### Q68. Is `async` the same as multithreading? What is `Task.Run` for?

**Answer:** No. Async is about **not blocking** while waiting; it does **not** necessarily create a thread. True I/O-bound async (DB, HTTP, file) uses OS completion ports — **no thread is used while waiting**.

`Task.Run` moves **CPU-bound** work to a thread-pool thread. Never use it to "make" a DB call async — that just blocks a pool thread.

```csharp
var data = await _http.GetStringAsync(url);          // I/O-bound: no thread parked ✅
var hash = await Task.Run(() => ExpensiveCpuWork()); // CPU-bound: offload ✅
```

---

### Q69. What is `ConfigureAwait(false)`?

**Answer:** It tells the runtime "don't resume on the captured synchronization context". In classic ASP.NET/WinForms this avoided context-switch overhead and deadlocks. **ASP.NET Core has no synchronization context**, so it's unnecessary in app code — but it's still recommended in **library** code.

---

### Q70. Why is `async void` bad?

**Answer:** You can't `await` it, so the caller can't know when it finished, and any exception is thrown on the synchronization context and typically **crashes the process** instead of being catchable. The only legitimate use is an event handler.

```csharp
public async void DoWork() { throw new Exception("lost"); }    // ❌ unobservable crash
public async Task DoWorkAsync() { throw new Exception("ok"); } // ✅ caller can catch
```

---

### Q71. What is a `CancellationToken`?

**Answer:** A cooperative cancellation signal. ASP.NET Core gives you `HttpContext.RequestAborted` automatically — if the client disconnects, you stop doing pointless database work.

```csharp
[HttpGet]
public async Task<IActionResult> Search(string q, CancellationToken ct)
{
    var results = await _db.Candidates.Where(c => c.Name.Contains(q)).ToListAsync(ct);
    return Ok(results);
}
```

Pass `ct` down through **every** async call in the chain.

---

### Q72. `Task.WhenAll` vs `Task.WhenAny` vs sequential awaits

**Answer:** `WhenAll` runs independent tasks concurrently and completes when all finish. `WhenAny` completes when the first finishes (timeouts, races).

```csharp
// ❌ sequential: 300 ms total
var a = await GetJobsAsync();
var b = await GetCandidatesAsync();

// ✅ concurrent: ~150 ms
var jobsTask = GetJobsAsync();
var candTask = GetCandidatesAsync();
await Task.WhenAll(jobsTask, candTask);
var (jobs, candidates) = (jobsTask.Result, candTask.Result);
```

**Careful with EF Core:** a single `DbContext` is **not** thread-safe — don't run two queries on the same context concurrently; use separate scopes/contexts.

---

### Q73. What causes an async deadlock?

**Answer:** Blocking on async code (`.Result`, `.Wait()`, `GetAwaiter().GetResult()`) while the continuation needs the same, already-blocked, synchronization context. Classic in ASP.NET (Framework) and WPF.

```csharp
var data = GetDataAsync().Result;    // ❌ deadlock risk / thread starvation
var data = await GetDataAsync();     // ✅
```

Fix = "async all the way down".

---

### Q74. How do you make code thread-safe? What is `lock`?

**Answer:** `lock` gives mutual exclusion on a private reference object so only one thread runs the critical section.

```csharp
public class Counter
{
    private readonly object _gate = new();
    private int _count;
    public void Increment() { lock (_gate) { _count++; } }
}
```

Rules: lock on a **private readonly object** (never `this`, a `string`, or a `Type`), keep the section tiny, and **never `await` inside a `lock`** (use `SemaphoreSlim` for async). For simple counters, `Interlocked.Increment` is cheaper.

---

### Q75. What are concurrent collections?

**Answer:** Thread-safe collections in `System.Collections.Concurrent`: `ConcurrentDictionary<K,V>`, `ConcurrentQueue<T>`, `ConcurrentBag<T>`, `BlockingCollection<T>`. They avoid manual locking for the common cases.

```csharp
var cache = new ConcurrentDictionary<string, string>();
var value = cache.GetOrAdd("key", k => ExpensiveLoad(k));   // atomic
```

---

### Q76. Explain `try` / `catch` / `finally` and exception basics.

**Answer:** `try` wraps risky code, `catch` handles specific exception types (most specific first), `finally` always runs — even on exception or early `return` — and is used for cleanup.

```csharp
try
{
    var text = File.ReadAllText(path);
}
catch (FileNotFoundException ex)          // specific first
{
    _logger.LogWarning(ex, "Missing file {Path}", path);
}
catch (IOException ex)
{
    _logger.LogError(ex, "IO failure");
    throw;                                 // ✅ rethrow, preserves stack trace
}
finally
{
    // cleanup always runs
}
```

**`throw;` vs `throw ex;`** — `throw ex;` **resets the stack trace**; always use bare `throw;`.

---

### Q77. When should you create a custom exception? Best practices?

**Answer:** When callers need to handle *this* failure differently — e.g. domain rule violations that map to HTTP 409/422.

```csharp
public class BusinessRuleException : Exception
{
    public string Code { get; }
    public BusinessRuleException(string code, string message) : base(message) => Code = code;
}

// usage
if (job.Status != JobStatus.Open)
    throw new BusinessRuleException("JOB_CLOSED", "Cannot apply to a closed job posting.");
```

**Best practices:** don't use exceptions for normal control flow (use `TryParse`-style); never swallow (`catch { }`); catch only what you can handle; log with context; convert to a consistent API error response in one global exception handler (see [03](03-aspnet-core-webapi.md)).

---

### Q78. LINQ: deferred vs immediate execution

**Answer:** Most LINQ operators (`Where`, `Select`, `OrderBy`) are **deferred** — they build a query and execute only when enumerated. Terminal operators (`ToList`, `ToArray`, `Count`, `First`, `Sum`, `Any`) execute **immediately**.

```csharp
var query = numbers.Where(n => n > 2);   // nothing has run yet
numbers.Add(10);
var result = query.ToList();             // NOW it runs — and 10 is included!
```

**The bug this causes:** re-enumerating a deferred EF query hits the database again each time. Materialise once with `ToListAsync()`.

---

### Q79. LINQ query syntax vs method syntax

**Answer:** Two spellings of the same thing; the compiler converts query syntax into method calls. Method syntax is more common and covers every operator.

```csharp
// query syntax
var q = from c in candidates
        where c.IsActive
        orderby c.Name
        select new { c.Id, c.Name };

// method syntax (equivalent)
var m = candidates.Where(c => c.IsActive)
                  .OrderBy(c => c.Name)
                  .Select(c => new { c.Id, c.Name });
```

---

### Q80. `Select` vs `SelectMany`

**Answer:** `Select` maps 1→1 (projection). `SelectMany` flattens 1→many into one sequence.

```csharp
var names   = jobs.Select(j => j.Title);                    // IEnumerable<string>
var allApps = jobs.SelectMany(j => j.Applications);         // flattened applications
var pairs   = jobs.SelectMany(j => j.Applications,
                              (j, a) => new { j.Title, a.CandidateName });
```

---

### Q81. `First` vs `FirstOrDefault` vs `Single` vs `SingleOrDefault`

**Answer:**

| Method | 0 matches | 1 match | 2+ matches |
|---|---|---|---|
| `First` | throws | value | first |
| `FirstOrDefault` | `default` | value | first |
| `Single` | throws | value | **throws** |
| `SingleOrDefault` | `default` | value | **throws** |

Use `Single*` when the data model guarantees uniqueness — the throw is a useful data-integrity alarm. Use `First*` when you just want the top of an ordered set (and always pair it with `OrderBy`).

---

### Q82. `Any` vs `Count` vs `All` — and a performance trap

**Answer:** `Any()` stops at the first match; `Count() > 0` walks the entire sequence (and in SQL becomes a `COUNT(*)`).

```csharp
if (list.Count() > 0) { }                  // ❌ slower
if (list.Any()) { }                        // ✅
bool allActive = list.All(x => x.IsActive);
bool exists = await db.Users.AnyAsync(u => u.Email == email);  // → SELECT EXISTS/TOP 1
```

---

### Q83. `GroupBy` and `Join` in LINQ

**Answer:**

```csharp
// GroupBy → key + items
var byStatus = applications
    .GroupBy(a => a.Status)
    .Select(g => new { Status = g.Key, Count = g.Count() });

// Inner join
var joined = from a in applications
             join c in candidates on a.CandidateId equals c.Id
             select new { c.Name, a.Status };

// Left join
var left = from j in jobs
           join a in applications on j.Id equals a.JobId into ga
           from a in ga.DefaultIfEmpty()
           select new { j.Title, Applicant = a?.CandidateName ?? "(none)" };
```

---

### Q84. How do you page results with LINQ?

**Answer:** `Skip`/`Take` **after** an explicit `OrderBy` — without ordering the database may return rows in any order and pages will repeat/skip rows.

```csharp
public async Task<PagedResult<Candidate>> GetPageAsync(int page, int size)
{
    var query = _db.Candidates.Where(c => !c.IsDeleted).OrderBy(c => c.CreatedAt);
    var total = await query.CountAsync();
    var items = await query.Skip((page - 1) * size).Take(size).ToListAsync();
    return new PagedResult<Candidate>(items, total, page, size);
}
```

---

### Q85. What does `Aggregate` do?

**Answer:** Folds a sequence into a single value with an accumulator. `Sum`, `Min`, `Max`, `Average` and `Count` are specialised aggregates.

```csharp
var total   = orders.Sum(o => o.Amount);
var product = new[] { 1, 2, 3, 4 }.Aggregate((acc, n) => acc * n);       // 24
var csv     = names.Aggregate("", (acc, n) => acc.Length == 0 ? n : acc + ", " + n);
```

(For strings, prefer `string.Join` — clearer and faster.)

---

### Q86. What is `yield return`?

**Answer:** It builds a **lazy iterator** — values are produced one at a time as the consumer enumerates, without materialising a whole collection in memory. The compiler generates a state machine.

```csharp
public IEnumerable<int> ReadLargeFileLineNumbers(string path)
{
    int i = 0;
    foreach (var line in File.ReadLines(path))     // streaming
    {
        if (!string.IsNullOrWhiteSpace(line))
            yield return ++i;                      // returns one item, keeps position
    }
}
```

`yield break` ends the sequence early.

---

### Q87. What are extension methods?

**Answer:** Static methods that appear as instance methods on an existing type, without modifying or inheriting it. Declared in a `static` class with `this` on the first parameter. LINQ is entirely extension methods on `IEnumerable<T>`.

```csharp
public static class QueryableExtensions
{
    public static IQueryable<T> ForTenant<T>(this IQueryable<T> q, Guid tenantId)
        where T : ITenantEntity
        => q.Where(e => e.TenantId == tenantId);
}

var jobs = _db.Jobs.ForTenant(currentTenantId).ToList();   // reads naturally
```

---

### Q88. What are tuples and deconstruction?

**Answer:** `ValueTuple` lets a method return multiple values without a DTO. Best for private/internal helpers; for public APIs prefer a `record`.

```csharp
public (bool Success, string? Error) Validate(string email)
    => email.Contains('@') ? (true, null) : (false, "Invalid email");

var (ok, error) = Validate("x");        // deconstruction
if (!ok) Console.WriteLine(error);
```

---

### Q89. What is pattern matching / switch expressions?

**Answer:** Modern C# lets you test shape and value concisely.

```csharp
// type + property patterns
string Describe(object o) => o switch
{
    null                          => "nothing",
    int n when n < 0              => "negative number",
    int n                         => $"number {n}",
    string { Length: 0 }          => "empty string",
    Candidate { IsActive: true } c => $"active candidate {c.Name}",
    _                             => "unknown"
};

// relational + logical patterns
string Band(int score) => score switch
{
    >= 8            => "Excellent",
    >= 6 and < 8    => "Good",
    _               => "Needs work"
};
```

---

### Q90. Explain `?.`, `??`, `??=` and `!`

**Answer:**

```csharp
int? len   = name?.Length;             // null-conditional: null instead of NullReferenceException
string s   = name ?? "unknown";        // null-coalescing: fallback
name     ??= "unknown";                // null-coalescing assignment
int forced = name!.Length;             // null-forgiving: "trust me, compiler" (use sparingly)

candidate?.Address?.City?.Trim();      // chains safely
```

---

### Q91. `is` vs `as` vs `typeof` vs `GetType()`

**Answer:**

```csharp
if (obj is Candidate c) { }        // type test + cast in one, no exception
var maybe = obj as Candidate;      // null if wrong type (reference types only)
Type t1 = typeof(Candidate);       // compile-time type
Type t2 = obj.GetType();           // runtime type of the instance
bool exact = obj.GetType() == typeof(Candidate);   // exact match, ignores inheritance
```

---

### Q92. What is reflection and when is it used? What are attributes?

**Answer:** **Reflection** inspects types/members at runtime and can invoke them dynamically. It powers DI containers, serializers, ORMs, validation and test runners — but it's slow, so avoid it in hot paths.

**Attributes** are declarative metadata read via reflection.

```csharp
public class CreateCandidateRequest
{
    [Required, EmailAddress]              // read by the model validator via reflection
    public string Email { get; set; } = "";
}

// reflection example
var props = typeof(CreateCandidateRequest).GetProperties().Select(p => p.Name);
```

---

### Q93. What modern C# features do you use? (C# 9–12)

**Answer:**

```csharp
// file-scoped namespace (C# 10)
namespace Pms.Application.Candidates;

// global usings (C# 10) in GlobalUsings.cs
global using System.Linq;

// records + init (C# 9)
public record CandidateDto(Guid Id, string Name);

// top-level statements (C# 9) — Program.cs with no Main boilerplate
var builder = WebApplication.CreateBuilder(args);

// primary constructors (C# 12)
public class CandidateService(ICandidateRepository repo, ILogger<CandidateService> log)
{
    public Task<Candidate?> GetAsync(Guid id) => repo.GetByIdAsync(id);
}

// collection expressions (C# 12)
int[] nums = [1, 2, 3];

// required members (C# 11)
public class Config { public required string ConnectionString { get; init; } }

// raw string literals (C# 11)
var json = """{ "name": "Jawad" }""";
```

---

### Q94. What causes memory leaks in C# if there's a garbage collector?

**Answer:** The GC only frees **unreachable** objects. Leaks happen when something keeps a reference alive:
1. **Event handlers never unsubscribed** (publisher holds subscriber).
2. **Static collections/caches** that grow forever.
3. **Undisposed `IDisposable`** holding unmanaged handles.
4. **Captured variables in long-lived closures / timers.**
5. Registering a **scoped** service into a **singleton** (captive dependency).

Fixes: `-=` handlers, bound caches (`MemoryCache` with size/expiry), `using`, correct DI lifetimes.

---

### Q95. Name common C# performance mistakes a junior should avoid.

**Answer:**

| Mistake | Fix |
|---|---|
| String concatenation in loops | `StringBuilder` |
| `Count() > 0` / `ToList().Count` | `Any()` / `Count` property |
| Calling `.Result` / `.Wait()` | `await` |
| `List.Contains` inside a loop | `HashSet<T>` |
| Loading whole entities to read one column | `.Select(x => x.Name)` |
| N+1 queries in EF | `Include` or a projection |
| Boxing via `ArrayList`/`object` | Generics |
| Re-enumerating a LINQ query | Materialise once with `ToList()` |
| Creating `HttpClient` per request | `IHttpClientFactory` |
| Regex compiled on every call | `static readonly Regex` or `[GeneratedRegex]` |

---

⬅️ Back: [01 — OOP](01-csharp-oop.md) | ➡️ Next: [03 — ASP.NET Core Web API](03-aspnet-core-webapi.md)
