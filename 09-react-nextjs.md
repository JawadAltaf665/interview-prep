# 09 — React, Next.js, Zustand & React Native (Q291–Q305)

> From your CV: IELTS LMS AI frontend (React + Vite + Zustand) and InvoMir (Next.js marketing site + React Native/Expo app).

---

### Q291. What is React? What is the virtual DOM?

**Answer:** React is a **library** for building UIs from composable components with a one-way data flow. It keeps a lightweight in-memory tree (the **virtual DOM**); when state changes it renders a new tree, **diffs** it against the previous one (reconciliation), and applies the **minimum** set of real DOM mutations — because direct DOM manipulation is the expensive part.

React 18+ adds **concurrent rendering**: renders can be interrupted and prioritised so the UI stays responsive.

---

### Q292. What is JSX and what is a component?

**Answer:** JSX is syntax sugar compiled to `React.createElement(...)` calls. A component is a function that takes **props** and returns JSX.

```jsx
function CandidateCard({ candidate, onSelect }) {
  return (
    <div className="card" onClick={() => onSelect(candidate.id)}>
      <h3>{candidate.fullName}</h3>
      <span>{candidate.status}</span>
    </div>
  );
}
```

Rules: components start with a **capital letter**, return a single root (or a `<>fragment</>`), and use `className`/`htmlFor` because `class`/`for` are reserved words.

---

### Q293. Props vs state

**Answer:** **Props** come from the parent and are **read-only** (immutable inside the child). **State** is owned and mutated by the component itself and triggers a re-render when it changes. Data flows **down**; changes flow **up** through callback props ("lifting state up").

---

### Q294. How does `useState` work, and why immutability?

**Answer:** `useState` returns the current value and a setter; calling the setter schedules a re-render. Updates are **asynchronous and batched**, so use the functional form when the new value depends on the old.

```jsx
const [count, setCount] = useState(0);
setCount(c => c + 1);                      // ✅ safe with batching

const [filters, setFilters] = useState({ status: 'all', page: 1 });
setFilters(f => ({ ...f, page: f.page + 1 }));   // ✅ new object

// ❌ mutation — React compares by reference, so this may not re-render
filters.page = 2; setFilters(filters);
```

---

### Q295. Explain `useEffect`, the dependency array, and cleanup.

**Answer:** `useEffect` runs side effects **after** render — data fetching, subscriptions, timers, manual DOM work.

```jsx
useEffect(() => { /* runs after EVERY render */ });
useEffect(() => { /* runs ONCE on mount */ }, []);
useEffect(() => { /* runs when candidateId changes */ }, [candidateId]);

useEffect(() => {
  const controller = new AbortController();
  fetch(`/api/v1/candidates/${id}`, { signal: controller.signal })
    .then(r => r.json())
    .then(setCandidate)
    .catch(e => { if (e.name !== 'AbortError') setError(e); });

  return () => controller.abort();       // cleanup: runs on unmount / before re-run
}, [id]);
```

**Common bugs:** missing dependencies (stale closures), an object/array literal in the deps (new reference every render → infinite loop), and setting state unconditionally inside an effect with no deps.

---

### Q296. Which other hooks do you use and why?

**Answer:**

