# 08 — Angular, RxJS & TypeScript (Q246–Q290)

> Examples use **modern Angular (v17+)**: standalone components, `inject()`, signals, functional guards/interceptors, and the new `@if` / `@for` control flow. Older `NgModule`/class-based syntax is noted where interviewers still ask about it.

---

### Q246. Explain the Angular component lifecycle hooks.

**Answer, in execution order:**

| Hook | Fires when | Typical use |
|---|---|---|
| `ngOnChanges` | An `@Input` changes (before `ngOnInit` too) | React to input changes |
| `ngOnInit` | Once, after the first `ngOnChanges` | Initial data load, form setup |
| `ngDoCheck` | Every change-detection run | Custom dirty checking (rare, expensive) |
| `ngAfterContentInit` / `Checked` | Projected `<ng-content>` initialised/checked | Work with projected content |
| `ngAfterViewInit` / `Checked` | Child views/`@ViewChild` ready | DOM measurement, focus, third-party libs |
| `ngOnDestroy` | Component removed | **Unsubscribe**, clear timers, detach listeners |

```typescript
export class CandidateListComponent implements OnInit, OnDestroy {
  private readonly service = inject(CandidateService);
  private readonly destroy$ = new Subject<void>();
  candidates: Candidate[] = [];

  ngOnInit(): void {
    this.service.getAll()
      .pipe(takeUntil(this.destroy$))
      .subscribe(list => this.candidates = list);
  }

  ngOnDestroy(): void { this.destroy$.next(); this.destroy$.complete(); }
}
```

**Constructor vs `ngOnInit`:** the constructor is for **dependency injection only**; `ngOnInit` is where inputs are available and side effects belong.

---

### Q247. What is Angular and how does it differ from React?

**Answer:** Angular is a **full framework** (Google) for SPAs — it ships routing, HTTP, forms, DI, testing and a CLI out of the box, and is TypeScript-first with a component + service architecture.

| | Angular | React |
|---|---|---|
| Type | Full framework | UI library |
| Language | TypeScript-first | JS/TS |
| DI | Built in | Manual/context |
| Forms/HTTP/Router | Built in | Third-party (react-router, axios…) |
| Data flow | Two-way binding available | One-way by default |
| Learning curve | Steeper, more opinionated | Smaller core, more choices |

You've used both — a good line: *"Angular's structure pays off on large enterprise apps with many developers; React's flexibility suits smaller, fast-moving products."*

---

### Q248. NgModules vs standalone components

**Answer:** Classic Angular grouped declarations in `@NgModule`. Since v14 (default in v17+) **standalone components** import their own dependencies — less boilerplate, easier lazy loading, no more "declared in two modules" errors.

```typescript
@Component({
  selector: 'app-candidate-list',
  standalone: true,                       // v19+ standalone is the default
  imports: [CommonModule, RouterLink, CandidateCardComponent],
  templateUrl: './candidate-list.component.html'
})
export class CandidateListComponent {}

// main.ts
bootstrapApplication(AppComponent, {
  providers: [provideRouter(routes), provideHttpClient(withInterceptors([authInterceptor]))]
});
```

---

### Q249. What types of data binding does Angular have?

**Answer:**

```html
{{ candidate.name }}                          <!-- 1. Interpolation      (TS → view) -->
<img [src]="avatarUrl">                       <!-- 2. Property binding   (TS → view) -->
<button (click)="save()">Save</button>        <!-- 3. Event binding      (view → TS) -->
<input [(ngModel)]="searchTerm">              <!-- 4. Two-way binding    (both ways)  -->
<div [class.active]="isActive"                <!-- class binding -->
     [style.width.px]="width"                 <!-- style binding -->
     [attr.aria-label]="label">               <!-- attribute binding -->
```

`[(ngModel)]` is "banana in a box" — sugar for `[ngModel]` + `(ngModelChange)`.

---

### Q250. How do parent and child components communicate?

**Answer:** `@Input()` down, `@Output()` + `EventEmitter` up.

```typescript
// child
@Component({ selector: 'app-candidate-card', standalone: true, template: `
  <h3>{{ candidate.name }}</h3>
  <button (click)="select.emit(candidate.id)">Select</button>` })
export class CandidateCardComponent {
  @Input({ required: true }) candidate!: Candidate;
  @Output() select = new EventEmitter<string>();
}
```

```html
<!-- parent -->
<app-candidate-card [candidate]="c" (select)="onSelect($event)" />
```

