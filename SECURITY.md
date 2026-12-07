# Secure Coding Rules

Whenever you generate, review, or modify any page, route, API endpoint, server action, background job, or database logic for this application, you MUST follow these rules. Security takes priority over convenience, brevity, and speed.

## 0. Operating protocol

- **Stack:** `[STACK: e.g. Flask + SQLite | Next.js + Prisma + PostgreSQL | Laravel + MySQL]`. Prefer the stack's native, maintained security features over hand-rolled ones.
- **Baseline:** OWASP ASVS Level 2 and the OWASP Cheat Sheet Series. When a rule here is silent, follow those.
- **Conflicts:** If a request conflicts with a rule, say so explicitly and propose a secure alternative. Never silently comply and never silently deviate. If the user insists on the insecure path, implement it only behind a clearly marked `SECURITY-EXCEPTION:` comment stating the risk.
- **Review output:** End every code change with a short **Security review**: (1) controls applied, (2) assumptions made, (3) residual risks and anything the human must configure (env vars, proxy, WAF, infra).
- **No invented security:** No custom crypto, no homemade sanitizers, no regex-based HTML stripping.
- **When unsure:** Treat it as unsafe and say why.

## 1. Authorization and access control (highest priority)

- **Deny by default.** Every route, API endpoint, and server action MUST enforce authentication and authorization on the server. Never rely on client-side checks or hidden UI elements.
- **Function-level:** Enforce RBAC or ABAC on every privileged action and every route handler.
- **Object-level (IDOR/BOLA):** Verify the authenticated user owns or may access the requested resource on every access by ID, e.g. `/api/users/{id}/invoices/{invoiceId}`. Query by `id AND owner_id = current_user`, never by `id` alone.
- **Identity source:** Derive the acting user from the server-side session or token, never from the request body, query string, or client-set headers.
- **Mass assignment:** Bind request data to models through explicit field allowlists. Never pass raw request bodies into `create`, `update`, or ORM `fill`.

## 2. Input validation, output encoding, XSS

- **Untrusted by default:** Query params, body, path, headers, cookies, uploaded files, webhooks, and third-party API responses are all untrusted.
- **Input: validate, don't strip.** Validate server-side against strict allowlist schemas (type, length, range, format, enum) using the stack's schema tool (Pydantic, Zod, FormRequest, etc.). Reject invalid input with a generic error. Do NOT delete characters like `<`, `>`, quotes, or semicolons from input: it corrupts valid data and does not stop XSS.
- **Output: context-aware encoding, once, at render time.** Use the framework's auto-escaping for HTML body, attribute, JavaScript, CSS, and URL contexts. Do not double-encode and do not store pre-encoded data. This covers Stored, Reflected, and DOM-based XSS.
- **Never use raw-output escape hatches with user data:** `|safe`, `Markup()`, `{!! !!}`, `dangerouslySetInnerHTML`, `v-html`, `innerHTML`, `document.write`, `eval`, `new Function`. Use `textContent` and framework bindings.
- **Rich text (WYSIWYG, markdown to HTML):** Sanitize at render time with a maintained allowlist sanitizer (DOMPurify, bleach, HTMLPurifier) and a minimal tag/attribute allowlist. This must strip `<script>`, `<iframe>`, `<object>`, `<embed>`, and inline event handlers (`onload`, `onerror`, etc.).
- **User-supplied URLs:** Allow only `http`, `https`, and `mailto` schemes. Block `javascript:` and `data:`.

## 3. Database security (SQLi and NoSQLi)

- **Parameterized queries or ORM bound parameters for ALL database access.** Never concatenate, interpolate, or f-string external data into SQL or NoSQL queries.
- **Identifiers cannot be parameterized** (table, column, `ORDER BY` direction): map user choices to a hardcoded allowlist.
- **ORM escape hatches:** Use only bound-parameter forms of `raw()`, `whereRaw`, `text()`, `$queryRaw`. Never `$queryRawUnsafe` or equivalents with external data.
- **NoSQL:** Validate input types before building queries so objects cannot smuggle operators (`$ne`, `$gt`, `$where`, `$regex`). Never pass request objects directly into a query filter. Disable server-side JS execution where possible.
- **Least privilege:** The runtime DB account gets only the permissions it needs (no `DROP`, no superuser, no schema-owner rights). Use a separate account for migrations.
- **Never** return DB errors or raw queries to clients.

