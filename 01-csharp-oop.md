# 01 — Object-Oriented Programming in C# (Q1–Q45)

> This is the **most asked** section in junior .NET interviews. Every concept below has appeared in real interviews. Learn the definition *and* the tiny code example — interviewers love asking "can you show me?"

---

### Q1. What is Object-Oriented Programming (OOP)?

**Answer:** OOP is a way of designing software around **objects** — bundles of *data* (fields/properties) and *behavior* (methods) — instead of around loose functions. It exists to manage complexity: real systems are easier to model, extend and test when related data and logic live together.

The **four pillars** are:

| Pillar | One-line meaning |
|---|---|
| **Encapsulation** | Hide internal state, expose a controlled surface. |
| **Abstraction** | Show *what* something does, hide *how*. |
| **Inheritance** | A type reuses/extends another type ("is-a"). |
| **Polymorphism** | One interface, many behaviours — the right method is chosen at runtime. |

```csharp
public class BankAccount            // object = data + behaviour
{
    private decimal _balance;       // encapsulated state

    public void Deposit(decimal amount)
    {
        if (amount <= 0) throw new ArgumentException("Amount must be positive");
        _balance += amount;
    }

    public decimal GetBalance() => _balance;
}
```

**Interview tip:** always finish with a project sentence — "In my PMS hiring module, each `JobPosting` object owned its own status transitions instead of scattering `if` statements across services."

---

### Q2. What is a class and what is an object?

**Answer:** A **class** is the blueprint/template — it defines what data and behaviour a thing has. An **object** (instance) is a concrete thing created from that blueprint, living in memory with its own values.

```csharp
public class Candidate               // class = blueprint
{
    public string Name { get; set; }
    public string Email { get; set; }
}

Candidate c1 = new Candidate { Name = "Ali",  Email = "ali@x.com" };   // object 1
Candidate c2 = new Candidate { Name = "Sara", Email = "sara@x.com" };  // object 2
```

One class → many objects. The class itself uses no memory for instance data; each object does.

---

### Q3. What is encapsulation? Why does it matter?

**Answer:** Encapsulation = keeping fields **private** and exposing them only through methods/properties, so the object controls its own state and can enforce rules. It prevents outside code from putting the object into an invalid state.

```csharp
public class Employee
{
    private decimal _salary;                       // nobody can touch this directly

    public decimal Salary
    {
        get => _salary;
        set
        {
            if (value < 0) throw new ArgumentException("Salary cannot be negative");
            _salary = value;                        // rule enforced in ONE place
        }
    }
}
```

**Why it matters:** if `_salary` were public, every caller could set `-5000` and you'd have to hunt bugs across the whole codebase. With encapsulation the rule lives in exactly one place.

---

### Q4. What is abstraction? How is it different from encapsulation?

**Answer:**
- **Abstraction** = hiding *complexity* — you expose a simple concept (`SendEmail`) and hide the messy implementation (SMTP, retries, templates). Achieved with **abstract classes** and **interfaces**.
- **Encapsulation** = hiding *data* — you protect internal state with access modifiers.

Abstraction is a **design-level** idea (what the caller sees); encapsulation is an **implementation-level** idea (how state is protected).

```csharp
public interface INotificationService          // abstraction: WHAT
{
    Task SendAsync(string to, string message);
}

public class SmtpNotificationService : INotificationService   // implementation: HOW
{
    private readonly SmtpClient _client;       // encapsulated detail
    public Task SendAsync(string to, string message) => _client.SendMailAsync(/*...*/);
}
```

The controller only knows `INotificationService`. Swap SMTP for SendGrid tomorrow — no controller changes.

---

### Q5. What is inheritance?

**Answer:** Inheritance lets a **derived class** reuse and extend a **base class**. It models an "is-a" relationship. C# supports **single** class inheritance (one base class) but **multiple** interface implementation.

```csharp
public class Person
{
    public string Name { get; set; }
    public void Introduce() => Console.WriteLine($"Hi, I'm {Name}");
}

public class Employee : Person          // Employee IS-A Person
{
    public string EmployeeCode { get; set; }
}

var e = new Employee { Name = "Jawad", EmployeeCode = "EMP-01" };
e.Introduce();   // inherited from Person
```

**Careful:** only inherit when it's truly "is-a". If it's "has-a", use **composition** (see Q30).

---

