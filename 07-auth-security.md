# 07 — Authentication, Authorization & Security (Q226–Q245)

---

### Q226. Explain JWT authentication end to end.

**Answer:**

1. Client `POST /api/v1/auth/login` with email + password.
2. Server verifies the password against the **hash** (Argon2id/BCrypt), then issues a short-lived **access token** (JWT, ~15 min) and a long-lived **refresh token** (opaque random string, stored hashed).
3. Client sends `Authorization: Bearer <access-token>` on every request.
4. The JWT middleware validates the **signature**, issuer, audience and expiry, then builds a `ClaimsPrincipal` — no database hit needed (stateless).
5. `[Authorize]` / policies decide if the caller may run the action.
6. When the access token expires (401), the client calls `POST /auth/refresh` with the refresh token → gets a new pair (**rotation**).
7. Logout / password change revokes the refresh token family server-side.

---

### Q227. What is inside a JWT?

**Answer:** Three base64url parts separated by dots: `header.payload.signature`.

```json
// header
{ "alg": "RS256", "typ": "JWT" }

// payload (claims) — visible to anyone, so NEVER put secrets or PII here
{
  "sub": "8f14e45f-...",        // user id
  "email": "user@x.com",
  "tenant_id": "3b2a...",
  "role": ["Recruiter"],
  "iss": "https://api.pms.com",
  "aud": "pms-spa",
  "exp": 1786000000,
  "iat": 1785999100,
  "jti": "b1c2..."              // unique token id, useful for revocation lists
}
```

The **signature** proves integrity, not confidentiality — a JWT is *encoded*, not *encrypted*. Anyone can read the payload at jwt.io.

---

### Q228. How do you configure JWT authentication in ASP.NET Core?

**Answer:**

```csharp
builder.Services
    .AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.TokenValidationParameters = new TokenValidationParameters
        {
            ValidateIssuer           = true,
            ValidIssuer              = cfg["Jwt:Issuer"],
            ValidateAudience         = true,
            ValidAudience            = cfg["Jwt:Audience"],
            ValidateIssuerSigningKey = true,
            IssuerSigningKey         = new SymmetricSecurityKey(
                                          Encoding.UTF8.GetBytes(cfg["Jwt:Key"]!)),
            ValidateLifetime         = true,
            ClockSkew                = TimeSpan.FromSeconds(30),   // default 5 min is too generous
            ValidAlgorithms          = [SecurityAlgorithms.HmacSha256]  // reject "alg: none"
        };
    });

app.UseAuthentication();   // MUST be before UseAuthorization
app.UseAuthorization();
```

For production, asymmetric **RS256/ES256** is preferred: the API only needs the public key, so a compromised API can't mint tokens.

---

### Q229. Access token vs refresh token — and what is rotation?

**Answer:**

| | Access token | Refresh token |
|---|---|---|
| Format | JWT (self-contained) | Opaque random string |
| Lifetime | ~5–15 minutes | Days/weeks |
| Sent | On every request | Only to `/auth/refresh` |
| Stored server-side | ❌ | ✅ **hashed** |
| Revocable | Hard (until it expires) | ✅ immediately |

**Rotation:** each refresh issues a new refresh token and invalidates the old one (single use). If an already-used token is presented again, that means it was stolen → **revoke the whole token family** and force re-login. This limits the damage of a leaked refresh token to one use.

---

### Q230. Where should the SPA store the token?

**Answer:** Trade-off, and there's no perfect answer — say both sides:

| Storage | Risk |
|---|---|
| `localStorage` | Readable by any injected JS → **XSS** steals the token |
| Memory (JS variable) | Safest against XSS persistence, but lost on refresh |
| **HttpOnly + Secure + SameSite cookie** | JS can't read it (XSS-resistant) but you must defend **CSRF** |

**Best practice:** refresh token in an `HttpOnly; Secure; SameSite=Strict` cookie scoped to the refresh endpoint, access token in memory. And regardless of storage: sanitise output to prevent XSS in the first place, use HTTPS everywhere, and keep access-token lifetimes short.

---

### Q231. Authentication vs authorization

**Answer:** **Authentication** = *who are you* (401 Unauthorized when it fails). **Authorization** = *what may you do* (403 Forbidden when it fails). Authentication always happens first.

---

### Q232. Roles vs claims vs policies in ASP.NET Core

**Answer:**

```csharp
[Authorize]                                     // any authenticated user
[Authorize(Roles = "Admin,Recruiter")]          // role-based — coarse
[Authorize(Policy = "CanManageJobs")]           // policy-based — flexible ✅

builder.Services.AddAuthorization(o =>
{
    o.AddPolicy("CanManageJobs", p => p.RequireClaim("permission", "jobs.manage"));
    o.AddPolicy("TenantAdmin",   p => p.RequireRole("Admin").RequireClaim("tenant_id"));
});
```

