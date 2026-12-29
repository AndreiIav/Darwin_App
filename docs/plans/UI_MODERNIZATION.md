# Heritage Lib — UI modernization

**Completed.** The user accepted all five phases and the new favicon.

## Objective

Give Heritage Lib the visual identity of a historical research library. Make
it easier to search, scan the magazine directory and read highlighted passages
while preserving the application's behavior.

The approved **Digital Archive** homepage and results mockups establish the
visual direction. Refine spacing, type sizes and proportions against real
content. Titles, dates, counts and excerpts in the mockups are illustrative.
Continue to render the data supplied by the application.

## Design direction

| Element | Approved direction |
| --- | --- |
| Identity | Heritage Lib wordmark, open-book icon and fine burgundy rules |
| Palette | Warm ivory `#FCF8F0`, near-black text `#211C19`, burgundy accent `#800020` |
| Secondary text and highlights | Muted brown-grey text and soft golden-yellow search highlights |
| Typography | Source Serif 4 for headings and search previews, Source Sans 3 for interface and body text |
| Fonts | Locally served WOFF2 files with licenses, Romanian character coverage and readable fallbacks |
| Illustration | Burgundy engraving of stacked publications beside the homepage search area |
| Frontend | Existing Bootstrap 5.3.9, Bootstrap Icons, Sass and Jinja templates |

## Scope and safeguards

- Preserve the Flask architecture, routes, request parameters, database
  schema, stored data, caching and session behavior.
- Preserve search normalization, validation, FTS5 matching, counts, ordering,
  filtering and pagination. Keep OCR escaping, preview generation and match
  boundaries intact. See [IMP-001, IMP-002, IMP-005 and IMP-006](IMPROVEMENTS.md).
- Retain the current Python and npm dependency versions and the existing CDN
  delivery of Bootstrap JavaScript and Bootstrap Icons. Serve the new fonts
  and illustration from the application's static directory.
