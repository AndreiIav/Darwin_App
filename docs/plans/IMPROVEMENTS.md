# Improvement backlog

This document tracks the original engineering review of this
project. It covers architecture, maintainability, testing and repository
structure. Keep the existing Flask feature packages and prefer small changes
with a clear benefit over a larger architectural rewrite.

The original review examined commit `bfd0580`. The backlog baseline was checked
against the source at `d966721`, after the OCR escaping and retry-safe database
creation changes were committed. Later decisions and accepted work are recorded
in each entry. This documentation update did not rerun the application test
suites. Recheck the relevant source before starting an item.

## Using this document

- Refer to improvements by their stable `IMP-xxx` IDs in future chats. Do not
  renumber or reuse IDs when items are completed or split.
- Statuses are `Open`, `Planned`, `In progress`, `Ready for review`, `Done` and
  `Deferred`. `Done` means the user accepted the implementation or explicitly
  resolved the item with no implementation needed; record the decision and
  relevant checks, limitations and commits in its progress notes.
- Open entries below have not started and have no implementation approval.
  Documenting a recommendation does not approve its design or implementation.
- Before implementation, agree on the approach and small, independently
  verifiable tasks. Implement only the explicitly approved task and stop for
  review, following [AGENTS.md](../../AGENTS.md).
- Update the relevant entry with approved decisions, task progress, verification
  results and remaining risks. Link a separate task plan here if one is created.
- Priorities for the original numbered findings follow the review. Priorities
  for the testing and repository recommendations are suggested planning order.

Example request: "Analyze IMP-007 in docs/plans/IMPROVEMENTS.md. Propose minimal
and comprehensive approaches; do not implement anything yet."

## Status overview

Original finding 2 contained two failures, tracked separately as IMP-002 and
IMP-006. The remaining schema concern from finding 3 is tracked as IMP-013.
The two broader testing and repository recommendations are split into items
that can be approved and verified independently.

| ID | Improvement | Priority | Status | Original review source |
| --- | --- | --- | --- | --- |
| IMP-001 | Escape OCR text before rendering previews | High | Done | Finding 1 |
| IMP-002 | Handle missing and invalid search input before formatting | Medium | Done | Finding 2: request handling |
| IMP-003 | Give database creation one owner and make retries safe | Medium | Done | Finding 3: database lifecycle |
| IMP-004 | Make app startup and warm-up explicit | Medium | Done | Finding 4 |
| IMP-005 | Consolidate search orchestration and reduce duplicate queries | Medium | Done | Finding 5 |
| IMP-006 | Make preview window boundaries safe | Medium | Done | Finding 2: preview indexing |
| IMP-007 | Make the fast test suite self-contained | Medium | Done | Testing: fixtures and corpus coupling |
| IMP-008 | Wait for browser-test server readiness | Medium | Done | Testing: fixed startup delay |
| IMP-009 | Separate frontend source from installed build dependencies | Low | Done | Repository structure: assets |
| IMP-010 | Decide how to distribute the full demo corpus | Low | Done | Repository structure: demo data |
| IMP-011 | Separate runtime dependencies from development tools | Low | Done | Repository structure: dependencies |
| IMP-012 | Test the Python version used in deployment | Medium | Done | Repository structure: CI and Docker |
| IMP-013 | Clarify schema ownership and page-number types | Low | Deferred | Finding 3: remaining schema mismatch |

## Remaining application issues

### IMP-013: Clarify schema ownership and page-number types

**Problem and evidence:** Base-schema fixtures now call the application helper,
but [the builder SQL](../../application/cli_database/cli_data_repository.py) and
[ORM models](../../application/models.py) still describe the schema separately.
In particular, SQL declares `magazine_page id`, giving SQLite numeric affinity,
while the ORM maps it as `db.Text`. This mismatch was deliberately preserved in
IMP-003 to avoid changing stored values and ordering.

**Progress:** Deferred at the user's request after initial read-only analysis.
No implementation, data-type change or migration was approved. The existing
SQL/ORM mismatch remains. The page number was clarified as the position in the
PDF, starting at 1; the manual production-database workflow and compatibility
requirements remain unresolved. Resume the design discussion before selecting
or implementing a solution.

## Completed improvements and retained limits

### IMP-001: Escape OCR text before rendering previews

**Status:** Done; implementation reviewed, accepted and committed.

**Delivered:** Preview rendering escapes imported OCR text while retaining
application-generated highlighting/omission markup and page-ID associations.
Unit and functional regressions cover the escaping behavior. The user also
confirmed a manual check against a running application.

**Commits:** `046f32e` (escaping) and `41819a1` (functional regression coverage).

**References:** [previews.py](../../application/search_page/previews.py),
[unit tests](../../tests/unit/test_unit_search_page_previews.py) and
[functional tests](../../tests/functional/test_search_page_previews.py).
Preview boundary correctness was subsequently addressed under completed IMP-006.

### IMP-002: Handle missing and invalid search input before formatting

**Status:** Done for approved approach A; the user reviewed and accepted
implementation and verification Tasks 1 and 2. Task 3 records that acceptance
and the retained limits here. The implementation was subsequently committed as
`4a1ea66`.

**Original problem:** The route formatted the request value before resolving
session fallback, so an omitted `search_box` passed `None` into string
processing. It also stored the term before checking its normalized length.

**Approved behavior and delivered changes:**

- Only an omitted `search_box` falls back to the stored search term. Explicit
  blank or invalid input displays the existing length guidance with HTTP 200
  and preserves the previous search term.
- Missing or non-string candidates are rejected before formatting. String
  candidates are normalized with the existing formatter and validated against
  the inclusive 4-200 character limit before search-term storage, query
  construction, cache access or preview generation.
- Valid normalized terms are stored even when there are no matches. Existing
  Unicode and accepted-punctuation behavior, including punctuation-only input,
  is retained. Repeated `search_box` parameters still use the first value.
- Filtered-count cache keys use the effective normalized term, including session
  fallback, so different searches do not share the same fallback count entry.
- Invalid stored search values are left untouched. Rendering can still create
  the base template's existing CSRF token; invalid input does not mutate search
  state.

**References:** [search route](../../application/search_page/search_page_routes.py)
and [route regressions](../../tests/functional/test_search_page_routes.py).
The formatter, session helper, templates and query architecture were retained.
No dependencies or database migrations were added.

**Verification completed for Tasks 1 and 2:** 37 regression cases were added
for missing and invalid input, malformed session values, session preservation,
normalization and length boundaries, fallback filtering and pagination,
filtered-count isolation, and repeated parameters. The focused route,
error-page and helper checks passed 71 tests. The full unit/functional run
passed 289 tests with 13 browser tests deselected. Ruff lint, formatting checks
for both changed files, and `git diff --check` passed.

The sandbox initially prevented SQLite from opening the existing test database;
the passing checks ran outside the sandbox with the existing virtual
environment and test corpus. The full suite used a unique temporary directory
for database-construction tests. These results precede this documentation-only
update; the suites were not rerun for Task 3.

