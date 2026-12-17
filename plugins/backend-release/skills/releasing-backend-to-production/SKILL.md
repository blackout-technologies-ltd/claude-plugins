---
name: releasing-backend-to-production
description: Use when asked to release, ship, deploy or push the Laravel backend (backend-web-laravel, the dashboard) to production, cut or tag a release on master, or publish a GitHub release.
---

# Releasing the backend to production

## Overview

**Publishing a GitHub Release on `backend-web-laravel` deploys production** (`aws_prod.yml` runs on `release: published`). So this skill checks and previews everything first, gets **one approval**, then publishes.

The release body is GitHub's generated "What's Changed" list, unedited, for engineers. Plain-language notes for Slack are a separate job: `posting-backend-release-notes`.

## 1. Check master is ready

Run from the backend repo. Nothing here changes anything.

```bash
REPO=blackout-technologies-ltd/backend-web-laravel
git fetch origin master develop --tags
PREV=$(gh release view --repo $REPO --json tagName --jq .tagName)   # latest release
SHA=$(git rev-parse origin/master)                                   # the commit this release will be
git log --oneline "$PREV".."$SHA" | wc -l                            # 0 → nothing to release, stop
if git merge-base --is-ancestor "$SHA" origin/develop; then echo "STOP: master is inside develop"; fi
gh pr list --repo $REPO --base master --state open --json number,title
```

- **Nothing new since `$PREV`:** stop and say so.
- **"STOP: master is inside develop":** the deploy workflow rejects this commit. The release PR was probably fast-forwarded; ask the user.
- **An open PR into master** (usually "Prod candidate"): the release is not merged yet. Tell the user and stop; merging it is their call.

## 2. Work out the tag

`v<Y>.<MM>.<DD>` from today's date in UK time: `Y` is the last digit of the year (2026 → `6`, 2027 → `7`), month and day zero-padded.

```bash
TAG="v$(TZ=Europe/London date +%y.%m.%d | cut -c2-)"   # 16 Nov 2026 → v6.11.16
git tag --list "$TAG*"
```

If that prints `$TAG`, it is taken (second release that day): append a digit and set it yourself, `TAG=v6.10.051`, then `…052`, checking each with `git tag --list` until one is free. This is the existing convention; do not use `v6.10.05.1`.

## 3. Preview the GitHub notes

This call creates nothing:

```bash
gh api repos/$REPO/releases/generate-notes -f tag_name="$TAG" \
  -f target_commitish="$SHA" -f previous_tag_name="$PREV" --jq .body
```

This list becomes the GitHub release body.

## 4. One approval

Show the user, in one message:

1. The tag, the commit it will point at (`git log -1 --format='%h %s' "$SHA"`) and the previous tag.
2. The PR list from step 3, and that publishing **starts the production deploy**.
3. Anything you could not establish (for example a change that depends on another release being live).

Wait for a yes. An earlier "do the release" is not approval of a release they have not seen.

## 5. Publish

```bash
gh release create "$TAG" --repo $REPO --target "$SHA" --title "$TAG" \
  --generate-notes --notes-start-tag "$PREV"
gh run list --repo $REPO --workflow aws_prod.yml --limit 1 --json url,status --jq '.[0]'
```

`$SHA` is the commit the user approved; never swap it for `master`, which may have moved.

Report: the release URL and the deploy run URL and its status. If the user wants to know when it is live, `gh run watch <id> --repo $REPO --exit-status`. Then offer the Slack notes as a separate step: "Want me to write the release notes for #product-dashboard?" (`posting-backend-release-notes`).

## If something goes wrong

- **`gh release create` fails:** nothing was deployed. Report the error.
- **The deploy run fails after publishing:** report it with the run URL. Do not delete the release or tag, and do not re-publish, without the user saying so.
- **A hotfix release** (a fix merged straight to master) uses the same steps; title it `<TAG> Hot Fix`.
