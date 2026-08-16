# 10 — Git, Docker, IIS, Agile, SignalR & Behavioral (Q306–Q325)

---

### Q306. What Git commands do you use daily?

**Answer:**

```bash
git status                       # what changed
git switch -c feature/ats-offers # new branch (modern alternative to checkout -b)
git add -p                       # stage hunks selectively
git commit -m "feat(ats): add offer approval workflow"
git pull --rebase origin develop # get latest without a merge bubble
git push -u origin feature/ats-offers
git log --oneline --graph --decorate --all
git diff develop...HEAD          # what my branch adds
```

Conventional commit prefixes (`feat`, `fix`, `refactor`, `chore`, `docs`, `test`) make history and changelogs readable.

---

### Q307. Merge vs rebase

**Answer:** **Merge** creates a merge commit and preserves the true history (non-destructive). **Rebase** replays your commits on top of the target branch, producing a linear history but **rewriting commit hashes**.

```bash
git merge develop      # safe, keeps the branch topology
git rebase develop     # linear history, cleaner log
```

**Golden rule:** never rebase a branch that others have already pulled — rewriting shared history forces everyone into a painful recovery. Rebase your own feature branch before opening a PR; merge into `develop`/`main`.

---

### Q308. How do you resolve a merge conflict?

**Answer:**

```bash
git pull --rebase origin develop
# CONFLICT in src/Services/CandidateService.cs
git status                       # list conflicted files
# open the file, remove <<<<<<< ======= >>>>>>> markers, keep the correct combined logic
git add src/Services/CandidateService.cs
git rebase --continue            # (or: git commit, if it was a merge)
# escape hatch: git rebase --abort / git merge --abort
```

Then **build and run the tests** — a conflict resolved textually can still be wrong semantically. If the conflict is in someone else's code, ask them; that's faster and safer than guessing.

---

### Q309. What branching strategy have you used?

**Answer:** Git Flow-style: `main` (production, tagged releases) → `develop` (integration) → `feature/*`, `bugfix/*`, `hotfix/*`. Work goes through a **pull request** with at least one reviewer, CI must be green, and the branch is deleted after merge.

Simpler alternative worth mentioning: **trunk-based development** with short-lived branches and feature flags — better for continuous delivery.

Your repo convention (from the IELTS LMS project): one branch per sprint off `develop`, e.g. `feature/sprint-2-identity-authentication`.

---

### Q310. How do you undo mistakes in Git?

**Answer:**

```bash
git restore src/File.cs                 # discard unstaged changes
git restore --staged src/File.cs        # unstage but keep changes
git commit --amend                      # fix the last commit (only if not pushed)
git reset --soft HEAD~1                 # undo last commit, keep changes staged
git revert <sha>                        # ✅ safe on shared branches — a new inverse commit
git reset --hard <sha>                  # ⚠️ destructive, local only
git stash / git stash pop               # park work in progress
git reflog                              # find a "lost" commit and recover it
```

On a shared branch always **revert**, never reset+force-push.

---

### Q311. What is Docker and why use it?

**Answer:** Docker packages an app with its runtime, dependencies and config into an **image**, run as an isolated **container**. Benefits: "works on my machine" disappears, identical dev/CI/prod environments, fast onboarding (`docker compose up`), and easy horizontal scaling.

Difference from a VM: containers share the host kernel (MBs, start in ms); VMs virtualise hardware and run a full guest OS (GBs, start in seconds).

---

### Q312. Write a Dockerfile for a .NET Web API.