**Retained limits and manual verification:** The Chromium browser suite was
not run because permission to launch it outside the sandbox was declined.
No completed manual browser check was reported. To verify manually against
the local demo:

1. In a private window, open `/results/search` and confirm length guidance.
2. Search `bucuresti`, then remove `search_box` from the URL and confirm the
   search resumes from the session.
3. Submit an empty or three-character term and confirm guidance. Remove the
   parameter again and confirm the previous valid search resumes.
4. Filter by magazine, paginate and return to all results. Repeat a filtered
   request with `search_box` omitted; switch between terms with different
   counts and confirm fallback counts agree with explicit searches.

Automated browser verification was not run for IMP-002. The later manual search
check and orchestration work are recorded under completed IMP-005. Preview
boundaries were subsequently addressed under completed IMP-006. Self-contained
suite fixtures were subsequently completed under IMP-007; these follow-ups
required their own approval after the IMP-002 completion.

### IMP-003: Give database creation one owner and make retries safe

**Status:** Done for approved approach A; implementation reviewed, accepted and
committed as `d966721`.

**Delivered:** The CLI delegates to `build_database()`, which validates inputs,
builds the database and indexes in a unique sibling temporary directory, closes
construction connections, and publishes through a no-overwrite hard link.
Failures can be retried without leaving an incomplete destination. Base-schema
fixtures reuse the application helper, and transaction/closure scopes use
explicit nested `with` blocks. CLI errors and lifecycle regressions were added.

**References:** [CLI](../../application/cli_database/cli.py),
[builder](../../application/cli_database/cli_data_repository.py),
[database unit tests](../../tests/unit/test_unit_cli_database.py) and
[CLI functional tests](../../tests/functional/test_cli_database_commands.py).

**Last reported checks before this documentation change:** 60 database unit and
functional tests passed after the nested-context readability change, along with
Ruff lint/format and diff checks. The preceding compatibility verification
passed 252 unit/functional tests against a freshly built disposable database.
Edge had 10 passes and three unresolved UI failures while Bootstrap's CDN was
blocked by the execution sandbox. These are historical results, not fresh test
runs for this document.

**Retained limits:** Hard-link publication was verified on the local Windows
filesystem, not Linux. Full cross-browser verification remains outstanding.
The CLI still accepts only `test` and `demo`; production database provisioning
was not expanded. The SQL/ORM page-number mismatch was deliberately preserved
and remains IMP-013. None of these follow-ups is implicitly approved.

### IMP-004: Make app startup and warm-up explicit

**Status:** Done for the approved revised scope. The user accepted Tasks 1 and 2,
the fixture changes, and Task 3 verification. Task 4 records those decisions and
results here. The implementation was subsequently committed as `d31e7fd`.

**Operational requirement:** Preserve both warm-up queries during application
initialization. The user reported that first searches with many matches on the
production-sized `app.db` could take over 15 seconds, sometimes exceeding
30 seconds and losing the connection, while repeat searches were much faster.
The existing warm-up addressed that problem. Removing, deferring or replacing
those queries was therefore excluded from the accepted scope.

**Original implementation concerns:** Warm-up independently opened
`DATABASE_FOLDER/app.db`, which could differ from the database used by normal
application queries. The raw SQLite connection had no explicit closure, and
logs reported row counts without elapsed times.

**Accepted changes:**

- `run_warm_up_queries(app)` uses the application's configured `db.engine` and
  a context-managed connection, releasing it to the engine's pool after success
  or a query failure. It no longer takes a separate database filename.
- Both SQL query strings are unchanged, execute in the same order, and still
  fully fetch their result sets. Exact SQL-string parity was checked against
  the pre-change version.
- Initialization still runs warm-up synchronously for `DevelopmentConfig` and
  `ProductionConfig`, including CLI initialization under those configurations.
  `TestingConfig` and `DemoConfig` still skip automatic warm-up.
- Logs retain each completed query's row count and add its elapsed time using
  a monotonic timer. Total duration is logged on success and database failure.
  SQLAlchemy database errors are logged without aborting initialization.
- All 15 pytest fixture definitions now reside in
  [conftest.py](../../tests/conftest.py). The five moved fixtures, including
  `warm_up_app`, have brief descriptions. Their scopes and setup/cleanup behavior
  were preserved, with the CSV source path adjusted for its new location.

**References:** [application startup and warm-up](../../application/__init__.py),
[warm-up regressions](../../tests/functional/test_init_run_warm_up_queries.py),
[fixtures](../../tests/conftest.py),
[search tests](../../tests/functional/test_search_page_routes.py) and
[database-builder tests](../../tests/unit/test_unit_cli_database.py).
No dependencies, database migrations, factory-interface redesign or replacement
warm-up command were added.

**Automated verification:** 12 warm-up tests passed, covering configured-database
selection, query order and full-result row counts, release of connections after
success/failure, error logging, deterministic timing logs, and the unchanged
startup policy. The tests use small disposable databases and isolate external
services. After fixture consolidation, the full unit/functional suite passed
295 tests with 13 browser tests deselected. Ruff lint, targeted formatting
checks, fixture-location checks and `git diff --check` passed. The existing
virtual environment was reused; the full suite used the existing test corpus
and a unique temporary directory for database-construction tests.

**Task 3 local verification:** Loaded `wsgi:app` with `DevelopmentConfig`,
SimpleCache and no reloader, against the local 4,829,814,784-byte `app.db` opened
in SQLite read-only mode. Both warm-up queries completed exactly once before
initialization returned: 43,349 rows in 0.112 seconds and 516,126 rows in
3.196 seconds, for a total warm-up duration of 3.308 seconds. CLI help and
database-command help succeeded without rerunning warm-up on the loaded app.

Search requests through Flask's test client produced these results. The
application cache was cleared before each term; the repeat request reused it.

| Search term | First request after warm-up | Repeat request | Matching results |
| --- | --- | --- | --- |
| `bucuresti` | 1.469 s | 0.233 s | 51,641 |
| `trans` | 3.184 s | 0.517 s | 141,113 |

Magazine filtering, filtered and unfiltered pagination, returning to all results
and session fallback also passed. The database's size and modification time
were unchanged after verification. These test and timing results precede this
documentation-only update; no application tests or benchmarks were rerun for
Task 4.

**Remaining limitations:**

- These are local first-request-after-warm-up measurements. A cold filesystem
  cache was not established. Browser interaction, production Redis,
  Gunicorn/Nginx behavior and deployed connection timeouts were not exercised.
  The results do not guarantee latency on another machine or deployment.
- Both full-result reads remain intentional and can consume memory and delay
  startup. The user's startup logs showed about 33 seconds for one warm-up.
  Alternative warm-up queries and streaming remain separate future decisions.
  Subsequent request-time search optimization is recorded under completed
  IMP-005; its implementation preserves the startup warm-up policy.
- Warm-up still runs once per matching app initialization. The development
  reloader can initialize the app in both its initial and serving processes,
  producing two complete warm-up sequences. No reloader guard was added. For
  a single-initialization local check, use `flask --app wsgi run --no-reload`
  from the existing virtual environment.