Modern signal-based equivalent: `candidate = input.required<Candidate>()` and `select = output<string>()`.

---

### Q251. What other ways can components communicate?

**Answer:**
1. **Shared service** with a `BehaviorSubject`/signal — the standard for unrelated components.
2. **`@ViewChild`** — parent reaches into a child's API directly.
3. **Router state / query params** — across routes.
4. **State store** (NgRx / signal store) — for app-wide state.

```typescript
@Injectable({ providedIn: 'root' })
export class SelectedCandidateService {
  private readonly _selected = new BehaviorSubject<Candidate | null>(null);
  readonly selected$ = this._selected.asObservable();   // expose read-only
  select(c: Candidate) { this._selected.next(c); }
}
```

---

### Q252. What are directives? Types, and how do you write one?

**Answer:** Three kinds:
- **Component** — a directive with a template (the most common directive).
- **Structural** — change the DOM layout: `*ngIf`, `*ngFor`, `*ngSwitch` (now `@if`/`@for`).
- **Attribute** — change appearance/behaviour: `ngClass`, `ngStyle`, and your own.

```typescript
@Directive({ selector: '[appHasPermission]', standalone: true })
export class HasPermissionDirective {
  private readonly tpl = inject(TemplateRef<unknown>);
  private readonly vcr = inject(ViewContainerRef);
  private readonly auth = inject(AuthService);

  @Input() set appHasPermission(permission: string) {
    this.vcr.clear();
    if (this.auth.has(permission)) this.vcr.createEmbeddedView(this.tpl);
  }
}
```

```html
<button *appHasPermission="'jobs.manage'">Create Job</button>
```

---

### Q253. What are pipes? Pure vs impure, and a custom pipe.

**Answer:** Pipes transform values in templates. Built in: `date`, `currency`, `uppercase`, `json`, `async`, `decimal`, `slice`.

A **pure** pipe (default) re-runs only when its input reference changes — fast. An **impure** pipe runs on **every** change-detection cycle — avoid unless necessary.

```typescript
@Pipe({ name: 'timeAgo', standalone: true })
export class TimeAgoPipe implements PipeTransform {
  transform(value: Date | string): string {
    const diff = (Date.now() - new Date(value).getTime()) / 1000;
    if (diff < 60)    return 'just now';
    if (diff < 3600)  return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
  }
}
```

```html
<span>{{ application.createdAt | timeAgo }}</span>
<span>{{ salary | currency:'USD':'symbol':'1.0-0' }}</span>
```

---

### Q254. How does dependency injection work in Angular?

**Answer:** Angular has a hierarchical injector tree. A service declares itself injectable and is resolved from the closest injector.

```typescript
@Injectable({ providedIn: 'root' })    // singleton app-wide, tree-shakable ✅
export class CandidateService {
  private readonly http = inject(HttpClient);       // modern inject() function
}
```

Scopes: `providedIn: 'root'` (app singleton), component-level `providers: [X]` (new instance per component instance), or route-level providers. Useful modifiers: `@Optional()`, `@Self()`, `@SkipSelf()`, `@Host()`, and `InjectionToken` for non-class values.

---

### Q255. What is change detection in Angular?

**Answer:** The process of syncing the model with the DOM. Angular (with zone.js) patches async APIs — events, `setTimeout`, XHR — and after each one runs change detection from the root, checking every component's bindings.

That's why an unnecessary `setInterval` or a heavy getter in a template can destroy performance: it runs on *every* cycle.

---

### Q256. `ChangeDetectionStrategy.Default` vs `OnPush`

**Answer:** `Default` checks every component on every cycle. **`OnPush`** only re-checks the component when:
1. an `@Input` **reference** changes,
2. an event originates from the component or its children,
3. an `async` pipe emits, or
4. you call `markForCheck()` manually.

```typescript
@Component({
  selector: 'app-candidate-card',
  changeDetection: ChangeDetectionStrategy.OnPush,   // ✅ big win in lists
  template: `{{ candidate.name }}`
})
export class CandidateCardComponent {
  @Input({ required: true }) candidate!: Candidate;
}
```

**Requirement:** treat inputs as **immutable** — replace the object (`{...c, name}`) instead of mutating it, or `OnPush` won't notice.

---

### Q257. What are Angular signals?

**Answer:** Signals (v16+) are reactive values with automatic dependency tracking, enabling fine-grained updates without zone.js.

