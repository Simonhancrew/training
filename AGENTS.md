# Repository instructions

- Batch user-authorized updates into one commit per day when practical. Keep changes local during ongoing discussion, then commit and push to origin/main when the user asks to publish or close out the day. Follow any explicit request for a different schedule or destination.
- Preserve unrelated edits and staging. Include only changes belonging to the current task in its commit.
- Confirm that the pushed remote branch contains the local commit. If authentication, connectivity or a Git conflict prevents completion, report the specific blocker and the local commit status.
- Follow the Git allowlist. Keep credentials, generated files, images, caches and local environments out of commits.
- Use English names for project files and directories. Training content may remain in Chinese.

## Weekly plans

- Before scheduling or changing training, read docs/training-profile.md, docs/exercise-requirements.md, docs/programming-rules.md, docs/weekly-review.md, the active macrocycle, latest official week and linked review in plan/weeks/README.md. Check recent comparable logs and the user's latest instructions. Treat historical schedules and examples as context only.
- Protect completed and skipped sets. Save a pre-edit copy of a locally edited week under report/_generated/ with the same date prefix and pass it as --baseline. Run python scripts/validate_training_plan.py <week-file> before rendering. Fix errors. For preference warnings, adjust the prescription or record the specific reason and review point in the week using the template exception format. Never invent feedback or add make-up sets to satisfy a check.
- Review effort, symptom limits, equipment, time, movement order, recovery and rotations manually. Use report/templates/week-review.md for the Sunday review and update the timeline. Before publishing templates, run the validator with --payload and --snapshot against the actual reviewed batch. Check split sessions, capacity and scope, then verify server fields after authorized writes per docs/xunji-data.md. Do not assume Git approval authorizes Xunji or vice versa.

- Keep only one official file per week in plan/weeks/YYYY. Update it in place. Keep drafts in chat and never publish them to Git or Xunji.
- In Asia/Shanghai, wait until Sunday training or rest is finished before planning the following week. Sync the full week, review actual sets, RPE, recovery, joint feedback and availability, then customize the next official plan. If Sunday is incomplete, defer the next plan. Midweek edits and general publish requests apply to the current week only unless the user explicitly overrides the timing.

- For every new or revised training week, use plan/templates/week.md. Keep Monday through Sunday in date order. Include one checkable row per set, including each ramp weight, each optional set, and recovery tasks. Keep targets and actuals separate. Preserve completed entries when revising plans.
- Check recent comparable logs, user preferences, joint feedback, availability, and agreed weekly budgets. State load adjustment conditions. Keep discussion proposals separate from executable sets. Check both daily totals and per-muscle totals against the rows.
- Before delivery run python scripts/week_checklist.py <week-file> --html and resolve validation errors. Provide links to both the Markdown and the local interactive checklist. Never commit generated pages or personal check-in exports. Respect explicit instructions to defer committing a week.
