Read ROADMAP.md and docs/PRINCIPLES.md before editing. Work within the active gate. Add regression tests, update CHANGELOG.md and record significant design choices under docs/adr with context, alternatives and consequences.
Keep the default workflow simple. Preserve configuration-free launch and keep advanced features optional.
## Progress documentation

For each meaningful feature, fix, release, validation pass or optimization, update docs/PROGRESS.md in the same change. Refresh the current position and add dated evidence following the format at the end of the log. Distinguish released work from branch changes and synthetic checks from live validation. Keep ROADMAP.md, CHANGELOG.md and relevant GitHub issues consistent. Record checkpoint workloads, before and after measurements, limitations and reproduction steps in docs/PERFORMANCE.md.

## Optimization cadence

After every two major milestones, run the optimization checkpoint in docs/PERFORMANCE.md before starting the next milestone. Update ROADMAP.md with the pair, measurements and remaining risks. Patch releases and routine commits do not count.