```typescript
export class CartComponent {
  readonly items   = signal<CartItem[]>([]);
  readonly total   = computed(() => this.items().reduce((s, i) => s + i.price * i.qty, 0));

  constructor() {
    effect(() => console.log('Cart total changed:', this.total()));   // side effect
  }

  add(item: CartItem) { this.items.update(list => [...list, item]); }
  clear()             { this.items.set([]); }
}
```

```html
<p>Total: {{ total() }}</p>          <!-- call it like a function -->
```

`signal` (writable) → `computed` (derived, memoised) → `effect` (side effects). Signals vs RxJS: signals for **synchronous UI state**, RxJS for **async streams and event pipelines** — they interop via `toSignal()` / `toObservable()`.

---

### Q258. What is zone.js and what does "zoneless" mean?

**Answer:** zone.js monkey-patches async browser APIs so Angular knows when *something* happened and can run change detection. Cost: it triggers a full check even when nothing relevant changed, and it inflates the bundle.

**Zoneless** (experimental v18, stabilising) removes it — change detection is driven by signals and explicit notifications, giving finer-grained, faster updates. Enabled with `provideExperimentalZonelessChangeDetection()`.

---

### Q259. How does routing work in Angular?

**Answer:**

```typescript
export const routes: Routes = [
  { path: '', redirectTo: 'jobs', pathMatch: 'full' },
  { path: 'jobs', component: JobListComponent },
  { path: 'jobs/:id', component: JobDetailComponent, canActivate: [authGuard] },
  {
    path: 'admin',
    canActivate: [roleGuard('Admin')],
    loadChildren: () => import('./admin/admin.routes').then(m => m.ADMIN_ROUTES)  // lazy
  },
  { path: '**', component: NotFoundComponent }        // wildcard LAST
];
```

```html
<a [routerLink]="['/jobs', job.id]" routerLinkActive="active">{{ job.title }}</a>
<router-outlet />
```

---

### Q260. How do you read route params and query params?

**Answer:**

```typescript
export class JobDetailComponent {
  private readonly route = inject(ActivatedRoute);

  // snapshot — fine when the component is recreated on each navigation
  readonly id = this.route.snapshot.paramMap.get('id')!;

  // observable — required when navigating within the same component instance
  readonly job$ = this.route.paramMap.pipe(
    map(p => p.get('id')!),
    switchMap(id => this.jobService.getById(id))
  );

  // query params: /jobs?page=2&status=open
  readonly page$ = this.route.queryParamMap.pipe(map(q => Number(q.get('page') ?? 1)));
}
```

**Classic bug:** using `snapshot` and wondering why navigating from `/jobs/1` to `/jobs/2` doesn't reload — Angular reuses the component, so you must subscribe to the observable.

---

### Q261. What are route guards? Show a functional guard.

**Answer:** Guards decide whether navigation may proceed: `CanActivate`, `CanActivateChild`, `CanDeactivate` (unsaved-changes prompt), `CanMatch` (choose a route/lazy bundle), and resolvers for data.

```typescript
export const authGuard: CanActivateFn = (route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.isLoggedIn()
    ? true
    : router.createUrlTree(['/login'], { queryParams: { returnUrl: state.url } });
};

export const roleGuard = (role: string): CanActivateFn => () =>
  inject(AuthService).hasRole(role) || inject(Router).createUrlTree(['/forbidden']);
```

**Say this:** guards are **UX**, not security — the API must re-check authorization on every request, because anyone can call it directly.

---

### Q262. What is a resolver?

**Answer:** It pre-fetches data before the route activates, so the component renders with data already available (no flash of empty state).

```typescript
export const jobResolver: ResolveFn<Job> = (route) =>
  inject(JobService).getById(route.paramMap.get('id')!);

// route: { path: 'jobs/:id', component: JobDetailComponent, resolve: { job: jobResolver } }
// component: readonly job = this.route.snapshot.data['job'] as Job;
```

Trade-off: navigation feels slower because it waits — often a loading skeleton in the component is better UX.

---

### Q263. How do you call a REST API with `HttpClient`?

**Answer:**