- Configuration selection still uses process-wide `CONFIG_TYPE`; the demo
  entry point's environment mutation and a broader factory refactor remain
  outside this scope. IMP-007 subsequently added optional factory overrides and
  made the non-browser suite self-contained while preserving the warm-up policy.
- Read-only mode was a verification safeguard, not a new application default.
  Normal SQLite configuration can still create an absent configured database,
  and warm-up database errors still allow startup to continue. No new database
  existence or fail-fast policy was introduced.

For later manual verification, start with the intended configuration, confirm
both completion logs and total duration before requests are served, then time
first and repeated searches for `bucuresti` and `trans`. Also check filtering,
pagination and return to all results. Record the environment and cache state
when comparing timings.

### IMP-005: Consolidate search orchestration and reduce duplicate queries

**Status:** Done for approved approach B. The user reviewed and accepted all four
implementation tasks, reported that a manual application check looked correct,
and accepted IMP-005 as a whole. The implementation was subsequently committed
as `1f41d9f`.

**Original problem:** The route coordinated query construction, several count
caches, filtering, pagination and previews. Pagination counted again even when
the route already had a cached total. Unfiltered results had no explicit order,
and filtered sorting lacked a unique tie-breaker. Preview generation fetched
content per result, while the single-page lookup executed twice for an existing
row by calling `.first()` and then indexing the query.

**Accepted changes:**

- Task 1 defines ascending content/page ID order for unfiltered searches.
  Filtered queries replace the base order with year, issue, page number and
  unique content ID. Existing database comparison rules are preserved: text
  issue labels still sort as text, and page-number types were not changed.
- Task 2 uses one per-term summary of counts grouped by magazine name to supply
  the sidebar, overall total and filtered total. The summary counts the matching
  rows directly, following the name-based filter without an extra join back to
  magazines. Counting clears result ordering. Known totals are supplied to
  pagination with its automatic count disabled; callers without a known total
  retain automatic counting.
- The summary uses `search_counts:v1:{formatted_s_word}`, ignoring legacy count
  entries without clearing unrelated cache data. The namespace identifies the
  new entry format. The existing 300-second timeout is retained, including the
  accepted possibility of stale counts after corpus replacement; no corpus
  version was added. A single `cache.get()` distinguishes a miss (`None`) from a
  cached empty summary, and `cache.set()` refreshes expired entries.
- Task 3 loads OCR text for only the displayed page IDs in one repository query.
  Empty ID lists perform no content query. The preview formatter accepts ordered
  IDs and an ID-to-content mapping, preserving associations, display order,
  highlighting, escaping and fallback text without database or application
  context access. The existing single-page lookup also reuses its first result
  instead of querying twice. Preview-window boundary logic was retained in this
  task and subsequently corrected under IMP-006.
- Task 4 moves search-term query formatting, counts, caching, filtering,
  pagination, content loading and preview generation into the ordinary
  `get_search_results()` function. The route handles request validation,
  normalization, session state and rendering. The coordinator requires an
  application context but no HTTP request. It returns `None` for unfiltered
  searches with no matches; filtered empty searches retain their existing HTTP
  200 results page, and pagination error behavior is preserved.

**References:** [search coordinator](../../application/search_page/search_service.py),
[route](../../application/search_page/search_page_routes.py),
[repository](../../application/search_page/search_page_data_repository.py) and
[preview formatting](../../application/search_page/previews.py).
No dependencies, schema migrations, FTS matching-policy changes or startup
warm-up changes were introduced.

**Automated verification:** The final full unit/functional run passed **365
tests**, with **13 browser tests deselected**. The final focused run passed 44
selected cases. Ruff lint, targeted formatting checks and `git diff --check`
passed. The existing project virtual environment was reused. The full suite ran
outside the sandbox because SQLite could not open the existing test corpus
inside it; that corpus was opened read-only, file logging was disabled, and new
database fixtures used disposable databases and a separate temporary directory.

Coverage includes tied ordering across repeated page boundaries, consistent
summary/display/pagination totals, repeated magazine names, normalization and
session fallback, cache misses/hits/empty summaries, five-minute expiry and
refresh, legacy-key isolation, empty results and page errors, batch loading of
displayed IDs, constant query counts across tested page sizes, escaped previews,
missing-content associations, and coordinator execution without an HTTP request.
Formatter checks also run without an application context.

**Test references:** [repository and ordering](../../tests/functional/test_search_page_data_repository.py),
[cached counts](../../tests/functional/test_search_counts.py),
[preview loading](../../tests/functional/test_search_preview_loading.py),
[formatter unit tests](../../tests/unit/test_unit_search_page_previews.py),
[coordinator](../../tests/functional/test_search_service.py),
[routes](../../tests/functional/test_search_page_routes.py) and
[fixtures](../../tests/conftest.py).

**Measured query behavior:** Before IMP-005, a successful search displaying ten
results executed 24 SQL statements on count-cache misses and 22 on hits. The
completed implementation uses three on misses (one summary, one result page and
one content batch) and two on hits (result page and content batch). Synthetic
route checks verified the same constant counts at page sizes 1, 3 and 9; the
full-corpus comparison verified them with ten results per page. Empty searches
and page errors skip content reads; unfiltered no-match searches execute only
the summary query on a miss and no SQL on a hit.

**Full-corpus verification:** Compared a saved copy of the accepted Task 3 route
with the Task 4 coordinator through isolated Flask test clients. Both used the
same repository and formatter against the local 4,829,814,784-byte `app.db`
containing 516,126 content rows, opened in SQLite read-only mode. The environment
was Python 3.12.4, SQLite 3.45.3 and SimpleCache with the 300-second timeout.
The existing two-query warm-up ran once in 3.392 seconds. One priming round was
excluded, followed by three measured rounds with alternating version order.
Each version's count cache was cleared before each miss/hit request pair.

All 64 paired checks produced identical HTML, result IDs, totals and page
counts. Both versions executed three SQL statements on misses and two on hits
in every measured case. The database's size and modification time were
unchanged. The Task 3 baseline already includes stable ordering, consolidated
counts and batched previews; this comparison verifies the extraction in Task 4.

The table gives median elapsed seconds as **count-cache miss / hit**. Filtered
cases used `Tribuna poporului(1897-1912)` for `bucuresti` and
`Gazeta de Transilvania (1838-1914)` for `trans`, the magazines with the most
matches for those terms in this corpus.

| Term | View and page | Task 3 baseline | Completed Task 4 |
| --- | --- | --- | --- |
| `bucuresti` | All, page 1 | 0.424 / 0.212 | 0.424 / 0.208 |
| `bucuresti` | All, page 1000 | 0.481 / 0.247 | 0.458 / 0.243 |
| `bucuresti` | Filtered, page 1 | 0.464 / 0.255 | 0.459 / 0.253 |
| `bucuresti` | Filtered, page 100 | 0.462 / 0.256 | 0.458 / 0.257 |
| `trans` | All, page 1 | 0.989 / 0.473 | 0.986 / 0.477 |
| `trans` | All, page 1000 | 1.028 / 0.544 | 1.023 / 0.508 |
| `trans` | Filtered, page 1 | 1.249 / 0.720 | 1.232 / 0.726 |
| `trans` | Filtered, page 100 | 1.295 / 0.777 | 1.305 / 0.777 |