### Q6. What is polymorphism? What are its types?

**Answer:** Polymorphism = "many forms" — the same call behaves differently depending on the actual object type.

Two types:

1. **Compile-time (static) polymorphism** — method **overloading** and operator overloading. Resolved by the compiler.
2. **Run-time (dynamic) polymorphism** — method **overriding** via `virtual`/`override` or interfaces. Resolved at runtime by the actual object type.

```csharp
public abstract class Shape { public abstract double Area(); }

public class Circle : Shape
{
    public double R { get; set; }
    public override double Area() => Math.PI * R * R;
}

public class Rectangle : Shape
{
    public double W { get; set; }
    public double H { get; set; }
    public override double Area() => W * H;
}

List<Shape> shapes = [ new Circle { R = 2 }, new Rectangle { W = 3, H = 4 } ];
foreach (var s in shapes)
    Console.WriteLine(s.Area());   // same call → different behaviour (runtime polymorphism)
```

---

### Q7. Abstract class vs Interface — the classic question

**Answer:**

| | Abstract class | Interface |
|---|---|---|
| Purpose | Share **common base implementation** ("is-a") | Define a **contract/capability** ("can-do") |
| Fields / state | ✅ can have fields, constructors | ❌ no instance fields |
| Method bodies | ✅ can have full implementations | ✅ default implementations allowed since C# 8, but no state |
| Access modifiers | ✅ public/protected/private | Members public by default |
| Multiple inheritance | ❌ only one base class | ✅ a class can implement many |
| Constructor | ✅ | ❌ |

```csharp
public abstract class EmployeeBase          // shared state + behaviour
{
    protected EmployeeBase(string name) => Name = name;
    public string Name { get; }
    public abstract decimal CalculateSalary();       // must implement
    public void PrintBadge() => Console.WriteLine($"BADGE: {Name}");  // shared code
}

public interface IArchivable                 // capability, unrelated to hierarchy
{
    void Archive();
}

public class Contractor : EmployeeBase, IArchivable
{
    public Contractor(string name) : base(name) { }
    public decimal HourlyRate { get; set; }
    public int Hours { get; set; }
    public override decimal CalculateSalary() => HourlyRate * Hours;
    public void Archive() { /* ... */ }
}
```

**Rule of thumb:** interface when unrelated types share a capability; abstract class when related types share code.

---

### Q8. When would you choose an interface over an abstract class in a real project?

**Answer:** Almost always start with an **interface** for services, because:
- it's needed for **dependency injection** and **unit test mocking**,
- a class can implement several,
- it doesn't force a hierarchy.

Use an abstract class when several implementations genuinely share **code and state** — e.g. a base `Repository<T>` with a `DbContext` field and shared `GetByIdAsync`.

```csharp
public interface IRepository<T> { Task<T?> GetByIdAsync(Guid id); }

public abstract class EfRepository<T> : IRepository<T> where T : class
{
    protected readonly AppDbContext Db;                  // shared state
    protected EfRepository(AppDbContext db) => Db = db;
    public virtual Task<T?> GetByIdAsync(Guid id) => Db.Set<T>().FindAsync(id).AsTask();
}
```

---

### Q9. What is an abstract method? Can an abstract class have a constructor?

**Answer:** An **abstract method** has no body and *must* be overridden by a non-abstract derived class. A class containing an abstract member must itself be `abstract` and **cannot be instantiated**.

Yes — abstract classes **can** have constructors. They can't be called with `new`, but derived constructors call them via `base(...)` to initialise shared state.

```csharp
public abstract class Report
{
    protected Report(string title) => Title = title;   // constructor is allowed
    public string Title { get; }
    public abstract string Render();                   // no body
}
```

---

### Q10. What is a sealed class / sealed method?

**Answer:** `sealed` blocks further inheritance. On a class, nobody can derive from it. On an overridden method, it stops further overriding down the chain.

```csharp
public sealed class TaxCalculator { }             // cannot be inherited

public class Base { public virtual void Run() { } }
public class Middle : Base { public sealed override void Run() { } }  // Leaf can't override Run
public class Leaf : Middle { }
```

**Why:** protect invariants, prevent misuse, and give the JIT a small optimisation opportunity (no virtual dispatch needed).

---

### Q11. What is a static class and a static member?