```typescript
export interface Candidate { id: string; fullName: string; email: string; status: string; }
export interface PagedResponse<T> { items: T[]; total: number; page: number; pageSize: number; }

@Injectable({ providedIn: 'root' })
export class CandidateService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = `${environment.apiUrl}/api/v1/candidates`;

  getPage(page: number, search?: string): Observable<PagedResponse<Candidate>> {
    let params = new HttpParams().set('page', page).set('pageSize', 20);
    if (search) params = params.set('search', search);
    return this.http.get<PagedResponse<Candidate>>(this.baseUrl, { params });
  }

  getById(id: string): Observable<Candidate> {
    return this.http.get<Candidate>(`${this.baseUrl}/${id}`);
  }

  create(dto: CreateCandidateRequest): Observable<Candidate> {
    return this.http.post<Candidate>(this.baseUrl, dto);
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/${id}`);
  }
}
```

`HttpClient` returns **cold** observables — nothing is sent until you subscribe (the `async` pipe subscribes for you).

---

### Q264. What are HTTP interceptors? Write one that attaches the JWT and handles 401.

**Answer:** Interceptors sit in the HTTP pipeline and can modify requests/responses globally — auth headers, logging, error handling, loading spinners, retries.

```typescript
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const token = auth.accessToken;
  const authReq = token
    ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
    : req;

  return next(authReq).pipe(
    catchError((err: HttpErrorResponse) => {
      if (err.status === 401) { auth.logout(); router.navigate(['/login']); }
      if (err.status === 403) router.navigate(['/forbidden']);
      return throwError(() => err);
    })
  );
};

// main.ts
provideHttpClient(withInterceptors([authInterceptor, errorInterceptor]))
```

Note `req.clone(...)` — `HttpRequest` is **immutable**.

---

### Q265. Template-driven vs reactive forms

**Answer:**

| | Template-driven | Reactive |
|---|---|---|
| Where the model lives | Template (`ngModel`) | Component class (`FormGroup`) |
| Best for | Simple forms | Complex, dynamic, conditional forms |
| Validation | Directives in HTML | Validator functions in TS |
| Testability | Harder (needs the DOM) | Easy — plain objects |
| Async | Awkward | First-class (observables) |

Enterprise apps (your PMS/ATS work) use **reactive forms**.

---

### Q266. Show a reactive form with validation, including a custom validator.

**Answer:**

```typescript
export class CandidateFormComponent {
  private readonly fb = inject(FormBuilder);

  readonly form = this.fb.nonNullable.group({
    fullName: ['', [Validators.required, Validators.maxLength(100)]],
    email:    ['', [Validators.required, Validators.email], [this.uniqueEmailValidator()]],
    years:    [0,  [Validators.required, Validators.min(0), Validators.max(60)]],
    password: ['', [Validators.required, Validators.minLength(12)]],
    confirm:  ['', [Validators.required]]
  }, { validators: matchFields('password', 'confirm') });      // cross-field

  submit(): void {
    if (this.form.invalid) { this.form.markAllAsTouched(); return; }
    this.service.create(this.form.getRawValue()).subscribe();
  }

  private uniqueEmailValidator(): AsyncValidatorFn {
    return control => this.service.emailExists(control.value).pipe(
      map(exists => exists ? { emailTaken: true } : null),
      catchError(() => of(null))
    );
  }
}

// cross-field validator
export function matchFields(a: string, b: string): ValidatorFn {
  return (group: AbstractControl): ValidationErrors | null =>
    group.get(a)?.value === group.get(b)?.value ? null : { mismatch: true };
}
```

```html
<form [formGroup]="form" (ngSubmit)="submit()">
  <input formControlName="email" />
  @if (form.controls.email.touched && form.controls.email.errors; as e) {
    @if (e['required'])   { <small>Email is required</small> }
    @if (e['email'])      { <small>Invalid email format</small> }
    @if (e['emailTaken']) { <small>Email already registered</small> }
  }
  <button [disabled]="form.invalid || form.pending">Save</button>
</form>
```

---

### Q267. How do you build a dynamic form with `FormArray`?

**Answer:**

```typescript
readonly form = this.fb.group({
  title: ['', Validators.required],
  interviewRounds: this.fb.array<FormGroup>([])
});

get rounds(): FormArray { return this.form.get('interviewRounds') as FormArray; }

addRound(): void {
  this.rounds.push(this.fb.group({
    name: ['', Validators.required],
    durationMinutes: [30, [Validators.required, Validators.min(15)]]
  }));
}

removeRound(i: number): void { this.rounds.removeAt(i); }
```

```html
<div formArrayName="interviewRounds">
  @for (round of rounds.controls; track $index) {
    <div [formGroupName]="$index">
      <input formControlName="name" />
      <button type="button" (click)="removeRound($index)">Remove</button>
    </div>
  }