**Remaining limitations:**

- These are serial local measurements with a warm filesystem, after startup
  warm-up and priming. They do not establish cold-filesystem latency, production
  Redis behavior, Gunicorn/Nginx timeouts, concurrent load or performance on
  another machine. The isolated benchmark supplied a blank CSRF template token
  in both versions to allow exact HTML comparison. Browser automation was not
  run; the user separately confirmed a manual application check.
- The corpus is assumed fixed while the application runs. Cached counts can
  remain stale for up to five minutes after replacement, including when Redis
  entries survive a restart. No immediate corpus-version invalidation policy
  was added.
- Preview-window boundary correctness was subsequently addressed under IMP-006.
  IMP-007 subsequently removed the non-browser suite's demo-corpus dependency.
  IMP-013 still owns page-number types and schema
  ownership; natural issue sorting was not introduced. Existing startup warm-up
  and its retained resource/cold-start limits remain as recorded under IMP-004. None of these
  follow-ups is implicitly approved by completing IMP-005.
- Raw benchmark scripts and samples are local ignored artifacts under
  `instance/.pytest_cache`; the table above records their results in this
  document. The application tests and benchmarks precede this acceptance update
  and were not rerun for this documentation-only change.

### IMP-006: Make preview window boundaries safe

**Status:** Done for approved approach B, including the separately approved
Unicode-coordinate task. The user accepted Tasks 1 and 2, reviewed Task 3,
reported that a manual application check looked correct, and accepted IMP-006
as a whole. The implementation remains uncommitted; staging and committing are
reserved for the user.

**Original problem:** Preview boundaries could raise `IndexError` when the end
scan read `content[len(content)]`. Other paths returned endpoints beyond the
page or let the backward scan reach `-1`, producing a misleading final-character
fragment. Existing tests accepted some oversized endpoints. Matching also used
positions from a lowercased copy directly against source text and assumed every
match had the query's character count. Unicode lowercase expansion, such as
`İ` becoming `i` plus a combining dot, shifted highlights and could cause a
preview crash after a long prefix.

**Accepted changes:**

- Task 1 introduces explicit half-open source match spans, retaining the
  existing diacritic translation and whole-string `.lower()` matching rules.
  Lowercase expansions are mapped back to source characters; when content
  length is preserved, matching uses the direct positions without an extra
  offset map. Searching advances by the normalized term length, while variant
  extraction and preview windows use each actual source start and end. The
  existing start-index helper remains as a wrapper over the spans.
- Task 2 replaces separate edge branches with bounded scans. Initial windows
  are clamped to the page, and scans check limits before indexing. For valid
  source spans and nonnegative integer context, every window satisfies
  `0 <= start <= match_start < match_end <= end <= len(content)`.
  Ends are exclusive. Tests that previously accepted oversized ends now require
  bounded windows, and the omission-marker docstring was corrected.
- The approved context policy remains approximately 200 characters on each
  side of a match, extended to complete words using the existing `isalnum()`
  rule, even for long unbroken OCR words. Leading punctuation handling remains
  close to the previous behavior: `(darwin)` still becomes `[...] darwin)`.
  Separators are skipped only outside the actual match, so searching for
  `-darwin` retains and highlights its dash. Escaping, omission markup, fallback
  text and the existing interval merger are retained.
- Task 3 adds 15 integration cases through real FTS5 searches, orchestration,
  batched OCR loading, formatting and rendered HTML. Disposable fixture FTS
  token characters now match the client configuration. Task 3 changed tests
  only; production-file fingerprints were unchanged during that task.

**References:** [preview formatter](../../application/search_page/previews.py),
[unit regressions](../../tests/unit/test_unit_search_page_previews.py),
[Unicode route regressions](../../tests/functional/test_search_preview_loading.py),
[complete pipeline tests](../../tests/functional/test_search_preview_pipeline.py),
[existing corpus preview tests](../../tests/functional/test_search_page_previews.py)
and [fixtures](../../tests/conftest.py).
No dependencies, schema migrations, FTS matching-policy changes, cache-policy
changes or startup warm-up changes were introduced.

**Automated and manual verification:** The final full unit/functional run passed
**441 tests**, with **13 browser tests deselected**. The new integration file
passed all 15 cases. The Task 2 preview unit run passed 155 cases, including
750 generated combinations of surrounding text and context lengths. Coverage
includes exact page edges, word extension at both edges, zero context, Unicode
expansion in content and terms, source-length differences, punctuation, merged
windows, whitespace normalization, escaping, session fallback, pagination,
filtering and preview/result associations. Successful pipeline searches retain
the IMP-005 query counts: three SQL statements on summary-cache misses and two
on hits; page errors skip OCR loading. Ruff lint, targeted formatting checks and
`git diff --check` passed.

The existing project virtual environment was reused. The full suite ran outside
the sandbox because SQLite could not open the existing test corpus inside it;
that corpus was opened read-only, file logging was disabled, and new database
fixtures used disposable databases and a separate temporary directory. The user
subsequently confirmed that manual checking looked correct. Browser automation
was not run. These application checks precede this acceptance update and were
not rerun for the documentation-only change.

**Compatibility verification:** Compared the formatter at pre-IMP-006 commit
`1f41d9f` with the accepted implementation against the local 4,829,814,784-byte
`app.db`, containing 516,126 content rows and opened in SQLite read-only mode.
For each of `bucuresti`, `trans`, `darwin` and `andrei mocioni`, sampled ten
ordered results at five evenly spaced offsets, deduplicating within each term.
All **200 sampled term/page pairs** produced identical preview HTML, and the
current windows satisfied the bounds/full-match assertions. Separate targeted
examples confirmed corrections for crashes at the exact right edge, during
extension into the final word, and after a long Unicode prefix, as well as the
bad left-edge fragment and loss of searched punctuation. The corpus size and
modification time were unchanged.
This verifies the sample, not equivalence across every corpus page.

**Formatting performance:** Python 3.12.4 and SQLite 3.45.3 on the local machine.
OCR was loaded into memory before timing. Both formatters were primed and used
200-character context; seven measured rounds alternated their execution order.
The corpus sample ran in twenty batches of ten pages. Each synthetic stress
case used a ten-page batch. Comparative inputs produced identical output in
both versions. Values below are median cycle durations normalized to ten pages,
in milliseconds; they exclude SQL, startup, caches, HTTP and Jinja rendering.

| Formatting sample | Before IMP-006 | Completed IMP-006 |
| --- | ---: | ---: |
| Compatible corpus sample | 10.29 ms | 10.23 ms |
| Many ASCII matches | 28.45 ms | 28.03 ms |
| Unicode expansion after the preview window | 6.16 ms | 11.43 ms |

**Remaining limitations:**