**Roles** are just a special claim — simple but rigid. **Claims/permissions + policies** scale better: you can add a new permission without redeploying role checks scattered through the code. ASP.NET Zero (your PMS work) uses exactly this permission-based model.

---

### Q233. How do you write a custom authorization requirement?

**Answer:** For rules that depend on the resource, not just the user (e.g. "you may edit a job posting only in your own tenant").

```csharp
public record SameTenantRequirement : IAuthorizationRequirement;

public class SameTenantHandler : AuthorizationHandler<SameTenantRequirement, JobPosting>
{
    protected override Task HandleRequirementAsync(AuthorizationHandlerContext ctx,
        SameTenantRequirement req, JobPosting resource)
    {
        var tenant = ctx.User.FindFirst("tenant_id")?.Value;
        if (tenant is not null && Guid.Parse(tenant) == resource.TenantId)
            ctx.Succeed(req);
        return Task.CompletedTask;
    }
}

// usage in a handler/controller
var result = await _authz.AuthorizeAsync(User, job, new SameTenantRequirement());
if (!result.Succeeded) return NotFound();       // 404, not 403 — see Q139
```

---

### Q234. How do you store passwords?

**Answer:** **Never** in plain text, never with a plain fast hash (MD5/SHA-256). Use a slow, salted, memory-hard KDF: **Argon2id** (preferred), **BCrypt** or **PBKDF2**. Each password gets a unique salt (the libraries handle this), and verification must be **constant-time** to avoid timing attacks.

```csharp
string hash = BCrypt.Net.BCrypt.HashPassword(password, workFactor: 12);
bool ok     = BCrypt.Net.BCrypt.Verify(password, hash);
```

Plus: minimum length ~12, check against breached-password lists, rate-limit and lock out on repeated failures, and **never** log the password or the hash.

---

### Q235. Cookie/session auth vs token auth

**Answer:**

| | Cookie/session | JWT/token |
|---|---|---|
| State | Server stores the session | Stateless, self-contained |
| Scaling | Needs sticky sessions or a shared store (Redis) | Scales horizontally by default |
| Clients | Best for same-site web apps | Best for SPAs, mobile, third-party APIs |
| Revocation | Instant (delete the session) | Hard until expiry |
| CSRF | Vulnerable → needs anti-forgery tokens | Not vulnerable if sent via the `Authorization` header |

---

### Q236. How do you revoke/invalidate a JWT before it expires?

**Answer:** You can't "unsign" it, so you use one of:
1. **Short expiry** (5–15 min) so the window is tiny — the main defence.
2. **Refresh-token revocation** — kill the refresh token so no new access tokens are issued.
3. **Deny-list** of `jti` values in Redis until their `exp` passes.
4. **Token version/`security_stamp` claim** — bump the user's stamp on logout/password change and compare it on each request (costs a lookup, so cache it).

---

### Q237. What are OAuth 2.0 and OpenID Connect?

**Answer:** **OAuth 2.0** is an **authorization** framework — it lets an app get delegated access to resources without seeing the user's password (roles: resource owner, client, authorization server, resource server). **OpenID Connect** adds an **authentication** identity layer on top, returning an `id_token`.

For a browser SPA the correct flow today is **Authorization Code + PKCE** (the implicit flow is deprecated). Practical usage: "Sign in with Google/Microsoft", or IdentityServer/Duende/Auth0/Azure AD as your identity provider.

---

### Q238. What do HTTPS, HSTS and secure headers give you?

**Answer:** HTTPS/TLS encrypts data in transit and prevents tampering and man-in-the-middle attacks. **HSTS** tells browsers to only ever use HTTPS for your domain (blocks downgrade attacks).

```csharp
app.UseHsts();
app.UseHttpsRedirection();
app.Use(async (ctx, next) =>
{
    ctx.Response.Headers["X-Content-Type-Options"] = "nosniff";
    ctx.Response.Headers["X-Frame-Options"] = "DENY";                  // clickjacking
    ctx.Response.Headers["Referrer-Policy"] = "no-referrer";
    ctx.Response.Headers["Content-Security-Policy"] = "default-src 'self'";
    await next();
});
```

---

### Q239. What is the OWASP Top 10?

**Answer:** The industry list of the most critical web application security risks. The current list, briefly:

