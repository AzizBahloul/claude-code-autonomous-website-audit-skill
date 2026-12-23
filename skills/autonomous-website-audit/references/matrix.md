# Full coverage contract

## Prepare before discovery

Work in the target root. Set S to the absolute scripts directory from SKILL.md. With
only verified local services and disposable data, write `.website-audit/matrix.json`.
Example for a site with a dark theme and two signed-in permission profiles

```json
{
  "personas":["anon","staff-editor","staff-reviewer"],"themes":["light","dark"],
  "identities":{
    "staff-editor":{"path":"/api/me","account":"editor@example.test","role":"editor","scope":{"team":"club"}},
    "staff-reviewer":{"path":"/profile","selector":"[data-testid=identity]","account":"reviewer@example.test","role":"reviewer"}
  }
}
```

For cookie sessions use a same-origin read-only JSON endpoint. Set accountField and
roleField for dotted field paths (defaults email and role). Add scope checks for tenant
and subrole. For client-managed sessions use a visible, unique profile selector with
exact account text and roleAttribute (default data-role). Include scope in the selector.
Never use a static navigation label as an identity check. The browser probes before
and after work. Failed probes require a normal login and retry.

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

Use the runner with an explicit, reviewed local module for each page. Never execute
code sourced from the site. Example for a public page with one button

```js
export default async function ({page, access, act, check, stage}) {
  if (access === "deny") {
    const denied = () => page.getByRole("heading", {name:"Access denied"}).isVisible()
    await check("deny", "Access denied heading visible", denied)
    if (stage === "verify") await check("security", "Private data absent", async () =>
      await page.getByTestId("private-data").count() === 0)
    return
  }
  await check("allow", "Editor heading visible", () => page.getByRole("heading", {name:"Editor"}).isVisible())
  await act(page.getByRole("button", {name:"Save"}), "click", [], "Saved confirmation appears",
    async () => {
      await page.getByText("Saved", {exact:true}).waitFor()
      return true
    })
  // Add all plan checks, component checks and the verification checks below.
}
```

```bash
python3 "$S/batch.py" functionality "$ROUTE" --base "$BASE" --flow "$FLOW"
# After design, a11y, security and i18n repairs
python3 "$S/batch.py" verify "$ROUTE" --base "$BASE"
python3 "$S/batch.py" replay "$ROUTE" --base "$BASE" --flow "$FLOW"
```

The module receives page, context, persona, width, theme, target, stage, access,
act, check and removed. Each allowed role runs in fresh contexts across every width
and supported theme. Denied roles run a desktop denial test. Use act(locator, method,
args, description, predicate) for each captured control. The runner performs the action
and checks that the predicate returns true. Include hidden-state controls in the plan.
Use disabled for genuinely disabled or read-only elements, passive for noninteractive
structure and removed(oldId, description, predicate) only for verified removals.
Use check(key, description, predicate) for allow or deny, each planned check and
each applicable component:PATH. During verify also check security per persona and,
for allowed personas, design, performance, a11y and i18n against real expectations.
Use descriptive assertions of at least eight characters. Keep secrets out of notes.
Reset fixtures between runs. Never handwrite result JSON. Only run completed flow modules
and review the actual predicates because the tracker cannot infer business meaning.

## Final sweep

Re-run role detection, inventory and `progress.py init --merge`. Run `progress.py refresh`
after all edits. It queues re-verification for pages tested before the current source
snapshot. Reopen earlier layers for affected callers. After the queue clears rerun
batch discovery and progress.py check. Repeat after any edits, including changes to
the smoke tests. The snapshot tracks common source file metadata under the original
working directory. Reopen manually for external dependencies, data or generated files.
Close original deferred findings only after reproducing and fixing them.