- Unicode expansion requires a position map proportional to the normalized page
  length. The Unicode stress case measured about 1.85 times the old formatting
  cost, an extra 5.27 ms per ten pages. The ordinary sample and many-match case
  were comparable; these serial local measurements do not establish production
  latency, concurrent-load behavior or performance on another machine.
- Whole-word extension remains unbounded by design, so long OCR tokens can
  exceed the configured context length substantially. Punctuation handling
  follows the retained character-based rule, rather than a new linguistic word
  or punctuation model.
- General interval hardening was explicitly excluded. The retained merger can
  shrink a nested arbitrary interval: `[[0, 10], [2, 4], [8, 12]]` becomes
  `[[0, 4], [8, 12]]`. The normal preview producer supplies ordered windows with
  nondecreasing ends. Handling arbitrary nested/unsorted intervals, malformed
  spans or negative/invalid context values requires separate scope and approval.
- Existing translation and lowercasing semantics remain; broader Unicode
  equivalence, case folding and alignment of all FTS token behavior with preview
  substring matching were not introduced.
- The non-browser suite's corpus dependency was subsequently removed under
  completed IMP-007. During IMP-006, browser automation and exhaustive full-corpus
  comparison were not performed; the user-reported manual check and sampled
  comparison are recorded above.
- Raw benchmark code, baseline copy and JSON results remain local ignored
  artifacts under `instance/.pytest_cache/imp006-task3-verification/`. The table
  above preserves the results in this document. Neither those benchmarks nor the
  application suite was rerun for this documentation-only acceptance update.

### IMP-007: Make the fast test suite self-contained

**Status:** Done. The user reviewed and accepted all four steps and IMP-007 as
a whole. The implementation remains uncommitted; staging and committing are
reserved for the user.

**Original problem and evidence:** [README.md](../../README.md) and
[CI](../../.github/workflows/build_lint_test_app.yml) required creating `test.db`
before the suite. The default development entry point supplied the demo corpus
even when the output file is named `test.db`. The original app/client fixtures in
[conftest.py](../../tests/conftest.py) opened the configured prebuilt database;
[search repository tests](../../tests/functional/test_search_page_data_repository.py)
originally depended on corpus-specific IDs, links and counts. Database
construction unit fixtures already use temporary databases, so that part is
complete.

**Accepted approach:** Python row definitions beside the fixtures in
`tests/conftest.py` provide a general temporary corpus for the older tests while
retaining the existing specialized search fixtures. Tests that only need plain
text, configuration or request/session state use those inputs directly. Real
SQLite/FTS behavior and the existing schema helpers are retained.

**Completed and accepted steps:**

1. Add optional factory configuration overrides and the small temporary corpus.
2. Migrate home and repository tests to explicit test data and expectations.
3. Migrate route tests and remove unnecessary database dependencies.
4. Verify the non-browser suite without a prepared database or demo CSV inputs,
   then update README and CI. Browser-test database preparation remains separate.

**Accepted implementation:** The optional `init_app(config_overrides=None)`
argument is applied after selecting configuration and before initializing
extensions. Existing no-argument callers and the IMP-004 warm-up policy remain
unchanged. New module-scoped `test_corpus_app` and `test_corpus_client` fixtures
use a temporary database with two fictional magazines, three years, four issues
and five short content pages. They use the application's schema, summary-table
and FTS helpers, select TestingConfig, configure an isolated in-memory cache,
avoid application file logging, and release sessions/engines at teardown.

Step 2 migrated the home and search repository tests onto the small corpus.
Step 3 migrated the remaining non-browser routes and removed unnecessary
database dependencies. Specialized search fixtures remain unchanged. Step 4
verified independence from prepared databases and demo inputs, and updated
README/CI to prepare a database only for browser tests.
There are no dependency, schema, browser-fixture or CI changes in Step 1.

**Step 1 references:** [factory](../../application/__init__.py),
[fixtures](../../tests/conftest.py),
[configuration checks](../../tests/functional/test_init_app_configuration.py) and
[corpus checks](../../tests/functional/test_corpus.py).

**Step 1 focused verification:** All 24 selected cases passed: 12 new factory
and corpus checks plus 12 existing warm-up cases. Checks cover override timing
for database/cache/logging, default callers, warm-up policy, fixture relationships,
derived summaries, FTS matching, metadata/content association and rendered
home/details/search pages. These cases use temporary data and do not require
the existing corpus. Targeted Ruff lint and formatting checks passed.

**Step 1 compatibility verification:** The full non-browser suite passed
**463 tests**, with **13 browser tests deselected**, in 118.66 seconds. The
sandboxed attempt stopped at a legacy corpus test because SQLite could not open
the existing database; the authorized outside-sandbox run passed with that
corpus opened read-only, file logging disabled, and a private pytest temporary
directory. The existing database's size and modification time were unchanged.
Documentation links and whitespace checks passed. Browser execution, test
migration and the final demonstration without demo inputs remain outside Step 1.
No dependencies were changed and no files were staged or committed. The user
subsequently accepted Step 1.

**Step 2:** Implemented and accepted by the user.
[Home repository tests](../../tests/unit/test_unit_home_bp.py) and
[search repository tests](../../tests/functional/test_search_page_data_repository.py)
now use `test_corpus_client` instead of the legacy corpus-dependent client.
Expected names, summaries, full joined metadata and content are specified
directly from the fictional corpus. Complete-list assertions replace loop-only
checks that could pass with empty or incomplete results. Both magazines and an
unknown filter are covered. Pagination uses four matches with three per page
to verify a partial last page and the first out-of-range page, while retaining
small and oversized page-size requests. The existing specialized ordering and
batch-loading tests, fixture definitions and application code are unchanged
in Step 2.

**Step 2 focused verification:** All 66 selected cases passed: 21 home repository
cases, 40 search repository cases and five corpus checks. The configured
external test-database URI pointed to an unavailable read-only path throughout
this run, demonstrating that these files use temporary data. No existing
database was moved, removed or recreated. Targeted Ruff lint and formatting
checks passed.

**Step 2 compatibility verification:** The full non-browser suite passed
**467 tests**, with **13 browser tests deselected**, in 119.30 seconds. This run
used the existing legacy corpus read-only outside the sandbox, with file logging
disabled and a private pytest temporary directory. Its size and modification time
were unchanged. Documentation links and whitespace checks passed. Browser tests
were not run, and Steps 3-4 were unstarted at that checkpoint. No files were
staged or committed. The user subsequently accepted Step 2.

**Step 3:** Implemented and accepted by the user. Home, error-page and search
route tests now use the small corpus,
including the fresh-client/session/cache isolation provided by `search_client`.
Assertions use the fictional names, counts and previews, with explicit expected
status codes for session fallback. Small configured page sizes retain first,
middle, last and out-of-range pagination coverage. A misspelled home-test URL
(`/megazine_details`) was corrected to `/magazine_details`, so invalid-ID checks
now exercise the intended route instead of an unknown URL.

