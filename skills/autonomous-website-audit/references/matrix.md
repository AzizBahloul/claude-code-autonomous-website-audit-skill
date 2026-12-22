# Full coverage contract

## Prepare before discovery

Work in the target root. Set S to the absolute scripts directory from SKILL.md. With
only verified local services and disposable data, write `.website-audit/matrix.json`.
Example for a site with a dark theme and two signed-in permission profiles

```json
{"personas":["anon","staff-editor","staff-reviewer"],"themes":["light","dark"]}
```

Use lowercase letters, digits and hyphens. Include anon even on private sites.
Use ["light"] for light-only sites. Reconcile every candidate in roles-detected.json,
every database role/subrole, membership, scope and relevant account state against
roles.md and this list. The final gate matches role names to labels. For other names add a top-level
`"candidates":{"editor":"staff-editor","example":"exclude: placeholder in docs/sample.ts"}`
in matrix.json. Only exclude demonstrable detector noise with specific source evidence.
List the full mapping of inherited and combined profiles in roles.md. Never remove a
blocked persona to get green results. If another persona appears, update the list,
rerun discovery and reopen all earlier pages from baseline.

Run `python3 "$S/batch.py" discover --base "$BASE"` after init and again after repairs.
It uses auth/LABEL.json for each signed-in session. Review every skipped link and
discovery error, compare the router and sitemap, inspect lazy menus, deep links,
feature flags, tenant switches, query/hash views, wizard steps and data-dependent
variants. Track distinct screens with progress.py add. Use --deny for unsafe links,
raise --max-pages until complete and repeat until discovery stabilizes. Use separate
audit roots for different apps with overlapping URLs.

## Plan before each baseline

Read guards first. Write `.website-audit/flows/SLUG/plan.json` with exactly one entry
for every persona. Include the expected HTTP status for intentional error screens
(default 200). Use the actual policy, even if the current UI disagrees.

```json
{
  "anon":{"access":"deny","checks":["login redirect"]},
  "staff-editor":{"access":"allow","checks":["save persists","cancel preserves draft"]},
  "staff-reviewer":{"access":"allow","checks":["read only","filter empty state"]}
}
```

`python3 "$S/batch.py" baseline "$ROUTE" --base "$BASE"` captures and tiles every
allowed persona. Use the same command with a11y and verify at those layers. Supply
--wait-for and --theme-storage-key when needed. Inspect each result. If a permitted
route fails to load, record the failure and repair the prerequisite before retrying.
An expected denial requires an isolated flow assertion, never a screenshot of a
login screen counted as coverage. If no persona should see a route, investigate
the inventory and policy. Never grant access just to pass a gate.

## Implement and replay flows

Write app-specific Playwright tests under flows/SLUG or in the project suite.
Use a fresh context per persona and independent fixtures for writes. Confirm identity,
membership, effective permissions and the intended page heading or denial. Check
the actual outcome after each action using role/name locators and retrying assertions.
Verify persisted state on reload and the next step of multi-user workflows. Exercise
all reachable states, including menus, popovers, overlays, dialogs, validation,
disabled/loading/empty/error/success, pagination, drag, keyboard, touch and retry.
Check responsive and theme-specific behavior in each affected combination.
Use only synthetic files. Stub external delivery, payments and irreversible effects.

Cross-check source handlers, layouts and architecture.json against the union of
`controls` in every capture. The structural IDs are bookkeeping keys. Map each to
the tested element, including repeats. Inspect hidden states, custom pointer/keyboard
handlers, canvas, frames and closed shadow trees separately. Add these and all other
missing behavior to checks. Include a check per applicable shared or lazy component.
Repeat after interactions until no new states or controls appear. Never blindly click
all nodes. Verify that disabled controls stay inert. For non-UI imports, record the
specific integration test or code evidence. When a control is removed or moves,
assert its absence or replacement and retain the old ID in the evidence.

Have the test runner write `flows/SLUG/LABEL.functionality.json` after successful
assertions. Delete stale results before running. Example for the denied persona

```json
{"route":"/editor","persona":"anon","stage":"functionality","passed":true,
 "assertions":{"identity":"guest session confirmed","deny":"protected view absent",
 "login redirect":"sign-in screen visible"}}
```

Allowed cases require identity, allow, each planned check, `component:PATH` for each
entry in the progress page's components list and `control:ID` for every captured ID.
Use assertion descriptions with test names and observed results. Never fill from
the inventory alone. Repeat the tests after verify captures, writing LABEL.verify.json
with stage verify. Also include a security assertion for each persona (expected
policy and actual result). For allowed personas include design, performance, a11y
and i18n assertions with the reviewed widths/themes, repeated timing comparison,
keyboard/axe outcome and tested locales respectively. Reference measured evidence
in the dossier. The verification gate checks these keys as well as the union of baseline and verify IDs. A failed assertion
is a finding. Fix, retest and regenerate evidence. A gate checks the files and key
coverage, it cannot judge assertion quality or discover invisible application states.

## Final sweep

Re-run role detection, inventory/init and discovery for every persona. Reconcile
changes with the original plans and components. Reopen affected pages at the
earliest changed layer, including callers of shared fixes. Run the full local suite,
build, accessibility and performance comparisons on the final tree. Review every
deferred/reverted finding, including those transferred between phases. Update its
original ID with resolve after proving the fix. Run progress.py check again. A
missing file, stale plan, untracked view or unfinished fix means more work.
