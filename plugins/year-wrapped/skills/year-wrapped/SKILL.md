---
name: year-wrapped
description: Use when asked for a "wrapped", year in review, end-of-year report, annual retrospective or "what did we achieve this year" for a code repository or app - a celebratory, positives-focused summary of commits, pull requests, releases, tests, coverage, file sizes, architecture changes, features and fixes over a calendar year.
---

# Year wrapped

A one-page, Spotify-Wrapped-style report on what a codebase gained in a calendar year. Every number comes from git, GitHub or the code-quality tool. Tone is positive: lead with wins, leave out regressions, but never invent or round up a figure.

## Recipe

1. **Fetch and pick the branch.** `git fetch origin`. Use the integration branch (develop, else main/master). Default year = current year; if it is still that year, data runs to today and the page says so.

2. **Run the stats script** from the repo root (the plugin root is two directories above this skill's base directory):

   ```bash
   python3 <plugin root>/scripts/wrapped_stats.py . 2026 origin/develop > wrapped.json
   ```

   Optional SonarQube/SonarCloud data: set `SONAR_TOKEN` (read from a file, never echo it), `SONAR_PROJECT`, and `SONAR_HOST` for self-hosted. GitHub data needs a signed-in `gh`. Without either, the script still gives the git numbers. Output: baseline commit (last commit before 1 Jan), commits by author and month, merge count, diff stats, before/after source snapshot (files, lines, test files, test lines, test cases, test-to-code ratio, average file size, files over 300/500 lines, largest files), PRs by month and base branch, all PR titles, ticket keys, tags, releases, Sonar now and first/last history points.

   Commits are counted by date within the year (not `base..tip`); keep to that one method. The test count is a declaration-pattern estimate: call it "about" on the page unless you confirmed it another way.

3. **Clean the raw numbers.**
   - **Authors:** the script honours `.mailmap`. Without one, the same person can appear twice (a full name and a GitHub login). Merge obvious pairs and say so in the footer note.
   - **Releases:** if `tags` and `releases` are empty, use `release_prs` (PRs into master/main/release/production) and read the version from the build file at each merge (`versionName` in build.gradle, `MARKETING_VERSION` in project.pbxproj, `version` in package.json). Name what was counted: "60 TestFlight builds", not "60 releases".
   - **App code only:** check `main_lines_by_ext`. Drop languages that are tooling rather than the app (a Python script in an iOS repo) and folders the script didn't skip.

4. **Follow the big files.** The largest files at the baseline are the "biggest glow-up" story. For each, find where it went: `git log --follow --diff-filter=R` or grep the PR titles for its name. A file that was split, renamed or deleted is a win; report it as "865 → split into 5", not as missing.

   **If the file-size aggregates got worse** (more files over 500 lines, higher average), drop those aggregates and the "big files got smaller" section. Show only the files that were genuinely split or shrunk, and swap in another true win, such as test lines per production line. Never present a worsening number as an improvement.

5. **Read every PR title** (and the release notes) and sort the meaningful ones into: architecture, features, bug fixes, security, platform/dependency upgrades, and engineering practice (CI, tests, tooling, docs). Skip version bumps, merges and typo PRs. Keep ticket keys beside items. Spot-check anything you'll state as a headline by opening the PR.

6. **Find the repo's own milestones** the script can't see, with quick before/after checks at the baseline commit and the tip: language migrations (file counts by extension), UI framework moves (layout files, framework imports), removed or swapped libraries (grep imports and build files), SDK/toolchain versions, new modules.

   **Coverage without Sonar:** look for a coverage badge, a CI coverage artifact or a coverage report committed to the repo. If none exists, the page says coverage isn't measured. Don't run a full coverage build unless the user asks.

7. **Build the page** (below), then check every figure on it against `wrapped.json` or a command you ran.

## The page

One self-contained HTML page, sections in this order:

| Section | Content |
|---|---|
| Hero | Title "<App> <year> wrapped", one-sentence finding naming the 2–3 biggest wins, 4 big figures (commits, PRs merged, tests before → after, releases) and one drawn picture (e.g. a phone showing the coverage ring) |
| The year in numbers | PRs (or commits) per month as bars; lines added/removed, files touched, tickets |
| Tests and quality | Before → after bars for test cases, test files, test lines; coverage, Sonar ratings, smells, duplication |
| Codebase shape | Largest files then vs now as paired bars; files over 500 lines; average file size; source file count |
| Architecture, Features, Fixes, Security | Two-column lists: bold headline, small line with detail and ticket keys |
| Releases | Timeline: date, version, release title |
| How we work | CI, test harnesses, quality gates, templates, automation; then a thank-you line with commit counts per person |
| Footer note | Sources, date range, baseline commit, how lines were counted |

Look: dark ground, one warm accent, a wide bold display font, big numerals. Bars are HTML rows with % widths. Works at 400px wide.

**Caveats sit beside the number they qualify**, in a small note: coverage that only started being measured mid-year, physical lines vs the quality tool's code lines, work built but not yet merged. Positive framing never hides that a number has a limit.

Publish it the way the user's setup shares pages (an artifact tool if one is available, otherwise write `wrapped-<year>.html` and give the path).

## Common mistakes

| Mistake | Fix |
|---|---|
| Comparing to the first commit of the year | Baseline is the last commit **before** 1 Jan: that's what the codebase looked like when the year began |
| Counting merge commits as work | Report non-merge commits; PR count covers merges |
| Production lines went up, so "code got bigger" | Frame as features carried; the win is average file size and big files shrinking |
| Coverage "from 47%" when 47% was the first ever measurement | Say when measurement started; the true start was lower or unknown |
| Claiming something shipped that is only on a branch | Only merged work counts; unmerged work goes in a caveat |
| Vendored, generated or build output counted | The script skips node_modules, vendor, Pods, build, dist, generated; add others the repo has |