1. **Broken Access Control** — IDOR, missing tenant checks (most common in real apps).
2. **Cryptographic Failures** — plain-text secrets, weak hashing, no TLS.
3. **Injection** — SQL/NoSQL/command/LDAP injection, XSS.
4. **Insecure Design** — missing threat modelling and rate limiting.
5. **Security Misconfiguration** — debug pages in production, default credentials, permissive CORS.
6. **Vulnerable & Outdated Components** — unpatched NuGet/npm packages.
7. **Identification & Authentication Failures** — weak passwords, no lockout, broken session handling.
8. **Software & Data Integrity Failures** — unsigned updates, insecure deserialization.
9. **Security Logging & Monitoring Failures** — you can't respond to what you never logged.
10. **Server-Side Request Forgery (SSRF)** — the server fetches an attacker-supplied URL.

---

### Q240. What is XSS and how do you prevent it?

**Answer:** Cross-Site Scripting — an attacker injects script that runs in another user's browser (stored, reflected or DOM-based), stealing tokens or performing actions as that user.

**Prevention:**
- **Encode on output** — Angular and React escape interpolated values by default. The danger is bypasses: Angular `[innerHTML]`/`bypassSecurityTrustHtml`, React `dangerouslySetInnerHTML`.
- **Sanitise** any HTML you must render (`DomSanitizer`, DOMPurify).
- **Content-Security-Policy** header as defence in depth.
- **HttpOnly cookies** so stolen scripts can't read the token.
- Validate input, but never rely on input validation alone.

---

### Q241. What is CSRF and when do you need protection?

**Answer:** Cross-Site Request Forgery — a malicious site makes the victim's browser send an authenticated request to your app using **automatically attached cookies**.

You need protection when authentication uses **cookies**. Defences: anti-forgery tokens (`[ValidateAntiForgeryToken]`), `SameSite=Strict/Lax` cookies, and verifying `Origin`/`Referer`.

If you authenticate with a **Bearer header**, CSRF doesn't apply — the browser won't add the header for a cross-site request.

---

### Q242. How do you prevent SQL injection in a .NET app?

**Answer:** Always parameterise — LINQ/EF does this automatically; for raw SQL use `FromSqlInterpolated`/`ExecuteSqlInterpolated` or explicit `SqlParameter`s. Never string-concatenate user input into SQL, whitelist any dynamic identifiers (sort column names), and run the app under a least-privilege database account. Full example in [05 — Q191](05-sql-server-postgresql.md).

---

### Q243. What is IDOR / broken object-level authorization?

**Answer:** Exposing a direct object reference (`/api/v1/candidates/42`) without checking that the **caller owns it**. Change the ID → read someone else's data. It's OWASP #1 and the classic multi-tenant SaaS breach.

**Fix:** authorize on **every** request against the resource's owner/tenant, not just "is logged in". Structurally, filter by tenant in the query itself (EF global query filter) so a wrong ID returns `null` → 404.

```csharp
// ❌ vulnerable
var c = await _db.Candidates.FindAsync(id);

// ✅ scoped — impossible to read another tenant's row
var c = await _db.Candidates.FirstOrDefaultAsync(x => x.Id == id && x.TenantId == _tenant.TenantId, ct);
if (c is null) return NotFound();
```

---

### Q244. How do you manage secrets?

**Answer:** Never in source control or `appsettings.json`. Locally use **User Secrets** (`dotnet user-secrets set "Jwt:Key" "..."`); in production use environment variables, Azure Key Vault / AWS Secrets Manager, or Docker/K8s secrets. Rotate keys periodically, use different secrets per environment, and if a secret is ever committed, **rotate it** — deleting the commit is not enough because git history and clones persist.

---

### Q245. Give me a security checklist before shipping an API.

**Answer:**

- [ ] HTTPS enforced + HSTS; secure headers set.
- [ ] Passwords hashed with BCrypt/Argon2id; lockout + rate limiting on login.
- [ ] JWT: short expiry, validated issuer/audience/signature/algorithm; refresh tokens hashed and rotating.
- [ ] Authorization checked on **every** endpoint — including object-level/tenant ownership.
- [ ] All input validated server-side; parameterised queries only.
- [ ] CORS restricted to known origins (no `AllowAnyOrigin` with credentials).
- [ ] No stack traces or internal messages in production error responses (RFC 7807 `ProblemDetails` with a stable code).
- [ ] Secrets out of source control; different per environment.
- [ ] Dependencies scanned/updated (`dotnet list package --vulnerable`, `npm audit`).
- [ ] Structured audit logging of auth events (login, failure, permission change) — with **no** passwords/tokens/PII in logs.
- [ ] File uploads: size, extension **and** content-type checks, stored with generated names outside the web root.
- [ ] Pagination caps on list endpoints so nobody can pull the whole table.

---

⬅️ Back: [06 — Architecture](06-architecture-solid-patterns.md) | ➡️ Next: [08 — Angular, RxJS & TypeScript](08-angular-rxjs-typescript.md)