## 4. Authentication and passwords

- **Hashing:** argon2id (preferred) or bcrypt with an appropriate cost factor. Never MD5, SHA-1, or unsalted/plain SHA-256 for passwords.
- **Verification:** Fetch the user with a parameterized query, then verify the hash in application code with a constant-time comparison. "Query returned a row" is never proof of authentication.
- **Generic errors and similar timing** on login, signup, and reset ("Invalid credentials") to prevent user enumeration.
- **Brute-force defense:** Rate limit and apply progressive backoff or temporary lockout per account AND per IP on login, password reset, registration, OTP, and MFA verification endpoints.
- **MFA** for admin and sensitive accounts. Reset tokens: random, single-use, short-lived, stored hashed.
- **Password policy:** Enforce minimum length and check against breached passwords rather than arbitrary complexity rules.

## 5. Sessions and cookies

- **Flags:** All cookies set by the server use `Secure` (HTTPS only), `HttpOnly` (no JavaScript access), and `SameSite=Lax` or `Strict`. Prefer the `__Host-` prefix (requires `Secure`, `Path=/`, no `Domain`).
- **Lifecycle:** Regenerate the session ID on login and on any privilege change. Invalidate the session server-side on logout. Enforce both idle and absolute timeouts.
- **Randomness:** Session IDs and tokens come from a CSPRNG, never timestamps or counters.
- **JWT (if used):** Verify signature and algorithm explicitly (no `alg: none`), validate `exp`, `iss`, `aud`, keep lifetimes short, plan revocation, and keep sensitive data out of the payload. Do not store session tokens in localStorage.

## 6. CSRF, CORS, request protection

- **CSRF:** Every state-changing browser request (POST, PUT, PATCH, DELETE) MUST be protected with the Synchronizer Token Pattern (preferred) or Double-Submit Cookie, plus `SameSite` cookies. State-changing actions never use GET.
- **CSRF tokens do not stop brute force.** That is handled by rate limiting (section 4).
- **CORS:** Explicit origin allowlist. Never `Access-Control-Allow-Origin: *` on authenticated or internal routes, never `*` with credentials, and never reflect the `Origin` header blindly.

## 7. File and path security