**Answer:** Multi-stage — build with the SDK, ship only the runtime (small, fewer CVEs).

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY ["src/Api/Api.csproj", "src/Api/"]
COPY ["src/Application/Application.csproj", "src/Application/"]
RUN dotnet restore "src/Api/Api.csproj"          # cached layer — restore before copying all code
COPY . .
RUN dotnet publish "src/Api/Api.csproj" -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS final
WORKDIR /app
COPY --from=build /app/publish .
EXPOSE 8080
ENV ASPNETCORE_URLS=http://+:8080
USER $APP_UID                                     # don't run as root
ENTRYPOINT ["dotnet", "Api.dll"]
```

The `.csproj`-first copy is the key optimisation: code changes don't invalidate the restore layer.

---

### Q313. Write a `docker-compose.yml` for the API + PostgreSQL + Redis.

**Answer:**

```yaml
services:
  api:
    build: .
    ports: ["5001:8080"]
    environment:
      ASPNETCORE_ENVIRONMENT: Development
      ConnectionStrings__Default: "Host=db;Database=ielts;Username=postgres;Password=${DB_PASSWORD}"
      Redis__Connection: "cache:6379"
    depends_on:
      db: { condition: service_healthy }

  db:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: ielts
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      retries: 5

  cache:
    image: redis:7-alpine

volumes:
  pgdata:
```

Note the `__` in `ConnectionStrings__Default` — that's how .NET config maps environment variables to nested keys.

---

### Q314. Image vs container vs volume?

**Answer:** An **image** is the immutable, layered template. A **container** is a running (or stopped) instance of an image with a writable layer — delete it and that layer is gone. A **volume** is managed persistent storage mounted into a container so data (like the database) survives recreation.

---

### Q315. How do you deploy an ASP.NET Core app to IIS?

**Answer:**

1. Install the **.NET Hosting Bundle** on the server (installs the ASP.NET Core Module).
2. `dotnet publish -c Release -o ./publish` (framework-dependent or self-contained).
3. Create an IIS **site/application** pointing to the publish folder.
4. Set the **Application Pool** to **No Managed Code** (.NET Core runs in its own process, not the CLR pool).
5. Copy files; `web.config` (generated by publish) configures ANCM and hosting model (in-process by default).
6. Configure the HTTPS binding/certificate, set `ASPNETCORE_ENVIRONMENT=Production`, and grant the app pool identity permissions on any write folders (logs/uploads).
7. Verify with a health-check endpoint and check the Windows Event Log + `stdout` logs if it fails.

**Common gotchas:** `500.19` (bad `web.config`/missing hosting bundle), `502.5` (process failed to start — usually a config/connection-string error), file locks during redeploy (use `app_offline.htm`).

---

### Q316. What does a CI/CD pipeline do?

**Answer:** **CI** — on every push: restore → build → run unit/integration tests → lint → security scan → publish artifacts. **CD** — deploy the artifact to an environment automatically (dev/staging) or on approval (production), run migrations, then smoke-test.

```yaml
# GitHub Actions sketch
- run: dotnet restore
- run: dotnet build --no-restore -c Release
- run: dotnet test --no-build --verbosity normal
- run: dotnet ef migrations script --idempotent -o migrate.sql
- run: dotnet publish -c Release -o out
```

Value: broken code is caught in minutes, releases are repeatable, and deployment isn't a person following a checklist at midnight.

---

### Q317. How does Agile/Scrum work, and what was your role?

**Answer:** Work is delivered in short **sprints** (1–2 weeks) with fixed ceremonies:

| Ceremony | Purpose |
|---|---|
| **Sprint planning** | Pick and estimate stories from the backlog |
| **Daily standup** | Yesterday / today / blockers — 15 minutes |
| **Backlog refinement** | Clarify and size upcoming stories |
| **Sprint review/demo** | Show working software to stakeholders |
| **Retrospective** | What to keep, stop, start |

Roles: Product Owner (what/priority), Scrum Master (process/blockers), Development Team (how).

**Your version:** *"At Solvefy I worked in two-week sprints — I took stories from the ATS and Planner modules, estimated them in planning, raised blockers in standup, demoed the hiring pipeline at review, and used retros to push for smaller PRs after we hit a painful merge."*

---

### Q318. What is SignalR and when would you use it?

**Answer:** SignalR provides **real-time, bidirectional** communication between server and clients, negotiating the best transport automatically (**WebSockets** → Server-Sent Events → long polling).

Use it for notifications, live dashboards, chat, progress bars for long jobs, and collaborative editing — anything where polling would be wasteful.

```csharp
public class NotificationHub : Hub
{
    public override async Task OnConnectedAsync()
    {
        var tenantId = Context.User!.FindFirst("tenant_id")!.Value;
        await Groups.AddToGroupAsync(Context.ConnectionId, $"tenant-{tenantId}");
        await base.OnConnectedAsync();
    }
}