**Answer:** A `static` member belongs to the **type**, not to an instance — one copy shared by everything. A `static class` cannot be instantiated or inherited and can only hold static members; it's used for stateless helpers and extension methods.

```csharp
public static class StringExtensions
{
    public static bool IsNullOrBlank(this string? s) => string.IsNullOrWhiteSpace(s);
}

public class Counter
{
    public static int TotalCreated;      // shared across ALL instances
    public Counter() => TotalCreated++;
}
```

**Warning:** static mutable state is dangerous in web apps — the value is shared across all concurrent requests. Prefer DI-registered services.

---

### Q12. What is a constructor? What types exist in C#?

**Answer:** A constructor is a special method that runs when an object is created, used to put it in a valid initial state.

- **Default (parameterless)** — provided automatically if you declare none.
- **Parameterised** — enforce required data.
- **Copy constructor** — build from another instance (manual in C#).
- **Static constructor** — runs once per type, before first use; no access modifier, no parameters.
- **Private constructor** — prevents instantiation (used by singletons/factories).

```csharp
public class Invoice
{
    public string Number { get; }
    public decimal Amount { get; }

    public Invoice(string number, decimal amount)   // parameterised
    {
        Number = number;
        Amount = amount;
    }

    public Invoice(Invoice other) : this(other.Number, other.Amount) { }  // copy

    static Invoice() { /* runs once, e.g. load config */ }                 // static ctor
}
```

---

### Q13. Method overloading vs method overriding

**Answer:**

| | Overloading | Overriding |
|---|---|---|
| Meaning | Same method name, **different parameters** | Derived class **replaces** base implementation |
| Where | Same class (or derived) | Base ↔ derived, needs `virtual`/`abstract` + `override` |
| Resolved | Compile time | Run time |
| Return type | Can differ, but signature must differ by params | Must match base |

```csharp
public class Calculator                     // OVERLOADING
{
    public int Add(int a, int b) => a + b;
    public double Add(double a, double b) => a + b;
    public int Add(int a, int b, int c) => a + b + c;
}

public class Animal  { public virtual string Speak() => "..."; }   // OVERRIDING
public class Dog : Animal { public override string Speak() => "Woof"; }
```

**Trap:** changing only the return type is **not** overloading — it won't compile.

---

### Q14. Can you overload a method by changing only the return type?

**Answer:** No. Overload resolution uses the **signature** = method name + parameter types/count/modifiers. Return type is not part of it, so the compiler can't tell the two apart.

```csharp
public int GetValue() => 1;
public string GetValue() => "1";   // ❌ CS0111: member already defined
```

You *can* differ by `ref`/`out`/`in` modifiers, because those are part of the signature.

---

### Q15. What is method hiding (`new` keyword)?

**Answer:** `new` hides a base member instead of overriding it. The method called then depends on the **compile-time (reference) type**, not the runtime type — which is why it's usually a bug magnet.

```csharp
public class Base    { public virtual void Show() => Console.WriteLine("Base"); }
public class Hider   : Base { public new void Show()      => Console.WriteLine("Hider"); }
public class Rider   : Base { public override void Show() => Console.WriteLine("Rider"); }

Base a = new Hider(); a.Show();   // "Base"  ← hiding, resolved by reference type
Base b = new Rider(); b.Show();   // "Rider" ← overriding, resolved by object type
```

**Say this in an interview:** "Hiding breaks polymorphism, so I only use it in rare interop cases; `override` is the correct tool."

---

### Q16. What is `base` keyword used for?

**Answer:** `base` accesses the base class's members from a derived class — most often to call a base constructor or to extend (not replace) a base implementation.

```csharp
public class AuditableEntity
{
    protected AuditableEntity(Guid tenantId) => TenantId = tenantId;
    public Guid TenantId { get; }
    public virtual string Describe() => $"Tenant {TenantId}";
}

public class JobPosting : AuditableEntity
{
    public JobPosting(Guid tenantId, string title) : base(tenantId) => Title = title;
    public string Title { get; }
    public override string Describe() => base.Describe() + $" | Job: {Title}";  // extend
}
```

---

### Q17. What is `this` keyword?

**Answer:** `this` refers to the current instance. Uses:
1. Disambiguate a field from a parameter with the same name.
2. Chain constructors (`: this(...)`).
3. Pass the current object to another method.
4. Declare extension methods (`this` on the first parameter of a static method).

```csharp
public class User
{
    private readonly string name;
    public User(string name) => this.name = name;      // 1
    public User() : this("Anonymous") { }              // 2
}
```

---

### Q18. What are access modifiers in C#?

**Answer:**

| Modifier | Visible to |
|---|---|
| `public` | Everyone |
| `private` | Only inside the same class (default for class members) |
| `protected` | The class + derived classes |
| `internal` | The same assembly/project (default for top-level types) |
| `protected internal` | Same assembly **OR** derived class in another assembly |
| `private protected` | Derived classes **within the same assembly** only |
| `file` (C# 11) | Only within the same source file |

```csharp
public class Account
{
    private decimal _balance;             // hidden
    protected int TenantId;               // derived classes only
    internal string InternalCode = "X";   // this project only
    public string Number { get; set; } = "";
}
```

---

### Q19. What is the default access modifier in C#?

**Answer:**
- Class **members** (fields, methods, properties): `private`.
- Top-level **types** (class, interface, enum, struct): `internal`.
- **Interface members**: `public` (and you cannot mark them `private` unless they have a body, C# 8+).

---

### Q20. Explain `virtual`, `override`, `abstract` and `new` together.

**Answer:**

| Keyword | Meaning |
|---|---|
| `virtual` | Base provides a default implementation that *may* be replaced. |
| `abstract` | Base provides **no** implementation; derived **must** provide one. |
| `override` | Derived replaces a `virtual`/`abstract` member — true polymorphism. |
| `new` | Derived **hides** the base member — no polymorphism. |

```csharp
public abstract class Payment
{
    public abstract decimal Fee();                      // must override
    public virtual string Label() => "Payment";         // may override
}

public class CardPayment : Payment
{
    public override decimal Fee() => 2.5m;
    public override string Label() => "Card";
}
```

---

### Q21. Does C# support multiple inheritance? How do you work around it?

**Answer:** Not for **classes** (to avoid the "diamond problem" of ambiguous members). C# supports **multiple interface implementation**, and since C# 8 interfaces can even carry default method bodies.

Workarounds:
1. Implement multiple interfaces.
2. Use **composition** — hold references to helper objects and delegate.

```csharp
public interface IReadable { string Read(); }
public interface IWritable { void Write(string s); }

public class FileStore : IReadable, IWritable     // multiple interfaces = fine
{
    public string Read() => "...";
    public void Write(string s) { }
}
```

---

### Q22. What is the diamond problem?

**Answer:** If class D inherits from B and C, which both inherit from A and both override `M()`, the compiler cannot decide which `M()` D gets. C# avoids it by banning multiple class inheritance. With C# 8 default interface methods a similar ambiguity can occur — the compiler then **forces you** to implement the member explicitly to resolve it.

---

### Q23. What is an interface with default implementation (C# 8+)?

**Answer:** Interfaces can now supply a method body. It lets you add a member to a published interface without breaking existing implementers. It still holds **no state**.

```csharp
public interface ILogger
{
    void Log(string level, string message);
    void LogInfo(string message) => Log("INFO", message);   // default implementation
}

public class ConsoleLogger : ILogger
{
    public void Log(string level, string message) => Console.WriteLine($"[{level}] {message}");
    // LogInfo inherited for free
}
```

**Note:** default members are callable only through the interface reference, not through the class reference.

---

### Q24. What is explicit interface implementation and why use it?

**Answer:** Implementing a member with the interface name prefix. The member is then accessible **only** through the interface reference. Used to resolve name collisions between two interfaces, or to keep a member off the public class surface.

```csharp
public interface IFileExporter { void Export(); }
public interface IPdfExporter  { void Export(); }

public class ReportExporter : IFileExporter, IPdfExporter
{
    void IFileExporter.Export() => Console.WriteLine("File");
    void IPdfExporter.Export()  => Console.WriteLine("PDF");
}

IPdfExporter x = new ReportExporter();
x.Export();                      // "PDF"
// new ReportExporter().Export(); // ❌ not visible on the class
```

---

### Q25. What are properties? Difference between a field and a property.

**Answer:** A **field** is a variable that stores data. A **property** is a pair of accessors (`get`/`set`) that look like a field but are really methods — so they can validate, compute, log, or be made read-only. Public fields break encapsulation; properties preserve it and are required for data binding, serialization and EF Core mapping.

```csharp
public class Product
{
    private decimal _price;                     // field

    public decimal Price                        // full property with validation
    {
        get => _price;
        set => _price = value >= 0 ? value : throw new ArgumentException();
    }

    public string Name { get; set; } = "";      // auto-property
    public string Slug => Name.ToLower().Replace(' ', '-');   // computed, read-only
    public DateTime CreatedAt { get; init; }    // set only during initialization (C# 9)
}
```

---

### Q26. What is an auto-implemented property? Can you make it read-only?

**Answer:** `public string Name { get; set; }` — the compiler generates the hidden backing field. Read-only variants:

```csharp
public string Id { get; }              // set only in constructor
public string Code { get; private set; } // settable only inside the class
public string Key { get; init; }        // settable only in an object initializer (C# 9)
```

---

### Q27. What is an indexer?

**Answer:** A property that lets an object be indexed like an array, using `this[...]`.

```csharp
public class Settings
{
    private readonly Dictionary<string, string> _values = new();
    public string this[string key]
    {
        get => _values.TryGetValue(key, out var v) ? v : "";
        set => _values[key] = value;
    }
}

var s = new Settings();
s["theme"] = "dark";
Console.WriteLine(s["theme"]);
```

---

### Q28. What is a struct? Class vs struct.

**Answer:** A `struct` is a **value type**; a `class` is a **reference type**.

| | class | struct |
|---|---|---|
| Type | Reference (heap; variable holds a pointer) | Value (usually stack/inline; variable holds the data) |
| Assignment | Copies the reference | Copies the whole value |
| Inheritance | Yes | No (can implement interfaces) |
| Nullable by default | Yes | No (needs `?`) |
| Default value | `null` | All fields zeroed |

```csharp
public struct Point { public int X, Y; }

var p1 = new Point { X = 1, Y = 2 };
var p2 = p1;      // full COPY
p2.X = 99;
Console.WriteLine(p1.X);   // 1 — p1 unaffected
```

**Use a struct when:** the type is small (≈16 bytes), immutable, and represents a single value (money, coordinates). Otherwise use a class.

---

### Q29. What is a record (C# 9)?

**Answer:** A reference type designed for **immutable data** with **value-based equality** and compiler-generated `ToString`, `Equals`, `GetHashCode`, deconstruction, and `with` expressions. Perfect for DTOs, CQRS commands/queries and value objects.

```csharp
public record CandidateDto(Guid Id, string Name, string Email);

var a = new CandidateDto(id, "Ali", "ali@x.com");
var b = new CandidateDto(id, "Ali", "ali@x.com");
Console.WriteLine(a == b);            // True — value equality (a class would print False)

var updated = a with { Email = "new@x.com" };   // non-destructive copy
```

`record struct` exists too (value type with value semantics + record features).

---

### Q30. What is composition? Composition vs inheritance.

**Answer:** Composition = building a class from other objects it *has* ("has-a") and delegating work to them, instead of inheriting ("is-a").

```csharp
// Inheritance (rigid): Car : Engine  ← wrong, a car IS NOT an engine
public class Engine { public void Start() { } }

public class Car                       // Composition (flexible): a car HAS an engine
{
    private readonly Engine _engine = new();
    public void Start() => _engine.Start();
}
```

**"Favour composition over inheritance"** because inheritance couples you to the base class forever — a base change ripples into every subclass, and you only get one base class. Composition can be swapped at runtime (that's what DI does).

---

### Q31. What is an "is-a" vs "has-a" relationship?

**Answer:**
- **is-a** → inheritance. `Manager` **is a** `Employee`.
- **has-a** → composition/aggregation. `Order` **has** `OrderLines`; `Car` **has an** `Engine`.

Ask the question out loud before adding `:` in a class declaration. If "is-a" sounds wrong, use a field.

---

### Q32. What is an object's lifetime — how is memory managed in C#?

**Answer:** Reference-type objects are allocated on the **managed heap**. The **Garbage Collector (GC)** automatically reclaims objects no longer reachable from any root (stack variable, static field, GC handle). It uses **generations** (Gen 0/1/2) — most objects die young in Gen 0, which makes collection cheap. Large objects (>85 KB) go on the **Large Object Heap**.

You never call `delete`. For **unmanaged** resources (files, DB connections, sockets), implement `IDisposable` and use `using`.

---

### Q33. What is `IDisposable` and the `using` statement?

**Answer:** `IDisposable` gives an object a deterministic cleanup hook, `Dispose()`, for unmanaged resources. `using` guarantees `Dispose()` is called even if an exception is thrown (it compiles to `try/finally`).

```csharp
public class FileExporter : IDisposable
{
    private readonly StreamWriter _writer = new("out.csv");
    public void Write(string line) => _writer.WriteLine(line);
    public void Dispose() => _writer.Dispose();
}

using var exporter = new FileExporter();   // C# 8 "using declaration"
exporter.Write("hello");
// Dispose() called automatically at end of scope
```

Async variant: `IAsyncDisposable` + `await using`.

---

### Q34. What is a destructor / finalizer? Should you write one?

**Answer:** `~ClassName()` is a finalizer the GC may call before reclaiming an object. You should **almost never write one** — it delays collection (object survives an extra GC generation) and its timing is non-deterministic. Use `IDisposable` instead. Write a finalizer only when your class directly owns an unmanaged handle, and then implement the full dispose pattern.

---

### Q35. What is boxing and unboxing?

**Answer:** **Boxing** wraps a value type in an object on the heap (implicit). **Unboxing** extracts it back (explicit cast). Both cost allocations/CPU — avoid them in hot loops by using generics.

```csharp
int number = 42;
object boxed = number;          // boxing  → heap allocation
int back = (int)boxed;          // unboxing → cast + copy

ArrayList list = new();  list.Add(1);  // boxes every int  ❌
List<int> good = new();  good.Add(1);  // no boxing, generic ✅
```

---

### Q36. What is the difference between `==` and `.Equals()`?

**Answer:** For **reference types**, `==` defaults to **reference equality** (same object) unless the operator is overloaded; `Equals()` can be overridden for **value equality**. `string` overloads `==` to compare contents. `record` gives you value equality for both.

```csharp
string a = "hello", b = "hel" + "lo";
Console.WriteLine(a == b);            // True  (string == compares value)

object o1 = a, o2 = b;
Console.WriteLine(o1 == o2);          // compares references (may be True due to interning)
Console.WriteLine(o1.Equals(o2));     // True  (String.Equals → value)
```

---

### Q37. If you override `Equals`, what else must you override, and why?

**Answer:** You must also override **`GetHashCode`**. Hash-based collections (`Dictionary`, `HashSet`) first bucket by hash code; if two "equal" objects return different hashes, lookups silently fail. Rule: equal objects **must** return the same hash code.

```csharp
public class Money
{
    public decimal Amount { get; init; }
    public string Currency { get; init; } = "USD";

    public override bool Equals(object? obj) =>
        obj is Money m && m.Amount == Amount && m.Currency == Currency;

    public override int GetHashCode() => HashCode.Combine(Amount, Currency);
}
```

(Or just use a `record` and get both for free.)

---

### Q38. What is the `object` class? Name its main methods.

**Answer:** `System.Object` is the root of every type in .NET. Members: `ToString()`, `Equals()`, `GetHashCode()`, `GetType()`, plus static `ReferenceEquals()` and protected `MemberwiseClone()`/`Finalize()`.

```csharp
public class Candidate
{
    public string Name { get; set; } = "";
    public override string ToString() => $"Candidate: {Name}";   // useful in logs
}
```

---

### Q39. What is an enum? Can you give it a base type and flags?

**Answer:** An `enum` is a named set of integral constants — safer and more readable than magic numbers.

```csharp
public enum ApplicationStatus : byte      // explicit underlying type
{
    Applied = 1, Screening = 2, Interview = 3, Offered = 4, Rejected = 5
}

[Flags]                                   // bit combination
public enum Permissions
{
    None = 0, Read = 1, Write = 2, Delete = 4,
    ReadWrite = Read | Write
}

var p = Permissions.Read | Permissions.Write;
bool canWrite = p.HasFlag(Permissions.Write);   // true
```

**Tip:** always give the first real member the value `1` so `default` (0) is an obvious "unset".

---

### Q40. What is an abstract class with a partial implementation — give a real example (Template Method).

**Answer:** The base defines the **algorithm skeleton** and leaves the varying steps abstract. This is the **Template Method** pattern and is one of the best real uses of abstract classes.

```csharp
public abstract class ReportGenerator
{
    public string Generate()        // the fixed algorithm
    {
        var data = FetchData();
        var body = Format(data);
        return $"--- {Title} ---\n{body}";
    }

    protected abstract string Title { get; }
    protected abstract IEnumerable<string> FetchData();   // varies
    protected abstract string Format(IEnumerable<string> data);  // varies
}

public class HiringReport : ReportGenerator
{
    protected override string Title => "Hiring";
    protected override IEnumerable<string> FetchData() => ["Ali", "Sara"];
    protected override string Format(IEnumerable<string> d) => string.Join("\n", d);
}
```

---

### Q41. What is upcasting and downcasting?

**Answer:** **Upcasting** = derived → base, always safe and implicit. **Downcasting** = base → derived, may fail, so use `as`/`is` to be safe.

```csharp
Animal a = new Dog();               // upcast, implicit

Dog? d1 = a as Dog;                 // safe: null if it fails
if (a is Dog d2) d2.Bark();         // pattern matching (preferred)
Dog d3 = (Dog)a;                    // explicit: throws InvalidCastException if wrong
```

---

### Q42. What is an object initializer and a collection initializer?

**Answer:** Syntax to set properties/elements right after construction without a matching constructor.

```csharp
var job = new JobPosting { Title = "Backend Dev", Openings = 2 };   // object initializer

var list = new List<string> { "A", "B", "C" };                      // collection initializer
var map  = new Dictionary<string, int> { ["a"] = 1, ["b"] = 2 };
int[] nums = [1, 2, 3];                                             // C# 12 collection expression
```

---

### Q43. What are `partial` classes and methods?

**Answer:** `partial` splits a type across multiple files; the compiler merges them. Used heavily by code generators (EF scaffolding, Blazor, designer files, source generators) so your handwritten code isn't overwritten when generated code regenerates.

```csharp
// Candidate.Generated.cs
public partial class Candidate { public Guid Id { get; set; } }

// Candidate.cs
public partial class Candidate { public string FullName => $"{First} {Last}"; }
```

---

### Q44. What is coupling and cohesion?

**Answer:**
- **Coupling** = how much one class depends on another. You want it **low** — depend on interfaces, inject dependencies.
- **Cohesion** = how focused a class is on one job. You want it **high** — a `CandidateService` should not also send emails and generate PDFs.

Low coupling + high cohesion = code that is testable and safe to change. This is essentially what SOLID is aiming at (see [06](06-architecture-solid-patterns.md)).

---

### Q45. Give a full mini design using all four OOP pillars.

**Answer:** A payroll snippet from an HR system (your PMS/HRM experience):

```csharp
// ABSTRACTION — the contract
public interface IPayable { decimal CalculateMonthlyPay(); }

// INHERITANCE + ENCAPSULATION — shared, protected state
public abstract class Employee : IPayable
{
    private readonly List<decimal> _bonuses = new();   // encapsulated

    protected Employee(string name) => Name = name;
    public string Name { get; }
    public IReadOnlyList<decimal> Bonuses => _bonuses;   // read-only view

    public void AddBonus(decimal amount)                 // controlled mutation
    {
        if (amount <= 0) throw new ArgumentException("Bonus must be positive");
        _bonuses.Add(amount);
    }

    public abstract decimal CalculateMonthlyPay();
}

public class SalariedEmployee : Employee
{
    public SalariedEmployee(string name, decimal annual) : base(name) => Annual = annual;
    public decimal Annual { get; }
    public override decimal CalculateMonthlyPay() => Annual / 12 + Bonuses.Sum();
}

public class HourlyEmployee : Employee
{
    public HourlyEmployee(string name, decimal rate, int hours) : base(name)
        => (Rate, Hours) = (rate, hours);
    public decimal Rate { get; }
    public int Hours { get; }
    public override decimal CalculateMonthlyPay() => Rate * Hours + Bonuses.Sum();
}

// POLYMORPHISM — one loop, many behaviours
public class PayrollService
{
    public decimal RunPayroll(IEnumerable<IPayable> staff)
        => staff.Sum(s => s.CalculateMonthlyPay());
}
```

Adding a `ContractorEmployee` tomorrow requires **zero** changes to `PayrollService` — that's the whole point (and it's also the Open/Closed Principle).

---

➡️ Next: [02 — C# Language, Collections, LINQ & Async](02-csharp-language.md)
