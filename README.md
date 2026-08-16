# Interview Drill

**Live app → https://jawadaltaf665.github.io/interview-prep/**

325 interview questions with answers and code examples, covering .NET / C# / ASP.NET Core / EF Core / SQL / Clean Architecture / Angular / React — aimed at junior-to-mid full-stack developer interviews.

Open the link on a phone and use **Share → Add to Home Screen** to run it like an app. It works offline after the first load; starred and known questions are saved on the device.

## Features

- Full-text search across every question **and** answer
- Filter by topic, or by ★ starred / ✓ known / not yet known / Core 20
- Answers collapsed by default for fast scanning — tap to reveal
- Progress tracking saved in the browser (`localStorage`)
- Light and dark themes

## Contents

| File | Topic | Questions |
|---|---|---|
| [01-csharp-oop.md](01-csharp-oop.md) | OOP in C# — all four pillars and everything around them | 45 |
| [02-csharp-language.md](02-csharp-language.md) | C# language, collections, LINQ, async/await, memory | 50 |
| [03-aspnet-core-webapi.md](03-aspnet-core-webapi.md) | ASP.NET Core Web API, DI, middleware, filters, REST | 45 |
| [04-entity-framework-core.md](04-entity-framework-core.md) | EF Core, migrations, tracking, performance | 25 |
| [05-sql-server-postgresql.md](05-sql-server-postgresql.md) | SQL, T-SQL, stored procedures, indexes, query tuning | 30 |
| [06-architecture-solid-patterns.md](06-architecture-solid-patterns.md) | SOLID, Clean Architecture, DDD, CQRS, design patterns | 30 |
| [07-auth-security.md](07-auth-security.md) | JWT, authorization, OWASP, security checklist | 20 |
| [08-angular-rxjs-typescript.md](08-angular-rxjs-typescript.md) | Angular (v17+), RxJS, TypeScript | 45 |
| [09-react-nextjs.md](09-react-nextjs.md) | React, Next.js, Zustand, React Native | 15 |
| [10-tools-devops-behavioral.md](10-tools-devops-behavioral.md) | Git, Docker, IIS, Agile, SignalR, behavioral | 20 |

## Building

The app is generated from the markdown files — edit the markdown, never `index.html`.

```bash
pip install markdown
python _build/build.py
```

That regenerates `index.html` (a single self-contained file, no dependencies, no build step at runtime).