</div>
```

---

### Q268. Observable vs Promise

**Answer:**

| | Promise | Observable |
|---|---|---|
| Values | One | Zero, one, or many over time |
| Execution | **Eager** — starts immediately | **Lazy** — starts on subscribe |
| Cancellable | ❌ | ✅ `unsubscribe()` |
| Operators | `.then` chains | 100+ RxJS operators |
| Retry | Manual | `retry()` / `retryWhen()` |

```typescript
const obs$ = this.http.get<Candidate[]>(url);   // nothing sent yet
const sub = obs$.subscribe(list => ...);        // now the request fires
sub.unsubscribe();                              // cancels the in-flight request
```

---

### Q269. How do you avoid subscription memory leaks?

**Answer:** Four options, best first:

```typescript
// 1. async pipe — subscribes and unsubscribes automatically ✅ BEST
readonly candidates$ = this.service.getAll();
// template: @for (c of candidates$ | async; track c.id) { ... }

// 2. takeUntilDestroyed (Angular 16+)
constructor() {
  this.service.getAll().pipe(takeUntilDestroyed()).subscribe(...);
}

// 3. takeUntil + destroy subject (classic)
private readonly destroy$ = new Subject<void>();
ngOnDestroy() { this.destroy$.next(); this.destroy$.complete(); }

// 4. manual — Subscription container
private readonly subs = new Subscription();
ngOnInit() { this.subs.add(this.service.getAll().subscribe(...)); }
ngOnDestroy() { this.subs.unsubscribe(); }
```

**Note:** a single `HttpClient` call completes by itself, so it doesn't leak — the danger is long-lived streams (`BehaviorSubject`, `interval`, router events, form `valueChanges`).

---

### Q270. `Subject` vs `BehaviorSubject` vs `ReplaySubject` vs `AsyncSubject`

**Answer:**

| Type | Needs initial value | New subscriber receives |
|---|---|---|
| `Subject` | No | Only **future** values |
| `BehaviorSubject` | **Yes** | The **current/last** value immediately, then future ones |
| `ReplaySubject(n)` | No | The last **n** values, then future ones |
| `AsyncSubject` | No | Only the **final** value, on completion |

```typescript
const s = new BehaviorSubject<string>('initial');
s.subscribe(v => console.log('A:', v));   // A: initial
s.next('second');                          // A: second
s.subscribe(v => console.log('B:', v));   // B: second  ← gets current value
```

`BehaviorSubject` is the standard choice for simple shared state (current user, selected tenant, sidebar open).

---

### Q271. Explain `map`, `filter` and `tap`.

**Answer:**

```typescript
this.http.get<PagedResponse<Candidate>>(url).pipe(
  tap(res => console.log('raw response', res)),        // side effect, doesn't change the value
  map(res => res.items),                               // transform
  map(items => items.filter(c => c.status === 'Active')),
).subscribe(active => this.candidates = active);

// filter operates on EMISSIONS, not array elements
this.search$.pipe(filter(term => term.length >= 2)).subscribe(...);
```

---

### Q272. `switchMap` vs `mergeMap` vs `concatMap` vs `exhaustMap` — the classic RxJS question

**Answer:** All flatten an inner observable; they differ in how they handle a **new emission while a previous inner one is still running**.

| Operator | Behaviour | Use for |
|---|---|---|
| `switchMap` | **Cancels** the previous inner observable | Typeahead search, route param → fetch |
| `mergeMap` | Runs all **concurrently** | Independent parallel requests |
| `concatMap` | **Queues** them in order | Ordered writes/sequential saves |
| `exhaustMap` | **Ignores** new ones while busy | Login/submit buttons (prevents double submit) |

```typescript
// typeahead: cancel stale requests
this.searchControl.valueChanges.pipe(
  debounceTime(300),
  distinctUntilChanged(),
  switchMap(term => this.service.search(term))
).subscribe(results => this.results = results);

// login button: ignore rapid double clicks
this.submit$.pipe(exhaustMap(() => this.auth.login(this.form.value))).subscribe();
```

---

### Q273. Build a typeahead search — which operators and why?

**Answer:**

```typescript
readonly results$ = this.searchControl.valueChanges.pipe(
  debounceTime(300),               // wait for the user to stop typing
  map(v => (v ?? '').trim()),
  filter(v => v.length === 0 || v.length >= 2),
  distinctUntilChanged(),          // skip if the term didn't actually change
  switchMap(term => term
    ? this.service.search(term).pipe(catchError(() => of([])))   // keep the stream alive
    : of([])),
  shareReplay({ bufferSize: 1, refCount: true })
);
```

Every operator here has a reason — say the reasons, not just the names.

---

### Q274. `forkJoin` vs `combineLatest` vs `zip` vs `withLatestFrom`

**Answer:**

| Operator | Emits |
|---|---|
| `forkJoin` | Once, when **all** sources **complete** — like `Promise.all` |
| `combineLatest` | Every time **any** source emits (after all have emitted once) |
| `zip` | Pairs by index — 1st with 1st, 2nd with 2nd |
| `withLatestFrom` | On the **source** emission only, adding the latest of the others |

```typescript
// parallel loads for a details page
forkJoin({
  job: this.jobService.getById(id),
  stages: this.stageService.getAll(),
  recruiters: this.userService.getRecruiters()
}).subscribe(({ job, stages, recruiters }) => { ... });

