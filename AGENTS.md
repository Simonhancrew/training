# Repository instructions

- Batch user-authorized updates into one commit per day when practical. Keep changes local during ongoing discussion, then commit and push to origin/main when the user asks to publish or close out the day. Follow any explicit request for a different schedule or destination.
- Preserve unrelated edits and staging. Include only changes belonging to the current task in its commit.
- Confirm that the pushed remote branch contains the local commit. If authentication, connectivity or a Git conflict prevents completion, report the specific blocker and the local commit status.
- Follow the Git allowlist. Keep credentials, generated files, images, caches and local environments out of commits.
- Use English names for project files and directories. Training content may remain in Chinese.

## Consistency review after every change

- Before delivery or publication, inspect the complete task diff, including new files. Search for the old terms and assumptions in active instructions, indexes, rules, templates, examples, validators, exports and tests. Check that the affected parts still agree on the workflow, fields, units, counts and file paths.
- Resolve conflicts within the task in the same change. Follow the latest user instructions, maintain one authoritative definition per rule and link to it elsewhere. Preserve historical records, unrelated edits and authorization boundaries. If a conflict requires a user decision, identify the specific alternatives and leave the disputed material unchanged until resolved.
- Run relevant tests and representative end-to-end checks, verify changed links and generated output, and inspect the diff again after fixes. Include a regression test for reproducible code mismatches when practical. Report any unresolved conflict or unverified behavior. A consistency review does not authorize publishing, rewriting history or changing the training prescription.

## Knowledge library

- Start at docs/README.md or docs/index.json. Follow docs/maintenance.md. After changes to docs, run python scripts/knowledge.py --write, then python scripts/knowledge.py --check. Inspect both generated outputs. Register new citations and exclude retracted sources from recommendations.
- Keep personal data and case-specific guidance local to this branch. Reusable candidates still require manual review and explicit authorization before distribution.

## Weekly plans

- Before scheduling or changing training, check plan/lifetime.md and docs/methods/function-assessment.md for current milestones and reassessment timing. Read docs/personal/training-profile.md, docs/exercises/exercise-requirements.md, docs/methods/programming-rules.md, docs/methods/weekly-review.md, the active macrocycle, latest official week and linked review in plan/weeks/README.md. Check recent comparable logs and the user's latest instructions. Treat historical schedules and examples as context only.
- Protect completed and skipped sets. Save a pre-edit copy of a locally edited week under report/_generated/ with the same date prefix, copy its matching review alongside it with the .review.md suffix, and pass the plan copy as --baseline. Run python scripts/validate_training_plan.py <week-file> before rendering. Fix errors. For preference warnings, adjust the prescription or record the specific reason and review point in the week using the template exception format. Never invent feedback or add make-up sets to satisfy a check.
- Review effort, symptom limits, equipment, time, movement order, recovery and rotations manually. Use report/templates/week-review.md for the Sunday review and update the timeline. Before publishing templates, run the validator with --payload and --snapshot against the actual reviewed batch. Check split sessions, capacity and scope, then verify server fields after authorized writes per docs/integrations/xunji-data.md. Do not assume Git approval authorizes Xunji or vice versa.

- Keep only one official file per week in plan/weeks/YYYY. Update it in place. Keep drafts in chat and never publish them to Git or Xunji.
- In Asia/Shanghai, wait until Sunday training or rest is finished before planning the following week. Sync the full week, review actual sets, RPE, recovery, joint feedback and availability, then customize the next official plan. If Sunday is incomplete, defer the next plan. Midweek edits and general publish requests apply to the current week only unless the user explicitly overrides the timing.

- For every new or revised training week, use plan/templates/week.md. Keep Monday through Sunday in date order. Use the six-column HTML table with a row-spanning movement heading and one row per set, including each ramp weight, optional set and recovery task. Keep the plan target-only. Store completion, skips, actuals and extra sets in the matching weekly review under 逐组记录. Follow docs/methods/programming-rules.md for review matching and log exports. Count extra sets only in actual totals. Keep each set checkable in the mobile page. Preserve completed entries when revising plans.
- Check recent comparable logs, user preferences, joint feedback, availability, and agreed weekly budgets. State load adjustment conditions. Keep discussion proposals separate from executable sets. Check both daily totals and per-muscle totals against the rows.
- Before delivery run python scripts/week_checklist.py <week-file> --html and resolve validation errors. Provide links to both the Markdown and the local interactive checklist. Never commit generated pages or personal check-in exports. Respect explicit instructions to defer committing a week.