- Follow IMP-009 and the [stylesheet workflow](../../README.md#editing-stylesheets).
  Edit [main.scss](../../frontend/sass/main.scss) and regenerate
  [main.min.css](../../application/static/css/main.min.css) with
  `npm --prefix frontend run build:css`. Review source and output together.
- Update affected tests in each phase. Preserve coverage of user actions,
  destinations and displayed content when wording or markup changes.

## Schedule and review process

| Phase | Deliverable | Difficulty | Estimated effort | Status |
| --- | --- | --- | --- | --- |
| 1 | Visual foundation and navigation | Medium | 2–3 hours | Done |
| 2 | Homepage | Medium | 2–3 hours | Done |
| 3 | Search results | Medium–high | 3–5 hours | Done |
| 4 | Magazine details and remaining pages | Low–medium | 2–3 hours | Done |
| 5 | Final verification and refinement | Medium | 2–3 hours | Done |

The original estimate was **11–17 hours**, excluding review cycles.

The user authorized and accepted each phase separately under the
[working agreement](../../AGENTS.md). Staging and committing remain with the user.

## Phase 1 — Visual foundation and navigation

**Accepted by the user.** The [shared template](../../application/templates/base.html)
now displays the Heritage Lib wordmark, open-book icon and responsive Home
and About navigation. The shared Sass defines the palette, typography, spacing,
content widths, controls and keyboard focus. Long links and pagination can wrap
on small screens. Source Serif 4 and Source Sans 3 are served locally with
their licenses. Phase 1 prepared the [engraving](../../application/static/images/publications.webp)
as a standalone transparent WebP for the homepage.

**Verification at acceptance.** All 468 unit and functional tests and 14
Chrome browser tests passed. Ruff, whitespace checks and two identical
stylesheet builds passed. Chrome checks at seven widths from 320 to 1366
pixels confirmed the navigation fit. The local fonts rendered Romanian
characters, including both comma and cedilla forms. Browser checks used
read-only databases. Firefox and WebKit were not run. Bootstrap Sass
deprecation warnings and the pre-existing missing `static/js/js.js` request
remained.

## Phase 2 — Homepage

**Accepted by the user.** The [homepage](../../application/home/templates/home_page.html)
pairs a labelled search field with its button and keeps the guidance visible
while typing. On wide screens the engraving sits beside the search area.
The two-column directory preserves query order from left to right across
each row. Titles wrap and link directly to the existing details URLs in
new tabs. Below 768px the directory uses one column and the engraving is
hidden. Below 360px the magnifying glass is hidden to fit the placeholder.

| Element | Approved wording |
| --- | --- |
| Main heading | Search the magazine archive |
| Search placeholder | Enter a word or phrase |
| Button | Search |
| Persistent guidance | Use 4–200 characters. Diacritics are optional. |
| Directory heading | Magazines in the archive |

**Verification at acceptance.** All 468 unit and functional tests and 16 Chrome browser
tests passed, including Enter and button submission, validation, new-tab
navigation and the mobile layout. Read-only checks matched the titles,
order, URLs and details pages for 136 full-collection entries and two demo
entries. Both homepages fit at 13 widths from 320 to 1920 pixels. Ruff lint,
format checks for the edited lines and tests, whitespace checks and two
identical CSS builds passed. A whole-file format check flagged three
unchanged areas in `config.py`. Bootstrap Sass deprecation warnings remain.
Firefox and WebKit were not run.

## Phase 3 — Search results

**Accepted by the user.** The [results template](../../application/search_page/templates/search_page.html)
shows the formatted count, query and active magazine. Each result places
the publication, issue metadata and PDF link above a wider serif excerpt
with golden highlights. The template looks up escaped previews by page ID.
The [results styles](../../frontend/sass/_results.scss) place the collapsible
magazine list beside the results on wide screens and above them below 992px.
The list starts closed and scrolls independently when long. Pagination
controls are grouped for narrow screens. The query, filtering, preview
generation and pagination logic are unchanged.

| Element | Approved wording or example |
| --- | --- |
| Return to the homepage | New search |
| Clear the magazine filter | All results |
| Magazine counts and filter | Filter by magazine |
| External issue link | Open PDF |
| Example results heading | 51,641 results for “bucuresti” |

**Verification at acceptance.** All 472 unit and functional tests and 16 Chrome tests passed.
The filter test now waits for Bootstrap's opening transition before collapsing
the list again. Ruff lint, formatting of the three changed test files, whitespace
checks and two identical CSS builds passed. Bootstrap Sass warnings remain.

Read-only comparisons against the previous template covered 32 requests across
the demo and full databases. Status codes, totals, filter names and counts,
navigation URLs and 185 ordered results matched, including metadata, PDF URLs
and highlighted preview markup. Chrome checks at 12 widths from 320 to 1920
pixels covered filtered and unfiltered results, page 3000 and a long query.
Additional checks covered a 113-title filter list and an unbroken sample of
OCR text. These checks sampled the local collection. External PDFs were not
retrieved, and Firefox and WebKit were not run.

## Phase 4 — Magazine details and remaining pages

**Accepted by the user.** The [magazine details page](../../application/home/templates/magazine_details.html)
uses a table with a caption and row and column headers. Historical year
labels wrap alongside right-aligned issue and page counts. The browser tab
uses the magazine name and Heritage Lib.

[About](../../application/templates/about.html) opens with **About the archive**.
It explains optional diacritics, phrase searches, partial matches on the final
word, magazine filters and preview limitations in plain language. It retains
the library link and user data disclosure.
[Empty and invalid searches](../../application/templates/no_results_found.html),
[404](../../application/templates/404.html) and [405](../../application/templates/405.html)
share a [message template](../../application/templates/message.html) with a
return link. The [page styles](../../frontend/sass/_pages.scss) use the
existing theme. No route or search logic changed.

| Situation | Approved wording or example |
| --- | --- |
| No matches | No matches found for “example”. Check the spelling or try another phrase. |
| Invalid length | Enter a search term between 4 and 200 characters. |
| HTTP 404 | **Page not found** — We couldn’t find the page you requested. Check the address. |
| HTTP 405 | **Method not allowed** — The method is not allowed for the requested URL. |
| Return link | Back to search |

**Verification at acceptance.** All 475 unit and functional tests and 19 Chrome tests
passed. Ruff lint, formatting of the five edited test files and two identical
CSS builds passed. Bootstrap Sass deprecation warnings remain. Firefox and
WebKit were not run.

Read-only comparisons matched every rendered year label, issue count, page
count and row position across 136 magazines (1,402 rows) and the two demo
magazines (22 rows). Chrome checks at five widths from 320 to 1366 pixels
found no horizontal overflow, including long labels and a 200-character
query. The message pages returned the expected HTTP statuses and linked
back to the homepage. The library link was checked without opening the
external site.

**Separate follow-up.** About says activity is anonymized. The
[search route](../../application/search_page/search_page_routes.py) passes
the submitted search term to the logger. Check the deployment's logging
and anonymization practices before relying on that statement. This phase
preserved both the disclosure and logging behavior.

## Favicon — requested after Phase 4

**Accepted by the user.** The [shared template](../../application/templates/base.html)
links to a local [SVG](../../application/static/favicon.svg) and an
[ICO fallback](../../application/static/favicon.ico). The ivory open book
on a burgundy background echoes the header and stays visible on light
and dark tabs. The ICO contains 16, 32 and 48 pixel versions of the SVG.

**Verification at acceptance.** All 476 unit and functional tests passed.
Chrome loaded and decoded both formats on Home, About and a 404 page.

## Phase 5 — Final verification and refinement

**Accepted by the user.** Phase 5 removed a reference to the missing
`static/js/js.js` from the [shared template](../../application/templates/base.html).
It caused a 404 on every page. The Bootstrap bundle still handles the magazine
filter. The [homepage browser test](../../tests/end-to-end/test_e2e.py) now
checks for HTTP errors when loading local assets. The visual review found no
need to change the accepted layouts or wording.

**Verification at acceptance.** All 476 unit and functional tests and 19 Chrome
end-to-end tests passed using the [documented workflow](../../README.md#testing)
with an isolated test environment. Ruff lint and formatting checks for the
tests and edited configuration line passed. The IMP-009 stylesheet rebuild
matched the reviewed CSS byte for byte.

**Chrome layout review.** The following widths covered 16 page states and
stress cases each, with no unintended horizontal scrolling.

| Viewport group | Widths in CSS pixels |
| --- | --- |
| Small phones | 320, 375 |
| Phones | 390, 430 |
| Tablets | 768, 1024 |
| Desktop | 1366, 1440 |
| Wide desktop | 1920 |

- Checked the 136-title homepage, illustration visibility, long magazine
  titles and year labels, About, invalid and empty searches, a 200-character
  query and the 404 and 405 pages.
- Checked 51,641 matches for `bucuresti`, page 3,000, filtered results and
  the 113-title filter list, both collapsed and expanded. A synthetic
  1,600-character unbroken excerpt wrapped in the browser. The full archive
  and browser test databases were opened read-only.
- At 320 and 1366 pixels, used the keyboard to submit a search, open the
  filters, reach and apply the 25th option, and tab through PDF links to
  pagination. Focus remained visible as the list scrolled.
- Verified that local Source Serif 4 and Source Sans 3 rendered Romanian
  and Hungarian characters. Sampled text contrast ranged from 6.09 to 15.93
  against the respective backgrounds. Highlighted text measured 13.69 to 1.

**Limits.** Browser verification used Chrome. Firefox and WebKit were
unavailable in the installed Playwright environment. External PDFs were
not fetched. Bootstrap Sass deprecation warnings remain. The UI files
passed whitespace checks. The repository-wide check flagged an unrelated
trailing space in `.gitignore` that was left unchanged.

**For future regression checks.** Try the [local demo](../../README.md#running-the-demo-version-of-the-application)
on desktop and at phone width. Search for `bucuresti`, expand **Filter by
magazine**, choose Albina, change pages and use **All results**. Tab through
the controls and check the focus outlines. Open a magazine from Home and
read About to confirm the final layout and wording.

**Final acceptance.** The user accepted Phase 5, completing the UI modernization
plan. The reviewed pages shared a consistent design, the relevant automated
tests passed, and the checks found no functional regressions or unintended
horizontal scrolling at the nine reviewed widths.