// re-query whenever any filter changes
combineLatest([this.search$, this.status$, this.page$]).pipe(
  switchMap(([search, status, page]) => this.service.getPage(page, search, status))
);
```

`forkJoin` never emits if one source doesn't complete — a common gotcha with `BehaviorSubject`s.

---

### Q275. How do you handle errors in RxJS?

**Answer:**

```typescript
this.service.getAll().pipe(
  retry({ count: 2, delay: 1000 }),                    // transient network failures
  catchError((err: HttpErrorResponse) => {
    this.toast.error(err.error?.title ?? 'Something went wrong');
    return of([]);                                     // recover with a fallback
    // or: return throwError(() => err);               // rethrow to the caller
  }),
  finalize(() => this.loading.set(false))              // always runs
).subscribe(list => this.candidates = list);
```

**Key rule:** an error **terminates** the observable. In a long-lived stream (`valueChanges` → `switchMap`), put `catchError` on the **inner** observable so the outer stream survives.

---

### Q276. Cold vs hot observables — and what does `shareReplay` do?

**Answer:** A **cold** observable creates a new producer per subscriber (each subscribe to an `HttpClient` call fires a new HTTP request). A **hot** observable shares one producer (`Subject`, DOM events).

```typescript
// ❌ three subscribers in the template = three HTTP requests
readonly user$ = this.http.get<User>('/api/me');

// ✅ one request, shared and replayed to late subscribers
readonly user$ = this.http.get<User>('/api/me').pipe(shareReplay({ bufferSize: 1, refCount: true }));
```

---

### Q277. How do you manage state in an Angular app?

**Answer:** Pick the smallest tool that fits:

1. **Component state** — plain fields/signals for local UI state.
2. **Service + `BehaviorSubject`/signal** — shared state across components. Covers most apps.
3. **NgRx / NgRx Signal Store** — large apps needing strict unidirectional flow, time-travel debugging and effects (Store, Actions, Reducers, Selectors, Effects).

```typescript
@Injectable({ providedIn: 'root' })
export class AuthStore {
  private readonly _user = signal<User | null>(null);
  readonly user = this._user.asReadonly();
  readonly isLoggedIn = computed(() => this._user() !== null);
  setUser(u: User | null) { this._user.set(u); }
}
```

**Say this:** *"I only reach for NgRx when the boilerplate is justified by the complexity — for most modules a signal/BehaviorSubject service is simpler and easier to onboard onto."*

---

### Q278. What does the Angular CLI give you, and how do you handle environments?

**Answer:**

```bash
ng new pms-web --standalone --routing --style=scss
ng generate component features/candidates/candidate-list
ng generate service core/services/candidate
ng serve                 # dev server with HMR
ng build --configuration production   # AOT, minified, tree-shaken, hashed filenames
ng test                  # Karma/Jasmine
ng lint
```

```typescript
// environments/environment.ts (dev) and environment.prod.ts — swapped via fileReplacements
export const environment = { production: false, apiUrl: 'https://localhost:5001' };
```

Production builds use **AOT** compilation (templates compiled at build time → faster startup and compile-time template errors) plus tree-shaking and budgets.

---

### Q279. What is content projection? `ng-content` vs `ng-template` vs `ng-container`

**Answer:**

```html
<!-- card.component.html -->
<div class="card">
  <div class="card-header"><ng-content select="[header]" /></div>
  <div class="card-body"><ng-content /></div>          <!-- default slot -->
</div>

<!-- usage -->
<app-card>
  <h3 header>Candidate details</h3>
  <p>Body content projected here.</p>