The legacy corpus-dependent `test_client` fixture is removed. Preview-formatting
checks use plain text and page-ID mappings without app or database context.
Session-helper checks use a minimal Flask request context without extensions.
CSV reader/import checks use their small test files directly or the existing
`database_sources` fixture. `test_cli_app` retains module scope and uses an
in-memory ORM configuration plus a temporary output directory; its commands
continue exercising real database creation/removal in temporary files. Existing
fixture scopes are preserved; temporary app fixtures release caches, sessions
and engines at teardown. There are no
application, dependency, browser-fixture, README or CI changes in Step 3.

**Step 3 focused verification:** All 147 affected route, preview, session-helper,
CSV/import and CLI command cases passed with the external test-database URI
pointing to an unavailable read-only path. Targeted Ruff lint and formatting
checks passed. At that checkpoint, the broader missing-database/demo-input
demonstration and documentation/CI setup changes remained Step 4.

**Step 3 compatibility verification:** The full non-browser suite passed
**468 tests**, with **13 browser tests deselected**, in 119.40 seconds inside the
sandbox. The external test-database URI pointed to an unavailable read-only
path for the entire run, and that file remained absent. The existing `test.db`
was not moved or recreated; its size and modification time were unchanged.
Documentation links and whitespace checks passed. No dependencies were changed,
and no files were staged or committed. Browser execution and Step 4 were
unstarted at that checkpoint. The user subsequently accepted Step 3, including
the naming follow-up to `test_corpus_app`, `test_corpus_client` and
`test_corpus.py`; that follow-up changed names/docstrings only and passed
137 affected checks.

**Step 4:** Implemented and accepted by the user. README documents the
self-contained non-browser command and coverage command separately from browser
preparation. CI runs unit/functional tests before creating `test.db`. The browser
preparation step explicitly uses `flask --app wsgi_demo database create test`,
selecting demo inputs independently of the output database's name. Existing
browser journeys, their three-browser CI selection and application code are
unchanged in this step. No dependencies or browsers were installed.

**Step 4 independent verification:** Copied the current application, templates,
static assets, tests and required root configuration into an isolated source
directory. The copy omitted `instance`, prepared databases, the entire
`application/cli_database/create_database_files` directory and local dotenv
files. All five small test CSV files were retained. Imports were verified to
resolve to the copy, and project database environment overrides were absent.
Using the existing project virtual environment, the non-browser suite passed
**468 tests**, with **13 browser tests deselected**, in 151.79 seconds inside
the sandbox. No database appeared in that source copy, and the demo-input
directory remained absent afterwards. Test-created databases used a separate
private pytest temporary directory. Dotenv loading and application file logging
were disabled only for verification to avoid parent-directory configuration.

**Step 4 browser preparation check:** In a separate disposable source copy,
restored the demo CSV inputs and started without a database. The documented
`wsgi_demo` command created `test.db`, then all **13 existing Chromium tests**
passed in 17.41 seconds outside the sandbox, with that generated database opened
read-only and its size/modification time unchanged. The seven original database
and demo CSV files also retained their recorded sizes and modification times.

**Verification limits and setup corrections:** The initial isolated attempt
mistakenly left cleared environment variables as empty strings, causing four
factory configuration failures. Removing those variables correctly produced
the passing run without application/test changes. The sandboxed browser check
passed ten cases but failed three Bootstrap collapse cases; the page loads that
JavaScript from an external CDN. Windows account permissions prevented reuse of
the sandbox-owned copy outside the sandbox. A fresh copy created by the outside
process passed all 13 cases. Linux GitHub Actions, Python 3.10, Firefox and WebKit
were not executed locally. This is local verification, not a remote CI result.

Project-wide Ruff lint, workflow command/order checks, documentation links and
whitespace checks passed. Verification artifacts are ignored under
`instance/.pytest_cache/imp007-step4-*`. No original data files were moved,
removed or recreated, and no files were staged or committed. The application
checks above precede this acceptance update and were not rerun for this
documentation-only change.

### IMP-008: Wait for browser-test server readiness

**Status:** Done for the approved smaller solution. The user reviewed and
accepted IMP-008. The implementation remains uncommitted; staging and committing
are reserved for the user.

**Original problem:** The module-scoped `start_app_server()` fixture started
Flask and slept for one second before yielding its URL. Readiness depended on
machine speed rather than the server's actual state.

**Accepted changes:** The existing fixture continues to launch `flask run`,
use port 5001 by default (with the existing `FLASK_RUN_PORT` override), select
TestingConfig and yield a URL string. A direct standard-library HTTP check
replaces the fixed delay. Connection errors and request timeouts are retried
within a monotonic 30-second deadline, with approximately 100 ms polling and
requests capped at one second or the remaining budget. HTTP 200 permits tests
to start; any other HTTP status fails setup immediately. Child exit and deadline
expiry produce short setup errors. A `finally` block covers readiness failure
and normal teardown, with a five-second termination wait followed by kill and
a second bounded wait if necessary. The change is contained in the existing
fixture; application behavior and dependencies are unchanged.

**References:** [server and unit-test fixtures](../../tests/conftest.py),
[focused fixture tests](../../tests/unit/test_unit_browser_server.py) and
[existing browser journeys](../../tests/end-to-end/test_e2e.py).

**Verification:** During implementation, all **10 focused fixture tests** and
all **13 existing Chromium end-to-end tests** passed. Coverage includes immediate
readiness, retry after connection failure, early child exit, startup timeout,
immediate failure for non-200 responses, cleanup after failure, kill escalation,
request-budget limits and a response arriving after the deadline. The browser
run passed outside the sandbox in 19.84 seconds; the sandboxed attempt encountered
SQLite access errors and timed out during readiness. The existing corpus was
opened read-only, with unchanged size and modification time. Application file
logging and dotenv loading were disabled only for verification. Targeted Ruff
lint/format and whitespace checks passed. These checks precede this acceptance
update; application tests were not rerun for this documentation-only change.

**Retained limits:** The fixture serves only the 13 browser tests in one module,
sharing one server across the configured three-browser run. Fixed-port conflicts
and the possibility of contacting another application already using that port
remain; concurrent commands are optional in the user's workflow. Other browsers,
the full non-browser suite and concurrent commands were not exercised for this
smaller change. Non-browser corpus independence was subsequently completed under
IMP-007. The superseded automatic-port plan was removed after consolidating the
accepted outcome here.

### IMP-009: Separate frontend source from installed build dependencies

**Status:** Done. The user reviewed and accepted all three tasks and IMP-009
as a whole, including the CI consistency check. The IMP-009 implementation was
subsequently committed as `169b354`.

**Original problem and evidence:** At the baseline, Git tracked 500 files under
`application/static/node_modules`. The
[npm manifest](../../frontend/package.json) had no CSS build script, while
[main.scss](../../frontend/sass/main.scss) imported Bootstrap from that directory.
[Dockerfile](../../Dockerfile) used `COPY . .`, and
[.dockerignore](../../.dockerignore) did not exclude these installed packages.

