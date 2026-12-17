---
name: posting-backend-release-notes
description: Use when writing or posting plain-language release notes for backend-web-laravel releases to Slack #product-dashboard, for releases already published on GitHub, for several releases at once, for catching up on releases nobody announced, or after a backend release has been published.
---

# Posting backend release notes to Slack

## Overview

The audience is customer success, sales and product: people who talk to schools and fleet customers, not engineers. The notes say what they and their customers will **see or need to do**, in the words on the screen.

The post is **one headline message plus replies in its thread**, never one long message. This skill never publishes a GitHub release (publishing deploys production; that is `releasing-backend-to-production`). It only reads published releases and posts to Slack, after one approval. If the release the user means isn't published yet, say so and stop.

Channel: `#product-dashboard` (`C03G9TYCXSN`).

## 1. Find what to cover

Cover **every published release since the last one announced in the channel**, not only the latest.

```bash
REPO=blackout-technologies-ltd/backend-web-laravel
gh release list --repo $REPO --limit 10
```

Then read the channel back with your Slack tool (`slack_read_channel`, concise) until you find the last release post (it starts "Release vX… is live" or "Releases … are live"). Every release published after it goes in this post. If the user named releases, use those.

**Already announced?** If the channel already has a post covering the releases asked for, stop and show the user its link. Don't post again unless they say so.

Also check master for unreleased work (`git log --oneline <latest tag>..origin/master`). If there is some, say so: it is not in these notes.

## 2. Gather the changes

```bash
for t in <tags>; do gh release view $t --repo $REPO --json body --jq .body; done
```

Each body lists PRs. Download the bodies of every PR a customer or colleague might notice into one scratch file and read every PR's Why/Summary, Change, Risk and Not-in-this-PR sections in full. The line that matters ("flag off by default", "limited staff stop getting the email") is often in Risk. Skim past screenshot lists, image tags, Scope/Diff tables and test details:

```bash
for n in <numbers>; do gh pr view $n --repo $REPO --json number,title,body \
  --jq '"\n######## #\(.number) \(.title)\n\(.body)"'; done > <scratchpad>/prs.md
```

Skip without reading: framework/dependency updates ("Shift", Laravel x.y), CI, build images, test-only work, "Prod push"/release PRs, merge-backs, log-noise fixes. A PHP or security image rebuild becomes one line: "The latest security updates have been applied."

## 3. Sort each change

| Goes in | When the PR… |
|---|---|
| **What's new: <area>** (dashboard, an integration, a role system…) | adds or moves something people use |
| **Fixes customers will notice** | fixes something customers saw or reported |
| **Privacy and security** | narrows who sees what, closes a gap |
| **Heads-up: things we've changed or retired** | removes, restricts or changes behaviour someone relies on |
| **For the support team (Apex)** | Apex, logging or investigation help for staff |
| **Coming soon (not live for customers yet)** | is a customer feature built but not available to any customer yet (dev only, or waiting on another release) |
| Left out | nobody outside engineering would notice, including protections no organisation has switched on yet and log or noise clean-ups |

A live feature that Customer Success switches on per school is **What's new** with a "who gets it" note, not Coming soon.

- **A fix goes in if the bug was ever live in production**, even when the release that broke it is in this same post (a hotfix in v6.12.12 for v6.12.11 goes in: customers saw it). Only a bug introduced and fixed within one release, which nobody outside the team saw, stays out.
- **Say who gets it** when it isn't everyone: behind a flag, switched on one school at a time by Customer Success, Apex only, education or fleet only.
- **Heads-up lines state a fact from the PR** ("not used", "times unchanged", "22 schools"). If the PR doesn't say whether customers are affected, ask the user in step 5.
- **Depends on something else shipping** (an Android or iOS build, another region): don't claim it's live. Write "When the Android update that … is out" and ask the user in step 5.

## 4. Write the post

**Headline message** (under ~1,500 characters):

```markdown
Releases v6.12.11, v6.12.12 and v6.12.17 are live :rocket:
[Releases on GitHub](https://github.com/blackout-technologies-ltd/backend-web-laravel/releases) · full notes in the thread :thread:

**Highlights**
• **More of the dashboard has the new look.** The Users list, each person's page and each phone's page now run on the new dashboard.
• **Disabled by User only counts during a block.** A student who turns Blackout off after their phone has already unblocked no longer shows as _Disabled by User_.
:warning: **Heads-up:** staff limited to some year groups or forms no longer get the weekly report email. They still get the compliance digest for their own students.
```

One release: "Release v6.12.02 is live :rocket:" and link to that tag's release page. Three to five highlights, the biggest customer-visible changes, then the single most important heads-up (leave the line out if there is none).

**Thread replies**, each under 5,000 characters (the Slack tool's limit), grouping sections in the table order. Typically one reply for "What's new" sections and one for the rest; split further if over the limit.

Every bullet:
- starts with a **bold short name and full stop**, then one or two plain sentences: what they see or can now do, and why it matters if it isn't obvious;
- uses screen words ("Users list", "check-ins", "Settings → Integrations"), never code words (Svelte, Livewire, queue, endpoint, job, flag names, migrations);
- may have `◦` sub-bullets for detail.

Never include ticket keys, PR numbers, version numbers outside the headline (say "fixed on 15 December", not "fixed in v6.12.12"), library or PHP versions, author names, links other than the GitHub one in the headline, or customer data (school, organisation or people's names, emails). Counts ("six schools") are fine.

Write in standard Markdown (`**bold**`, `_italic_`); the Slack tool converts it. Write each message to a scratch file and check the length with `wc -m` (counts characters, not bytes, so `·` and `→` count as one).

## 5. One approval

Show the user, in one message: which releases it covers (and that master has unreleased work, if it does), the headline and every reply in full, the channel, and your questions (dependencies on mobile builds, unconfirmed customer impact). Say "are live" with no region unless the user names one; figures a PR gives for one region ("22 schools in prod EU") stay out of the post. End with: "Post this to #product-dashboard as one message with N replies in its thread?"

Wait for a yes. Apply any answers to the questions before posting.

## 6. Post

1. `slack_send_message` to `C03G9TYCXSN` with the headline. Keep the returned `message_ts`.
2. Each reply in order: `slack_send_message` with `thread_ts` = that `message_ts`. No `reply_broadcast`.

Post the exact approved text. No Slack tool: print the messages for pasting.

Report the headline message link, and list anything left unresolved (for example a line written as "when the Android update is out").

## Common mistakes

| Mistake | Fix |
|---|---|
| Announcing only the latest tag | Read the channel back; cover every release since the last post |
| One long message | Headline plus thread replies |
| A hotfix left out as "fixed in the same release" | Only same-batch breakages are left out; a fix for a live bug goes in |
| Writing from PR titles | Titles are engineer-speak; read the bodies |
| "Now works on Android" for a change that needs an app update | Say what it depends on, and ask |
| Posting the GitHub release from here | Never. Publishing deploys prod; use releasing-backend-to-production |