</app-card>
```

- `ng-content` — projection slot for content passed by the parent.
- `ng-template` — a template that is **not rendered** until instantiated (used by structural directives, `@defer`, dialogs).
- `ng-container` — a grouping element that renders **no DOM node** — perfect for applying a structural directive without an extra `<div>`.

---

### Q280. `@ViewChild` vs `@ContentChild`

**Answer:** `@ViewChild` queries elements/components in the component's **own template**; `@ContentChild` queries **projected** content. View children are available in `ngAfterViewInit`, content children in `ngAfterContentInit`.

```typescript
@ViewChild('searchInput') searchInput!: ElementRef<HTMLInputElement>;
@ViewChild(CandidateFormComponent) formCmp!: CandidateFormComponent;

ngAfterViewInit() { this.searchInput.nativeElement.focus(); }
```

(Signal-based modern form: `searchInput = viewChild<ElementRef>('searchInput')`.)

---

### Q281. How do you bootstrap a standalone Angular app?

**Answer:**

```typescript
bootstrapApplication(AppComponent, {
  providers: [
    provideRouter(routes, withComponentInputBinding()),
    provideHttpClient(withInterceptors([authInterceptor, errorInterceptor])),
    provideAnimationsAsync(),
    { provide: LOCALE_ID, useValue: 'en-GB' },
    importProvidersFrom(SomeLegacyModule)      // bridge to old NgModule libraries
  ]
}).catch(err => console.error(err));
```

---

### Q282. What is the new control flow syntax (`@if`, `@for`, `@switch`, `@defer`)?

**Answer:** Built into the template compiler since v17 — no `CommonModule` import, better type narrowing, and faster than `*ngIf`/`*ngFor`.

```html
@if (candidates().length > 0) {
  @for (c of candidates(); track c.id) {              <!-- track is REQUIRED -->
    <app-candidate-card [candidate]="c" />
  } @empty {
    <p>No candidates found.</p>
  }
} @else {
  <app-loading-skeleton />
}

@switch (application.status) {
  @case ('Applied')   { <span class="badge">New</span> }
  @case ('Interview') { <span class="badge">In progress</span> }
  @default            { <span class="badge">{{ application.status }}</span> }
}

@defer (on viewport) {                                 <!-- lazy-load heavy components -->
  <app-analytics-chart />
} @placeholder { <div class="skeleton"></div> }
  @loading (minimum 500ms) { <app-spinner /> }
```

---

### Q283. How do you improve Angular performance?

**Answer:**

1. **`OnPush`** change detection (+ immutable inputs) or signals.
2. **`track`** in `@for` / `trackBy` in `*ngFor` — prevents re-creating DOM nodes.
3. **Lazy-load routes** (`loadChildren`/`loadComponent`) and `@defer` heavy widgets.
4. **`async` pipe** instead of manual subscribe (fewer leaks, `OnPush`-friendly).
5. **No function calls or heavy getters in templates** — they run every cycle; use `computed()` or a field.
6. **Virtual scrolling** (`cdk-virtual-scroll-viewport`) for long lists.
7. **`debounceTime` + `switchMap`** on search inputs.
8. **Bundle discipline** — check `ng build --stats-json`, set budgets, avoid importing whole libraries.
9. **Pure pipes** over impure ones.
10. **Server-side pagination** — never load 10,000 rows into the client.

---

### Q284. How do you test an Angular component/service?

**Answer:**

```typescript
describe('CandidateService', () => {
  let service: CandidateService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [CandidateService, provideHttpClient(), provideHttpClientTesting()]
    });
    service = TestBed.inject(CandidateService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpMock.verify());

  it('should fetch a candidate by id', () => {
    const expected = { id: '1', fullName: 'Ali', email: 'a@x.com', status: 'Active' };

    service.getById('1').subscribe(c => expect(c).toEqual(expected));   // Assert

    const req = httpMock.expectOne(r => r.url.endsWith('/candidates/1'));  // Act
    expect(req.request.method).toBe('GET');
    req.flush(expected);
  });
});
```

Component tests use `TestBed.createComponent(...)`, `fixture.detectChanges()`, and query the DOM with `fixture.debugElement.query(By.css(...))`.

---

### Q285. TypeScript: `interface` vs `type`

**Answer:** Both describe shapes. `interface` supports **declaration merging** and is idiomatic for object/contract shapes; `type` can express unions, intersections, tuples, mapped and conditional types.

```typescript
interface Candidate { id: string; name: string; }
interface Candidate { email: string; }              // merged — now has 3 members