**Approved approach:** Retain Sass and commit the compiled CSS. Keep frontend
source and package definitions outside Flask's static directory, ignore installed
packages, and verify in CI that the compiled CSS matches its source. Preserve
appearance rather than identical CSS bytes, and omit production source maps.

**Task 1:** Implemented and accepted by the user. Dart Sass 1.97.3 is locked;
explicit build/watch commands generate compressed CSS without source maps.
Bootstrap was retained at 5.3.2 for IMP-009. Clean installation, repeatable builds,
watch rebuilds, invalid-source rejection, 12 Chromium appearance checks and five
existing corpus checks passed. Layout and computed styles matched; one screenshot differed in
34 pixels by at most 2/255 per color channel. CDN icons and other browsers were
excluded from that comparison. Bootstrap's Sass deprecation warnings remain.

**Task 2:** Implemented and accepted by the user. The package files and Sass
source now live under `frontend/`; the build/watch commands keep their output at
`application/static/css/main.min.css`. All 500 installed package files were moved
out of their old tracked location into ignored `frontend/node_modules/`. At acceptance, Git
showed their old paths as unstaged deletions. The lockfile is unchanged
from accepted Task 1. Git ignores installed Node packages; Docker excludes the
entire frontend build directory and all `node_modules` directories. Bootstrap's
full license notice is retained in
[bootstrap-LICENSE.txt](../../application/static/licenses/bootstrap-LICENSE.txt).

**Task 2 verification:** A clean `npm --prefix frontend ci` and the relocated
build passed with Bootstrap 5.3.2 and Sass 1.97.3. The compiled CSS is byte-for-byte
identical to accepted Task 1. Watch-mode rebuild and restoration passed in a
disposable copy with the new directory layout. Nine temporary asset checks and
the five existing corpus checks passed: CSS and the complete license are served,
while old package, dependency and Sass URLs return 404. Git ignore checks and
whitespace checks passed; the Git index is unchanged. Docker's daemon was
unavailable, including outside the sandbox with isolated Docker configuration,
so Docker image/context behavior was not executed. Browser automation was not
rerun for this relocation; the CSS bytes and public stylesheet URL are unchanged.
Verification artifacts remain ignored under `instance/.pytest_cache/imp009-task2/`.

