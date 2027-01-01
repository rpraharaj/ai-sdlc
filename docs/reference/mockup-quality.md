# From brief to approved preview

Use the starter, engineering or full preset for UI work. The visual workflow is local by default. The core and the manual evidence path need only Git and Python 3.9+. Browser automation is optional. A prototype is required only when requested or explicitly declared. Existing products can keep their visual language.

## Operating sequence

1. Use [design-interface](../../skills/design-interface/SKILL.md) to establish the task, density, constraints, visual references and view IDs in the existing design and UI documents. For shared prototypes declare the need before rendering. Confirm scope and choose the smallest representative journey that includes failure and recovery.
2. For greenfield products and major redesigns, compare two or three ways of doing the same work using identical data. Render the most important view at relevant widths. Record the owner's selection before expanding. Finalize the tokens and component decisions in DESIGN.md. **Post-selection cleanup:** once a direction is chosen and implemented, prune or archive rejected direction PNGs/HTML (keeping a compact rationale in `DESIGN.md`) so the repository does not retain tens of megabytes of dead mockup binaries.
3. Follow the [shared suite contract](../../skills/create-mockup/references/suite.md). Author the views as documents. An implementer generates only the preview shell. Preserve existing customized previews. Scratch explorations are separate from approved outputs. **Post-ship UI uplift proposals:** non-binding redesign explorations on an already-running app belong under `docs/mockups/proposals/<slug>/`, explicitly marked as review proposals leaving the running app unchanged, so they do not collide with the approved production mockup suite or trigger false parity drift.
4. A verifier runs the existing static audit and [browser checks](../../skills/verify-mockup/SKILL.md). Use an existing Python environment with Playwright and a compatible browser for automation. For example, add `--channel chrome` when that local channel is available. The alternative is a witnessed manual run and the same screenshot matrix. Use only safe synthetic data. No automated checker certifies aesthetics, actual user comprehension or WCAG conformance.
5. An independent reviewer compares captured views with the brief and uses the [visual scorecard](../../skills/review-mockup/references/scorecard.md). Resolve structural issues first and polish second. Recheck after edits. Keep evidence in the suite, and keep the approval record outside it. Use the approval home and signer from the consuming project's decision rights.
6. Link UI tasks to approved views. Compare product screenshots against them with [verify-ui](../../skills/verify-ui/SKILL.md). Use the same browser, fonts, content, scale and state. Investigate differences before accepting them. Record owner decisions on intentional changes.

Command Center displays generated and verified counts, findings, review score and the approval state via the artifact inventory. For the precise reason and next skill use `work_graph.py artifacts --compact`. A missing declaration cannot be inferred from an unwritten conversation. Keep the requested need in an upstream document even when the prototype has a separate record.

## Existing installations

Use the normal pack update plan. Preserve local changes when merging project instructions. Existing HTML previews remain usable with the original checker. To certify a previously requested prototype, add its view IDs and evidence, migrate any existing directions page to directions/comparison.html, keep any custom preview shell and verify the actual files. A pre-upgrade document approval alone cannot certify a rendered bundle. Do not fabricate historical screenshots or confirmations.

## Optional design references

The pack includes original procedures inspired by the public approaches below. No third-party skill source, hosted service or automatic installation is included. Choose one source for the active decision. Prefer existing product assets and team rules. A maintainer can register approved local guidance in the consuming project's `context/resources.yaml` using the existing [resource format](../../skills/setup-context/references/resources-guide.md). Record a reviewed revision, allowed use and license in the referenced material. For example, after the team has supplied the file, append a row like this to its existing list.

```yaml
design_and_ui:
  - name: Approved product composition guidance
    location: docs/ui/references/product-composition.md
    trust: reference-only
    when: Compare layout approaches during design-interface
```

| Decision | Optional source and boundary |
| --- | --- |
| Application layout | [Interface Design](https://github.com/Dammyjay93/interface-design) for task and domain cues. Retain the project's own design home. |
| Design audit | [Impeccable](https://github.com/pbakaus/impeccable) for critique and [Web Design Guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) for technical review. Import findings, never automatic sign-off. |
| Design research | [UI/UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) for palette, type and chart suggestions. Evaluate contrast on the rendered product. |
| Brand or editorial | [Frontend Design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) or [Taste Skill](https://github.com/Leonxlnx/taste-skill) for art direction. Keep the product task primary. |
| External references or mobile concepts | [UI Taste](https://www.skills.sh/site/uizze.sh/ui-taste) and [Sleek](https://github.com/designed-by-ai/skills) are optional. Connected services require separate consideration of data transfer, permitted assets, accounts and cost. Use approved exports only. |

Keep external advice subordinate to the brief, approved DESIGN.md and repository policy. Do not copy third-party instructions, scripts, artwork or brand identities into the pack. Review redistribution terms and attribution before sharing assets.

## Maintainer checks

Static success alone leaves a suite pending. Require fresh browser evidence for every declared target. For witnessed browser runs, include the browser name and attestation of exercised interactions in the witness JSON. Older manual evidence lacking these fields must be refreshed. Use `click_by_width` on actions with different controls per layout. The browser check requires one visible match and ignores only the common 1 px clipped offscreen pattern on non-interactive text when checking horizontal clipping.

Run `python3 scripts/test-mockup-flow.py` for offline checks. Set `MOCKUP_BROWSER=chrome` to include the installed browser integration. See [visual evaluation](../../evals/README.md#paired-visual-pilot) for the separate prompt benchmark.