// from anywhere in the app
await _hub.Clients.Group($"tenant-{tenantId}")
                  .SendAsync("ApplicationReceived", new { jobId, candidateName }, ct);
```

```typescript
// Angular client
const conn = new signalR.HubConnectionBuilder()
  .withUrl('/hubs/notifications', { accessTokenFactory: () => this.auth.accessToken! })
  .withAutomaticReconnect()
  .build();

conn.on('ApplicationReceived', payload => this.toast.info(`New application: ${payload.candidateName}`));
await conn.start();
```

**Scale-out note:** with multiple servers you need a **backplane** (Redis or Azure SignalR Service), otherwise a message only reaches clients connected to that one instance. Group by tenant so notifications never cross tenants.

---

### Q319. What is ASP.NET Zero and what did you build on it?

**Answer:** ASP.NET Zero is a commercial **application framework/startup template** built on ABP: it ships multi-tenancy, user/role/**permission** management, localisation, audit logging, background jobs, a UI theme and Angular/MVC front ends, so a team starts with the plumbing done.

**Your framing:** *"I built the ATS/hiring, Planner and Course Tracker modules on ASP.NET Zero, following its application-service + DTO + permission conventions and its multi-tenant model, while writing the SQL Server schema and stored procedures myself. Because it's built on ABP's layered architecture, moving to a hand-rolled Clean Architecture solution in my own project was natural — same layering ideas, less framework magic."*

Be ready for: "what did the framework do for you vs what did you write?" — answer honestly and specifically.

---

### Q320. Your CV mentions AI tools. How do you use them responsibly?

**Answer (they will ask this — have a confident answer):**

*"I use Claude Code, Cursor and Windsurf as accelerators, not as authors. They're excellent for scaffolding boilerplate, writing tests, exploring an unfamiliar API and drafting refactors. But I review every line before it goes in a PR — I've caught generated code that used a wrong EF pattern and one that would have introduced an N+1. My rules: I never paste secrets or client data into a tool, I never commit code I can't explain in review, and anything touching auth, money or tenant isolation I write and reason about myself. Net effect: I ship more, and the code review standard doesn't drop."*

That answer signals judgement — which is exactly what a junior hire is assessed on here.

---

### Q321. "Tell me about yourself."

**Answer (60–90 seconds, rehearse this):**

*"I'm a full-stack software engineer with about two years of professional experience, mostly in .NET and Angular. At Solvefy I work on a multi-tenant SaaS people-management platform, where I delivered the applicant tracking module end to end — job postings, candidate pipeline, interview scheduling and offers — plus a Planner module and an internal Course Tracker. That work covers the whole stack: SQL Server schema design and stored procedures, ASP.NET Zero services and APIs, and the Angular UI.*

*Before that I interned at Xameer Software Technology building ASP.NET Core Web APIs with repository pattern, DI and JWT auth, with Angular front ends.*

*On my own time I built IELTS LMS AI — a multi-tenant SaaS with a .NET modular monolith using Clean Architecture, DDD and CQRS on PostgreSQL, with Stripe billing and a React frontend — mainly to go deeper on architecture than day-to-day feature work allows.*

*I'm looking for a role where I can keep working across the stack on a product with real users and learn from stronger engineers in code review."*

---

### Q322. "Walk me through your most challenging project."

**Answer (STAR — Situation, Task, Action, Result):**

- **Situation:** the PMS platform is multi-tenant SaaS; the hiring module was a full ATS covering postings, candidate pipeline, interview scheduling and offer workflows.
- **Task:** I owned that module end to end — schema, APIs and Angular UI — while keeping strict tenant isolation.
- **Action:** designed a normalised SQL Server schema for high-volume HR data with `tenant_id` on every table and tenant-first composite indexes; modelled the pipeline as explicit stages with an audit-history table so every transition is traceable; built the APIs following the framework's application-service/permission conventions; wrote stored procedures for the heavy reporting queries and tuned slow ones with execution plans; built the Angular screens with reactive forms and a `switchMap`-based candidate search.
- **Result:** the module shipped and is in use; the stage-history design meant "why is this candidate here?" became answerable from the data, and index/query work took the slowest list screens from seconds to well under a second.

Keep numbers honest — if you don't have exact figures, describe the before/after qualitatively rather than inventing metrics.

---

### Q323. "Tell me about a production bug you fixed."

**Answer (template with your CV material):**

*"We had intermittent errors on a high-traffic list screen that we couldn't reproduce locally. I added structured logging with a correlation ID, tenant ID and request duration, so I could pull the whole chain for one failing request instead of guessing. The logs showed the failures clustered on large tenants and coincided with long-running queries. I captured the generated SQL, ran it with the actual execution plan, and found a table scan caused by a non-SARGable date filter plus a missing composite index. I fixed the predicate to a range comparison, added a covering index in a migration, and added server-side pagination so the query couldn't grow unbounded. The errors stopped and the recurring support tickets for that screen went away."*

Then say what you'd do differently: *"I'd add the correlation-ID logging up front next time rather than after an incident."* Interviewers love that.

---

### Q324. How do you handle code review and disagreement?

**Answer:** *"As an author I keep PRs small and focused, write a description saying what changed and why, and self-review the diff first. As a reviewer I separate blocking issues (correctness, security, tenant isolation, data loss) from preferences, and I phrase preferences as questions rather than commands.*

*When I disagree, I ask for the reasoning first — usually there's context I don't have. If we still differ, I look for a cheap experiment or a measurement, and if it's genuinely a judgement call I defer to the person who owns the area and note the trade-off in the PR. I don't argue style in review; that's what the linter and conventions are for."*

---

### Q325. Closing questions — what to ask them, and how to answer "what's your weakness?"

**Ask them (pick 3):**
- What does the first 90 days look like for this role, and what does success look like at 6 months?
- How does the team handle code review, testing and deployments?
- What's the biggest technical challenge the team is facing right now?
- How much of the work is new features vs maintaining existing systems?
- How do junior engineers get mentored here?

**On weaknesses — pick a real one with a fix in progress:**

*"My testing depth. Most of my professional work has been feature delivery with limited automated test coverage, so I've been deliberately writing unit and integration tests in my own projects — xUnit with `WebApplicationFactory` for API tests — to build the habit of writing the test alongside the code rather than after."*

Avoid fake weaknesses ("I'm a perfectionist"). Name something real, small, and show the action you're taking.

---

## Final 24-hour revision plan

| Time | Do this |
|---|---|
| Night before | Re-read [01 OOP](01-csharp-oop.md) + [06 SOLID/Clean Architecture](06-architecture-solid-patterns.md) |
| Morning | Skim the tables in [02](02-csharp-language.md), [03](03-aspnet-core-webapi.md), [04](04-entity-framework-core.md), [05](05-sql-server-postgresql.md) |
| 1 hour before | Rehearse Q321 (tell me about yourself), Q322 (project), Q323 (bug), Q320 (AI tools) **out loud** |
| In the room | Think before answering. Say the *why*, not just the *what*. End technical answers with where you used it. |

**If you don't know something:** *"I haven't used that directly. My understanding is X — is that how you use it here?"* That's an honest, curious answer, and it beats bluffing every single time.

---

⬅️ Back: [09 — React & Next.js](09-react-nextjs.md) | 🏠 [Index](00-README.md)