| Hook | Purpose |
|---|---|
| `useMemo` | Memoise an **expensive computed value** |
| `useCallback` | Memoise a **function reference** (so memoised children don't re-render) |
| `useRef` | Mutable value that survives renders **without** re-rendering; DOM refs |
| `useContext` | Read context without prop drilling |
| `useReducer` | Complex state transitions (Redux-style, locally) |
| `useId` | Stable unique ids for form labels |

```jsx
const sorted = useMemo(() => [...items].sort((a, b) => a.name.localeCompare(b.name)), [items]);
const handleSelect = useCallback(id => setSelectedId(id), []);
const inputRef = useRef(null);          // inputRef.current.focus()
```

---

### Q297. What are the Rules of Hooks?

**Answer:**
1. Only call hooks at the **top level** — never inside conditions, loops or nested functions (React tracks them by call order).
2. Only call them from **React function components** or **custom hooks**.

Breaking rule 1 makes hook state get mismatched between renders — the ESLint plugin `react-hooks` catches both.

---

### Q298. Why do lists need a `key`?

**Answer:** Keys let React match elements between renders. Without a **stable, unique** key, React re-creates DOM nodes and can attach the wrong state to the wrong row (a classic bug: the checked checkbox jumps rows after a sort or delete).

```jsx
{candidates.map(c => <CandidateCard key={c.id} candidate={c} />)}   // ✅ stable id
{candidates.map((c, i) => <CandidateCard key={i} ... />)}           // ❌ index — breaks on reorder
```

---

### Q299. Controlled vs uncontrolled components

**Answer:** A **controlled** input's value comes from state (React is the single source of truth) — needed for validation, formatting and conditional logic. An **uncontrolled** input keeps its value in the DOM and you read it via a ref — less code for simple forms.

```jsx
// controlled
<input value={email} onChange={e => setEmail(e.target.value)} />

// uncontrolled
<input defaultValue="" ref={emailRef} />
```

For real forms, libraries like **React Hook Form** + Zod give you validation with fewer re-renders.

---

### Q300. What is a custom hook? Write one.

**Answer:** A function starting with `use` that composes other hooks to share **logic** (not markup) between components.

```jsx
export function useFetch(url) {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    fetch(url, { signal: controller.signal })
      .then(r => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then(setData)
      .catch(e => { if (e.name !== 'AbortError') setError(e); })
      .finally(() => setLoading(false));
    return () => controller.abort();
  }, [url]);

  return { data, loading, error };
}

// usage
const { data: candidates, loading, error } = useFetch('/api/v1/candidates');
```

In production, **TanStack Query** handles caching, retries and invalidation better than a hand-rolled hook.

---

### Q301. How do you manage state in React? Why Zustand?

**Answer:** Escalate only as needed: local `useState` → lifted state → Context (rarely-changing global values like theme/user) → a store library for frequently changing shared state.

**Zustand** (which you used in IELTS LMS AI) is a tiny store with no providers, no boilerplate, and **selector-based subscriptions** so only components reading a slice re-render.

```jsx
import { create } from 'zustand';

export const useAuthStore = create((set, get) => ({
  user: null,
  token: null,
  isAuthenticated: () => !!get().token,
  login: (user, token) => set({ user, token }),
  logout: () => set({ user: null, token: null })
}));

// component — subscribes to ONE slice only
function Header() {
  const user   = useAuthStore(s => s.user);
  const logout = useAuthStore(s => s.logout);
  return <button onClick={logout}>Sign out {user?.name}</button>;
}
```

vs **Redux Toolkit**: more structure, DevTools, middleware — worth it on large teams; heavier for a solo project. vs **Context**: Context re-renders every consumer when the value changes, so it's poor for high-frequency state.

---

### Q302. How do you optimise React performance?

**Answer:**

1. `React.memo` on pure presentational components.
2. `useMemo` / `useCallback` to keep referenced props stable (only where it measurably helps).
3. **Stable keys** in lists.
4. **Code splitting** — `React.lazy` + `<Suspense>`, route-level chunks.
5. **Virtualise** long lists (`react-window`).
6. Keep state **local** — don't put everything in a global store.
7. Selector-based subscriptions (Zustand) instead of one huge context.
8. Profile first with React DevTools Profiler — don't guess.

```jsx
const CandidateCard = React.memo(function CandidateCard({ candidate, onSelect }) { ... });
const Reports = React.lazy(() => import('./Reports'));
<Suspense fallback={<Skeleton />}><Reports /></Suspense>
```

---

### Q303. Next.js: CSR vs SSR vs SSG vs ISR

**Answer:**

| Mode | When HTML is generated | Best for |
|---|---|---|
| **CSR** | In the browser, after JS loads | Dashboards behind a login |
| **SSR** | On every request, on the server | Personalised, always-fresh pages |
| **SSG** | At build time | Marketing pages, docs, blogs |
| **ISR** | At build + regenerated on a revalidate interval | Content that changes occasionally |

```jsx
// App Router: SSG-by-default with a revalidate window (ISR)
export const revalidate = 3600;

// force dynamic (SSR)
export const dynamic = 'force-dynamic';

async function PricingPage() {
  const plans = await fetch(`${process.env.API_URL}/api/v1/plans`, { next: { revalidate: 3600 } })
                     .then(r => r.json());
  return <PlanGrid plans={plans} />;
}
```

**Why Next.js for the InvoMir marketing site:** SEO (server-rendered HTML that crawlers read), fast first paint, and image/font optimisation — none of which a plain Vite SPA gives you.

---

### Q304. Next.js App Router: server vs client components, routing, API routes

**Answer:** In the App Router, components are **Server Components by default** — they run on the server, can `await` data directly, never ship their JS to the browser, and can safely use secrets. Add `'use client'` only where you need state, effects or browser APIs.

```text
app/
  layout.tsx            → shared shell
  page.tsx              → /
  jobs/page.tsx         → /jobs
  jobs/[id]/page.tsx    → /jobs/:id
  api/health/route.ts   → GET /api/health
  loading.tsx / error.tsx / not-found.tsx
```

```tsx
// app/api/health/route.ts
export async function GET() {
  return Response.json({ status: 'ok' });
}
```

Keep `'use client'` at the **leaves** of the tree — marking a top-level layout as client turns the whole subtree into client code.

---

### Q305. React Native / Expo — how does it differ from React on the web?

**Answer:** Same React model (components, hooks, state), different **primitives and styling**: `<View>`/`<Text>`/`<Pressable>`/`<FlatList>` instead of HTML, `StyleSheet` objects (a flexbox subset) instead of CSS, and navigation via React Navigation instead of URLs.

```jsx
export default function InvoiceList({ invoices, onOpen }) {
  return (
    <FlatList
      data={invoices}
      keyExtractor={i => i.id}
      renderItem={({ item }) => (
        <Pressable onPress={() => onOpen(item.id)} style={styles.row}>
          <Text style={styles.title}>{item.number}</Text>
          <Text>{item.amount}</Text>
        </Pressable>
      )}
    />
  );
}

const styles = StyleSheet.create({
  row:   { padding: 16, borderBottomWidth: 1, borderColor: '#eee' },
  title: { fontWeight: '600' }
});
```

**Expo** gives you a managed workflow: no Xcode/Android Studio setup to start, over-the-air updates, and ready-made native modules (camera, notifications, secure storage). Its trade-off is less freedom with custom native code — solved by development builds/prebuild.

---

⬅️ Back: [08 — Angular](08-angular-rxjs-typescript.md) | ➡️ Next: [10 — Tools, DevOps & Behavioral](10-tools-devops-behavioral.md)