type Status = 'Applied' | 'Interview' | 'Hired';    // union — interfaces can't do this
type WithAudit<T> = T & { createdAt: string; createdBy: string };
```

Rule of thumb: `interface` for object contracts, `type` for everything else.

---

### Q286. TypeScript: generics, unions, intersections and literal types

**Answer:**

```typescript
// generic + constraint
function firstOrNull<T extends { id: string }>(items: T[]): T | null {
  return items.length ? items[0] : null;
}

// generic API response type
interface ApiResponse<T> { data: T; meta?: { total: number }; }

// union + literal types + narrowing
type Result<T> = { ok: true; value: T } | { ok: false; error: string };

function handle<T>(r: Result<T>) {
  if (r.ok) console.log(r.value);      // narrowed to the success branch
  else console.error(r.error);
}

// intersection
type AdminUser = User & { permissions: string[] };
```

---

### Q287. TypeScript: `any` vs `unknown` vs `never`

**Answer:**
- `any` — turns off type checking. Avoid; it silently spreads.
- `unknown` — the type-safe `any`: you must narrow before using it.
- `never` — a value that can never occur (a function that always throws, or an exhausted union) — great for exhaustiveness checks.

```typescript
function parse(json: string): unknown { return JSON.parse(json); }

const data = parse(raw);
if (typeof data === 'object' && data !== null && 'id' in data) { /* now usable */ }

function assertNever(x: never): never { throw new Error(`Unhandled: ${x}`); }

switch (status) {
  case 'Applied': return '...';
  case 'Hired':   return '...';
  default:        return assertNever(status);   // compile error if a case is missed ✅
}
```

Also: `strictNullChecks`, optional chaining `a?.b?.c`, nullish coalescing `a ?? b`, and the non-null assertion `a!` (use sparingly).

---

### Q288. TypeScript utility types you use daily

**Answer:**

```typescript
interface Candidate { id: string; name: string; email: string; status: Status; }

type NewCandidate     = Omit<Candidate, 'id'>;              // drop fields
type CandidateSummary = Pick<Candidate, 'id' | 'name'>;     // keep fields
type CandidatePatch   = Partial<Candidate>;                 // everything optional
type StrictCandidate  = Required<Candidate>;                // everything required
type ReadonlyCandidate = Readonly<Candidate>;
type StatusLabels     = Record<Status, string>;             // key → value map
type Keys             = keyof Candidate;                    // 'id' | 'name' | ...
type SearchResult     = ReturnType<typeof searchCandidates>;
```

---

### Q289. What are decorators and how does Angular use them?

**Answer:** Decorators are functions that attach **metadata** to classes, properties, methods or parameters. Angular reads that metadata to know how to build and inject things: `@Component`, `@Injectable`, `@Input`, `@Output`, `@ViewChild`, `@Directive`, `@Pipe`, `@HostListener`, `@NgModule`.

```typescript
@Component({ selector: 'app-x', standalone: true, template: '...' })
export class XComponent {
  @Input() value = '';
  @HostListener('window:resize') onResize() { /* ... */ }
}
```

(Modern Angular is moving toward signal-based `input()`/`output()` functions instead of the property decorators.)

---

### Q290. Walk me through consuming your .NET API from Angular, end to end.

**Answer:**

1. **Model the contract** — TypeScript interfaces mirroring the API DTOs (or generate them from the Swagger/OpenAPI doc with NSwag/`ng-openapi-gen`, so they can't drift).
2. **Service layer** — one injectable service per resource wrapping `HttpClient`, returning typed observables (Q263).
3. **Auth** — a functional interceptor attaching `Authorization: Bearer`, refreshing on 401, redirecting on 403 (Q264).
4. **Errors** — a global error interceptor that reads the RFC 7807 `ProblemDetails` body and shows the server's `code`/`title` in a toast; the correlation ID goes in the message for support.
5. **State** — a signal/`BehaviorSubject` store for shared state; `async` pipe in templates so subscriptions clean themselves up.
6. **UX** — reactive forms mirroring the server's validation rules (but the server re-validates), loading skeletons, `debounceTime` on search, server-side pagination.
7. **CORS & config** — `environment.apiUrl` per environment; the API allows the SPA origin explicitly.
8. **Security posture** — guards are UX only; the API enforces authorization and tenant scoping on every request.

Being able to narrate that full loop — Angular service → interceptor → .NET controller → handler → EF → back — is exactly what "full-stack" means on your CV.

---

⬅️ Back: [07 — Auth & Security](07-auth-security.md) | ➡️ Next: [09 — React & Next.js](09-react-nextjs.md)