**Task 3:** Implemented and accepted by the user. The existing
[CI workflow](../../.github/workflows/build_lint_test_app.yml) now sets up Node.js
24, caches npm downloads using `frontend/package-lock.json`, installs the locked
frontend dependencies and checks the compiled CSS before Python setup. It copies
the checkout's CSS to runner temporary storage, rebuilds it and rejects differing
bytes with a short message explaining how to regenerate it. Missing CSS and Sass
compilation errors also fail the step. The existing Python and browser-test steps
are unchanged. [README](../../README.md#editing-stylesheets) documents installation,
editing, build/watch commands, generated-file review, source-map policy, build
errors, dependency/license handling, CI behavior and manual appearance checks.

**Task 3 verification:** Executed the actual CI shell block locally in disposable
copies using Node.js 24.15.0, npm 8.1.2 and Git Bash on Windows. Clean locked
installation and fresh/restored CSS passed. Stale CSS, a Sass change without a
matching rebuild, invalid Sass and missing committed CSS were all rejected.
Generated CSS remains byte-for-byte identical to accepted Tasks 1-2, and the
lockfile is unchanged. An isolated source copy omitted `frontend/`, demo CSV
inputs and prepared databases, and removed Node/npm from PATH. All 15 focused
runtime/corpus checks passed with fixture-created temporary SQLite data; they
verify the copied app imports, rendered pages/search, CSS/license delivery and
the absence of public build inputs. Documentation links and whitespace checks
passed, and the Git index is unchanged. Verification scripts, logs and summaries
remain ignored under `instance/.pytest_cache/imp009-task3/`.

**Verification limits:** GitHub Actions on Ubuntu, its setup/cache actions and
its bundled npm version were not executed remotely. Docker image/context
execution remains unverified; Task 2 found the Docker daemon unavailable. Browser
automation and the full Python suite were not rerun for Task 3; CSS bytes and its
public URL remain unchanged, and the Task 1 Chromium comparison is recorded above.
Bootstrap was at 5.3.2 during IMP-009, with its existing Sass deprecation warnings.

**Separate follow-up:** The Bootstrap 5.3.9 upgrade is outside completed IMP-009
and is recorded below.

**Acceptance update:** This documentation-only change records the user's final
acceptance, including the CI addition. Documentation links, status consistency
and whitespace were checked. The application, browser, build and CI checks
recorded above precede this update and were not rerun. Their verification
limits remain unchanged. No files were staged or committed.

**Bootstrap 5.3.9 follow-up:** Implemented and ready for human review, following
the user's separate authorization to update Bootstrap and the CDN JavaScript.
The npm manifest now pins Bootstrap exactly to 5.3.9, and the lockfile records
the matching package. Sass remains at 1.97.3; no other package entries changed.
The custom Sass source is unchanged, and the committed CSS was regenerated.
The template's CDN bundle URL and integrity value now match Bootstrap 5.3.9's
[official CDN snippet](https://getbootstrap.com/docs/5.3/getting-started/download/).
The distributed license notice was refreshed from the new package, and README
now records the current Bootstrap version.

**Upgrade verification:** All 468 non-browser tests passed, with 13 browser cases
deselected. In an isolated source copy, all 13 existing Chromium journeys plus
two temporary desktop/mobile upgrade checks passed. The added checks verify
that the actual CDN JavaScript executes as version 5.3.9 with integrity checking
enabled, the updated CSS is served, custom highlight padding/color remain,
collapse controls work, pagination navigates, and result columns respond to the
viewport width. Browser data was prepared from copied demo inputs and opened
read-only for the checks, with unchanged database size and modification time.
Existing project databases were not used for the browser checks.

A clean locked install and repeated build passed with Node.js 24.15.0/npm 8.1.2
in a disposable copy. The actual CI CSS comparison step passed. The live CDN
bundle matched the npm bundle byte-for-byte, and its SHA-384 integrity value was
verified. The distributed license matches the installed package. Documentation
links and whitespace checks passed; the Git index is unchanged. Verification
artifacts are ignored under `instance/.pytest_cache/bootstrap-5.3.9/`.

**Upgrade limits:** Chromium was the only installed browser; Firefox and WebKit
were not installed or run. Remote GitHub Actions and a Docker image build were
not executed. Bootstrap's Sass deprecation warnings remain. The upgrade remains
uncommitted, with staging and committing reserved for the user.

### IMP-010: Decide how to distribute the full demo corpus

**Status:** Done by explicit user decision. Keep the existing design unchanged;
no implementation is needed for this item.

**Original concern:** The tracked
[magazine_content.csv](../../application/cli_database/create_database_files/magazine_content.csv)
is 65,129,143 bytes at the baseline. The four demo CSVs are included in source
checkouts and, through [Dockerfile](../../Dockerfile)'s broad copy, in the Docker
build context and image.

**Accepted decision:** Retain the full current two-magazine corpus as tracked,
uncompressed CSVs at their existing paths. A fresh clone continues to provide
the complete demo input without a separate data download, and the existing
browser tests and CI continue to use that corpus. Docker packaging also remains
unchanged: no exclusion of the demo inputs is requested, even though production
uses a separately supplied database. The user accepts the existing checkout
and Docker packaging cost to keep the current distribution and workflows.

**Verification:** This is a documentation-only resolution. The status overview
and completed entry record the decision; application code, data, Docker files
and CI are unchanged. Documentation links and whitespace were checked.
Application tests and Docker builds were not rerun because no behavior changed.

### IMP-011: Separate runtime dependencies from development tools

**Original problem and evidence:** [requirements.txt](../../requirements.txt)
combined application libraries with Ruff, pytest-cov and pytest-playwright.
[Dockerfile](../../Dockerfile) installed that file for the production image,
then installed unpinned Gunicorn separately; CI also installed unpinned Ruff
and pytest before installing the requirements file.

**Approved approach:** Use three pip requirements files. Keep shared runtime
dependencies and their existing pins in `requirements.txt`.
[requirements-dev.txt](../../requirements-dev.txt) includes runtime requirements
and the existing development tools, with explicit `pytest==8.4.2`.
[requirements-prod.txt](../../requirements-prod.txt) includes runtime requirements
and `gunicorn==27.0.1`, matching the version the user reported from production
with Python 3.12.16. Existing package pins, application behavior, Python versions
and the IMP-010 corpus distribution decision are preserved.

**Status:** Done. The user reviewed and accepted IMP-011. Staging and committing
remain reserved for the user.

**Delivered:** Docker copies both required manifests before installing
production requirements, replacing its separate unpinned Gunicorn installation.
[.dockerignore](../../.dockerignore) excludes local `venv/` and `.venv/` directories
so the broad source copy cannot carry their installed development tools into the
image. The demo CSVs remain included, as decided under IMP-010. CI installs
development requirements without the duplicate Ruff/pytest installation; its
Python version, frontend checks and browser journeys are unchanged.
[README](../../README.md#demo-app-installation-instructions) describes the three
installation paths, development setup and the limits of installing into an
existing environment. Application code and test definitions are unchanged.

**Fresh Windows verification:** Created separate disposable runtime and
development environments using the existing project's Python 3.12.4 interpreter.
Both installs and `pip check` passed. The runtime environment passed seven
application checks covering home, details, search, pagination, filtering and CSS,
with pytest, coverage, Playwright and Ruff absent. The development environment
passed all **468 non-browser tests**, with **13 browser tests deselected**, in
143.06 seconds, and project-wide Ruff lint passed. Tests used an isolated source
copy without prepared databases, demo CSV inputs or dotenv files; fixtures
supplied temporary data.

**Browser verification:** In a separate source copy with copied demo CSVs, the
documented `flask --app wsgi_demo database create test` command built the browser
database. All **13 existing browser tests** passed in 12.08 seconds using the
fresh development environment and already installed Google Chrome through
Playwright's Chromium channel selection. The generated database was opened
read-only for the passing run and retained its size and modification time.
No browser was downloaded or installed.

**Linux production verification:** Docker's daemon was unavailable both inside
and outside the sandbox. Ubuntu WSL provided Python 3.10.12, where a fresh,
separate production environment installed Gunicorn 27.0.1 and passed `pip check`.
Seven application checks passed using ProductionConfig, a disposable Redis
process and temporary SQLite data, with development tools absent. The actual
`wsgi:app` entry point also passed three HTTP checks for home, details and search
under Gunicorn with five workers and Redis caching. The database was opened
read-only and retained its size and modification time. The verification server
and Redis process were stopped afterwards.

**Consistency and preservation checks:** All 13 existing requirement pins and
the Windows-only `pywin32` marker were preserved across the split. Installation
reports verified the requested pins and development-tool exclusion; Docker/CI
manifest wiring, documentation links and whitespace checks passed. Original
database and CSV sizes/modification times and the Git index hash are unchanged.
Ignored verification scripts, installation reports and logs are under
`instance/.pytest_cache/imp011-20261228-135056/`; Linux environments remain in
the disposable `/tmp/darwin-imp011-hmyfgi_q/` directory in Ubuntu WSL.

**Verification limits and setup corrections:** No Docker image was built, and
Linux production startup was checked on Python 3.10.12 rather than production's
reported 3.12.16. An additional Linux development-suite run was declined and
was not performed; remote GitHub Actions was not executed. The Chromium download
was declined, so the passing browser run used installed Chrome; bundled
Chromium, Firefox and WebKit were not exercised. Initial checks encountered
sandbox network restrictions, an older temporary Linux pip without installation
report support, a copied verification database and an incorrect PowerShell
database-URI expression. Installation was retried outside the sandbox, pip was
updated only in the temporary Linux environment, and the temporary verification
scripts were corrected before the passing runs. No project virtual-environment
packages were changed. Indirect dependencies remain unlocked. No files were
staged or committed during implementation.

**Acceptance update:** The user reviewed and accepted the implementation. This
documentation-only update marks IMP-011 Done in the overview and moves its entry
to completed improvements, preserving the recorded verification and limits.
Documentation links, status consistency and whitespace were checked. Application
tests and Docker builds were not rerun for this acceptance update. No files were
staged or committed.

### IMP-012: Test the Python version used in deployment

**Original problem and evidence:**
[CI](../../.github/workflows/build_lint_test_app.yml) selected Python 3.10,
while [Dockerfile](../../Dockerfile) uses Python 3.12. A passing CI run on 3.10
therefore did not directly validate the deployment interpreter. Ruff separately
targeted Python 3.11, and README did not specify the supported Python series.

**Approved policy:** Python 3.12 is the minimum supported version, with CI testing
one version from the 3.12 series to match Docker. Exact patch versions may differ.
Production was reported by the user as Python 3.12.16 during IMP-011.

**Status:** Done. The user reviewed and accepted IMP-012, including the minimal
README note and preservation of its original commands.

**Delivered:** CI's setup step selects `python-version: "3.12"`, and
[ruff.toml](../../ruff.toml) targets `py312`.
[README](../../README.md#demo-app-installation-instructions) notes the minimum
supported Python version of 3.12 and retains all original commands, as requested
by the user during review. Docker already matches the policy and is unchanged. The
existing setup-python action version, dependency pins and CI test sequence
are preserved.

**Verification:** Test execution was intentionally deferred to the user in CI,
as requested. No local tests, lint runs, dependency installations or Docker builds
were performed for this implementation. Static review confirmed the CI/Ruff
version settings, retained workflow sequence and documentation links; whitespace
checks passed. No Python 3.12 CI result was provided at acceptance. Matching the
Python series does not establish exact patch, dependency or Docker-image parity.
No files were staged or committed during implementation.

**Acceptance update:** This documentation-only update marks IMP-012 Done in the
overview and moves its entry to completed improvements. Documentation links,
status consistency and whitespace were checked. Tests and lint were not run,
as requested; the recorded verification limits are preserved. Staging and
committing remain reserved for the user.
