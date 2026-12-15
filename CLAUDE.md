# Pawan website and app (this branch)

## Fresh-eyes review before saying "done" (owner's request)

After any change to the website (`docs/`) or the app screens
(`android/app/src/main/assets/www/`), and before telling the owner it is done:

1. Start the `site-reviewer` subagent (Agent tool, `subagent_type: "site-reviewer"`) and
   give it only the screens that changed (for example `app/#/prayer`, `site #books`).
   Do not give it the diff, your plan or how you made the change.
   If that agent type is not available, run `node .claude/review/site_review.cjs -o review-site`
   and review the screenshots yourself as `.claude/agents/site-reviewer.md` describes.
2. Fix what it marks `fix first`, then tell the owner in one short Badini line what the
   review caught and what you fixed.
3. Once the site is live, run it again with `--url https://pawankurdi.pages.dev`
   (the newest YouTube clips, `/yt`, only work there).

`review-site/` and `review-live/` are scratch output and stay out of git.