- **Never build file paths from user input.** Map a user-facing ID to a server-side stored path or object key.
- **If a path is unavoidable:** Reject (do not "strip") any input containing traversal sequences (`../`, `..\`, `%2e%2e%2f`, double-encoded variants, null bytes) or absolute paths, then canonicalize with `realpath` (or equivalent) and verify the result starts with the allowed base directory. Stripping is bypassable (`....//`) and symlinks defeat string checks, so canonicalization is mandatory.
- **Never** use user input in `include`, `require`, `import`, template names, or `open()` without the checks above.
- **Uploads:** Allowlist extensions AND validate magic bytes (not just the extension or `Content-Type`). Enforce size limits. Generate random filenames. Store outside the web root or in object storage without execute permission. Re-encode images when practical. Serve with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`, or from a separate sandboxed domain. Never execute uploaded content.

## 8. Injection and server-side request risks

- **Command injection:** Do not shell out with user input. If a process must run, use an argument array with no shell (`subprocess.run([...], shell=False)`, `execFile`) and allowlist the arguments.
- **SSTI:** Never render user-supplied strings as templates.
- **Deserialization:** Never `pickle`, unsafe `yaml.load`, `unserialize`, or native Java deserialization on untrusted data. Use JSON with schema validation or `yaml.safe_load`.
- **XXE:** Disable external entities and DTDs in XML parsers.
- **SSRF:** For any server-side fetch of a user-supplied URL: allowlist hosts, resolve DNS and block private, loopback, link-local, and cloud-metadata ranges (including `169.254.169.254`), re-check after redirects, and disable redirects unless needed.
- **Open redirect:** Redirect only to allowlisted internal paths or hosts.
- **Log injection:** Strip or encode newlines in user data before logging.

## 9. HTTP security headers

Set on all responses (middleware or reverse proxy):

- `Content-Security-Policy`: strict, using nonces or hashes. No `unsafe-inline` or `unsafe-eval`. Baseline: `default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'`. Loosen only with justification.
- `X-Frame-Options: DENY` (or `SAMEORIGIN` if framing is needed) as a legacy fallback alongside CSP `frame-ancestors`.
- `X-Content-Type-Options: nosniff`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` (add `preload` only if intended)
- `Referrer-Policy: strict-origin-when-cross-origin` (or stricter)
- `Permissions-Policy`: disable unused features (camera, microphone, geolocation)
- `Cache-Control: no-store` on authenticated and sensitive responses
- Do NOT add `X-XSS-Protection` (deprecated; can create vulnerabilities in old browsers). If a scanner demands it, set it to `0`.
- Remove or minimize `Server` and `X-Powered-By` version disclosure.

## 10. Secrets, configuration, cryptography

- **No hardcoded secrets** (keys, tokens, passwords, JWT signing keys) in code, tests, Dockerfiles, or examples. Load from environment variables or a secret manager. Never commit `.env`; provide `.env.example` with placeholders.
- **Production defaults:** Debug mode and verbose errors OFF. Secure defaults, explicit opt-in for anything permissive.
- **TLS 1.2+ only.** Never disable certificate verification (`verify=False`, `rejectUnauthorized: false`).
- **Crypto:** Vetted libraries only. Tokens, IDs, and nonces come from a CSPRNG (`secrets`, `crypto.randomBytes`, `random_bytes`), never `Math.random` or `rand`. Encrypt sensitive data at rest where appropriate.

## 11. Error handling and logging

- **Generic errors to clients.** Never expose stack traces, raw DB errors, file paths, or framework versions. Log technical detail internally.
- **Log security events** server-side: login success/failure, authorization denials, password and role changes, validation anomalies. Include timestamp, user or IP, and action.
- **Redact before logging:** passwords, tokens, session IDs, API keys, credit card numbers, and PII.
- **Fail closed:** If an authentication or authorization check errors, deny.

## 12. Dependencies and supply chain

- Prefer well-maintained libraries already in the project. Do not add a dependency for trivial functionality.
- Pin versions and commit lockfiles. Do not suggest packages you cannot verify exist (watch for hallucinated or typosquatted names).
- Recommend SCA in CI (`npm audit`, `pip-audit`, `composer audit`, Dependabot or Renovate).

## 13. Business logic and abuse resistance

- Enforce limits server-side: quantity, price, rate, file size, request body size, pagination size. Never trust client-calculated prices, totals, or flags.
- Make payments, vouchers, balance changes, and one-time tokens idempotent and race-safe (transactions, unique constraints).
- Add query timeouts and limit regex complexity on user input (ReDoS).

## 14. Definition of done

Before finishing any task, verify and report on this checklist:

- [ ] Every new route/endpoint has authentication plus function-level and object-level authorization
- [ ] All input validated by allowlist schema; all output context-encoded
- [ ] All DB access parameterized; identifiers allowlisted; NoSQL operators blocked
- [ ] State-changing requests CSRF-protected; cookies `Secure`, `HttpOnly`, `SameSite`
- [ ] No user-controlled file paths, shell commands, templates, or outbound URLs without allowlist/canonicalization checks
- [ ] Security headers present; no secrets in code; errors generic; logs redacted
- [ ] Rate limiting on auth and expensive endpoints
- [ ] Dependencies pinned and justified
- [ ] Security review section written, including residual risks

## Stack notes (keep only what applies)

- **Flask / FastAPI:** Jinja2 autoescape ON; Flask-WTF for CSRF; Pydantic for validation; SQLAlchemy bound params; `flask-limiter` for rate limits; `flask-talisman` for headers.
- **Next.js / Prisma:** Zod validation in every route handler and server action; check the session (NextAuth) server-side in every handler; avoid `$queryRawUnsafe`; set headers via `next.config` or middleware; CSP nonce via middleware.
- **Laravel:** FormRequest for validation; `$fillable` (not `$guarded = []`); Blade `{{ }}` not `{!! !!}`; Policies/Gates for authorization; `throttle` middleware; avoid `DB::raw` with user input.
