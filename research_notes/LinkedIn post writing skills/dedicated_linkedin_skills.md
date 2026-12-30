# Dedicated LinkedIn post writing agent skills (SKILL.md) on GitHub

All numbers pulled live on 2026-12-30 via `gh api` and the skills.sh search API (`https://skills.sh/api/search?q=...`). "Open issues" = open issues only (no PRs). Skill files were read as data; nothing installed or run. Several were read in part (first several thousand characters or targeted sections).

## Which GitHub repos contain a skill dedicated to LinkedIn posts, and how popular are they?

### Takeaway
Two repos are clearly popular: `sergebulaev/linkedin-skills` (LinkedIn-only bundle) and `charlie947/social-media-skills`. Everything else is either a small skill inside a bigger repo or a standalone skill with very few stars.

### Cited Findings

Ranked list (popularity first, then fit for a developer writing about their own projects):

| # | Repo / skill path | Stars / forks | Whose stars? | Skills.sh installs (this skill) | Last commit (skill / repo) | Open issues | License |
|---|---|---|---|---|---|---|---|
| 1 | sergebulaev/linkedin-skills - `skills/linkedin-post-writer` | 9,588 / 1,230 | LinkedIn-only bundle of 12 skills | 254 | 2026-12-04 / 12-29 | 5 | MIT |
| 2 | charlie947/social-media-skills - `skills/post-writer` | 5,054 / 1,077 | 17-skill social bundle | 2,344 | 2026-12-29 / 12-29 | 6 | MIT |
| 3 | samber/cc-skills - `skills/linkedin-ghostwriting` | 395 / 30 | general bundle, 21 skills | 6,320 | 2026-09-01 / 12-01 | 3 | MIT |
| 4 | social-media-skills/skills - `skills/linkedin-post-writer` | 740 / 140 | 106-skill bundle | 2,569 | 2026-10-14 / 10-15 | 3 | MIT |
| 5 | borghei/Claude-Skills - `tools/linkedin/linkedin-post-writer` | 1,449 / 266 | 420 SKILL.md files | not seen | 2026-12-03 / 12-03 | 0 | MIT + Commons Clause |
| 6 | ognjengt/founder-skills - `skills/linkedin-writer` | 742 / 109 | general founder bundle | 1,591 | 2026-02-09 / 05-18 | 4 | MIT |
| 7 | Varnan-Tech/opendirectory - `skills/linkedin-post-generator` | 735 / 83 | 65-skill bundle | not seen | 2026-09-16 / 10-17 | 1 | MIT |
| 8 | marian-kamenistak/linkedin-post-writing-skill - `files/LinkedIn_SKILL.md` | 57 / 10 | the skill itself | not seen | 2026-03-01 | 0 | MIT |
| 9 | shwetankg07/linkedin-writing - `SKILL.md` | 0 / 0 | the skill itself | not seen | 2026-10-10 | 0 | MIT |

- Sources for the table rows: [1](https://github.com/sergebulaev/linkedin-skills), [2](https://github.com/charlie947/social-media-skills), [3](https://github.com/samber/cc-skills), [4](https://github.com/social-media-skills/skills), [5](https://github.com/borghei/Claude-Skills), [6](https://github.com/ognjengt/founder-skills), [7](https://github.com/Varnan-Tech/opendirectory), [8](https://github.com/marian-kamenistak/linkedin-post-writing-skill), [9](https://github.com/shwetankg07/linkedin-writing); installs: [skills.sh](https://skills.sh/)
- #1 repo created 2026-04-14, 40 watchers. #2 created 2026-04-22, 41 watchers. - [API 1](https://api.github.com/repos/sergebulaev/linkedin-skills), [API 2](https://api.github.com/repos/charlie947/social-media-skills)
- An automated third-party bot opened an issue on #1 (2026-12-27): of 297 accounts engaging in a 24 h window, 25 (8.4%) "likely fake", 58 "suspicious", 3 campaigns detected; its own repo classification was "clean", coverage incomplete, and it says it is not an accusation. - [Issue 111](https://github.com/sergebulaev/linkedin-skills/issues/111)
- The #1 README asks users to star the repo and says directories rank by star count. - [README](https://github.com/sergebulaev/linkedin-skills#readme)
- Other dedicated skills with little traction: kvsdileep/linkedin-writer 22 stars (no license); sarveshtalele/linkedin-content-skill 12; attainmentlabs/linkedin-algorithm-skill 10 (no license); noah-vl/linkedin-post-max 6; sivasurend/worlds-greatest-linkedin-post-writer-skill 4; TaplioOfficial/taplio-linkedin-plugin 3; liftli-ai/linkedin-agent-skills 5; alexis-morain/verbatim-linkedin 2. inbharatai/claude-skills (50 stars) has a generic `skills/linkedin-post`; OpenClaudia/openclaudia-skills (785 stars, multi-skill) has `skills/linkedin-content`, last touched 2026-02-12. BenAIOS/benai-skills (96 stars) has `bens-linkedin-post-writer`, which writes in one specific person's voice. - [GitHub search](https://github.com/search?q=linkedin+post+skill&type=repositories)
- Excluded as automation/outreach, not writing: Linked-API/linkedin-skills (123 stars). - [Repo](https://github.com/Linked-API/linkedin-skills)

### Install commands (quoted from READMEs, not run)
- #1: `/plugin marketplace add sergebulaev/linkedin-skills` then `/plugin install linkedin-skills@linkedin-skills`; Codex `codex plugin marketplace add sergebulaev/linkedin-skills` + `codex plugin add linkedin-skills@linkedin-skills`; or `npx skills add sergebulaev/linkedin-skills` - [README](https://github.com/sergebulaev/linkedin-skills#readme)
- #2: `/plugin marketplace add charlie947/social-media-skills` then `/plugin install social-media-skills` - [README](https://github.com/charlie947/social-media-skills#readme)
- #3: `npx skills add https://github.com/samber/cc-skills --skill linkedin-ghostwriting` (README shows this form with another skill name; substituted here), or `/plugin marketplace add samber/cc` + `/plugin install cc-skills@samber` - [README](https://github.com/samber/cc-skills#readme)
- #4: `npx skills add social-media-skills/skills`, or `/plugin marketplace add social-media-skills/skills` + `/plugin install social-media-skills@social-media-skills` - [README](https://github.com/social-media-skills/skills#readme)
- #5: `/plugin marketplace add borghei/Claude-Skills`, or `npx @borghei/claude-skills add <skill>` - [README](https://github.com/borghei/Claude-Skills#readme)
- #7: `npx "@opendirectory.dev/skills" install linkedin-post-generator --target claude` - [README](https://github.com/Varnan-Tech/opendirectory#readme)
- #8: upload the 4 files in `files/` to a Claude Project (not a Claude Code plugin) - [README](https://github.com/marian-kamenistak/linkedin-post-writing-skill#readme)

### Inferences
- Stars and installs disagree: #1 has the most stars but only 254 skills.sh installs on the post writer; #3 has few stars but 6,320 installs. Plugin-marketplace installs are probably not counted by skills.sh, so neither number alone measures use.
- "Widely respected" is weakly supported for all of them: popularity numbers exist, independent reviews mostly do not.
- Install counts can be noisy: a `spirit-sh/superpowers` LinkedIn entry shows 16,873 installs on skills.sh while the GitHub repo of that name has 0 stars and was created 2026-12-22 ([repo](https://github.com/spirit-sh/superpowers)). It was left out of the ranking.

### Gaps
- Stargazer lists could not be read (REST returned 404, GraphQL returned empty), so star authenticity was not checked independently.
- No Reddit threads or independent user reviews found in two web searches; coverage found for #1 is mostly the author's own posts and aggregator listings ([author's DEV post](https://dev.to/sergebulaev/what-400-viral-linkedin-posts-taught-me-16-hook-formulas-now-open-source-claude-code-skills-316m), [heatdrop editorial](https://heatdrop.ai/editorial/sergebulaev/linkedin-skills/2026-09-13)).
- GitHub code search is capped and unranked, so small repos may be missing.

## What does each top skill actually do? Strengths and weaknesses

### Takeaway
#1 is the most feature-rich (hooks, voice profile, no-invented-facts rules, humanizer) but heavy and growth-hack flavored; #2 is a simple voice-first workflow; `shwetankg07/linkedin-writing` fits a developer sharing projects best but has no adoption.

### Cited Findings

**#1 sergebulaev linkedin-post-writer** - [SKILL.md](https://github.com/sergebulaev/linkedin-skills/blob/main/skills/linkedin-post-writer/SKILL.md), [voice rules](https://github.com/sergebulaev/linkedin-skills/blob/main/references/voice-rules.md)
- 20 hook formulas with cited engagement figures, chosen by goal (comments/reposts/likes/saves); offers 2-3 hooks on different ideas; modes for notes, transcript, or "pair" (author writes, skill only fills brackets).
- Voice: optional Voice Profile, Story Bank, rubric and approved "gold" posts in a local memory folder.
- Honesty rules: missing opinions marked `[MY TAKE]`, quotes checked word for word, never invent figures.
- Formatting: hook in first 210 chars, default 900-1,300 chars, 0-2 hashtags, links in first comment, no question opener; humanizer pass with word blacklist and em-dash cap.
- Strength: most complete. Weaknesses: long instructions, depends on Python helper scripts and shared reference files (not a single copy-paste SKILL.md); some formulas are engagement tactics (comment-gate lead magnet, "R.I.P." obituary); engagement multipliers are partly the author's own corpus or vendor data; voice-rules file is titled for comments and tells the writer to use `..` as a soft pause, a personal tic.
- Open issues include "comment-drafter claims firsthand experience the user never gave" (2026-12-07) and a humanizer regex failing on Python 3.11+ (2026-12-26). - [Issues](https://github.com/sergebulaev/linkedin-skills/issues)

**#2 charlie947 post-writer** - [SKILL.md](https://github.com/charlie947/social-media-skills/blob/main/skills/post-writer/SKILL.md)
- Requires `about-me.md` + `voice.md` built by `voice-builder` (short interview + 3-5 writing samples). Asks topic and reference posts, proposes 3 angles and a framework (PAS, how-to, story-lesson, contrarian), then drafts in a code block; max 3 revision rounds.
- Rules: no em dashes, 150-300 words, no hashtags or engagement bait unless your voice uses them, British English unless voice file says otherwise, never invent facts or metrics.
- Companion `hook-generator` makes 6 two-line hooks (40 chars each) and explicitly follows "clickbait principles". - [hook-generator](https://github.com/charlie947/social-media-skills/blob/main/skills/hook-generator/SKILL.md)
- Strength: light, readable, voice-first. Weakness: little LinkedIn-specific or anti-slop guidance in post-writer itself; relies on the quality of your voice files; question-heavy flow.

**#3 samber linkedin-ghostwriting** - [SKILL.md](https://github.com/samber/cc-skills/blob/main/skills/linkedin-ghostwriting/SKILL.md)
- Interview of 8-14 questions (needs 1 metric, 1 counter-intuitive insight, 2-3 step mechanism, 1 CTA), then 3-5 hooks, then body with mobile formatting; suggests running a separate humanizer; has hook-framework and example references and evals.
- Strength: forces concrete material; no scripts. Weaknesses: B2B conversion/founder slant; says "use bullet points heavily", unicode bold, and a "Mindfuck" psychology lever; no voice matching in the skill.

**#4 social-media-skills linkedin-post-writer** - [SKILL.md](https://github.com/social-media-skills/skills/blob/main/skills/linkedin-post-writer/SKILL.md)
- Reads brand-profile and voice files, one idea per post, delegates hook to a sibling `hook-writer` skill, formats for dwell time, avoids "broetry" and engagement bait, links in first comment; has examples, anti-cringe reference and evals.
- Strength: sensible anti-cringe stance. Weakness: depends on sibling skills and foundation files; marketer framing.

**#5 borghei linkedin-post-writer** - [SKILL.md](https://github.com/borghei/Claude-Skills/blob/main/tools/linkedin/linkedin-post-writer/SKILL.md)
- Ranks 14 opening patterns by what material you actually have (`angle_picker.py`), then a 15-check pre-publish gate (`post_gate.py`). Will not invent figures. Draft-only: no posting or fetching. Voice and AI-tell audit live in a sibling `linkedin-humanizer`.
- Strength: rigorous, honest. Weakness: script-driven; Commons Clause forbids selling.

**#7 Varnan linkedin-post-generator** - [SKILL.md](https://github.com/Varnan-Tech/opendirectory/blob/main/skills/linkedin-post-generator/SKILL.md)
- Takes a URL, article, GitHub PR or "something I built" and makes a post: audience, format, hook formula, self-QA. Developer-relevant input types.
- Weakness: very rigid bans (no "can", "may", "could", "just", "however", no passive voice, no hashtags) likely to make stiff text.

**#6 ognjengt linkedin-writer** - [SKILL.md](https://github.com/ognjengt/founder-skills/blob/main/skills/linkedin-writer/SKILL.md)
- Produces 2 "viral" posts in two formats from 7 templates and a library of viral examples; reads optional `FOUNDER_CONTEXT.md`. Template-viral style; stale since Feb.

**#8 marian-kamenistak** - [README](https://github.com/marian-kamenistak/linkedin-post-writing-skill#readme)
- Voice profile, 40+ banned words, anti-AI guide, post examples, weekly routine. Built for Claude Projects around the author's leadership-coaching posts; needs rewriting for your voice. (README read only.)

**#9 shwetankg07 writing-linkedin-posts** - [SKILL.md](https://github.com/shwetankg07/linkedin-writing/blob/main/SKILL.md)
- Aimed at posts about a project/repo/launch. Pull facts from README, `git log`, `gh`; shape: two-line hook, one real problem, one hard finding or mistake, short list, dry close, links in first comment; no "Thrilled to announce", no bait; `voice.md` override; `check.py` linter; plain-text output.
- Strength: best developer fit, short, honest. Weakness: 0 stars, very new, unproven; prescriptive single style.

### Inferences
- For a software/ML developer: start with #2 (popular, simple, safe, voice-first) or #1 (if wanting hooks plus humanizer and accepting weight); borrow rules from #9 (fact-checking from repo, "tell the hard part").

### Gaps
- No skill was run, so output quality is judged from instructions only.

## Safety concerns: scripts, cookies, auto-posting, API keys, scraping

### Takeaway
None of the reviewed top skills asks for a LinkedIn login cookie. #1, #2 and #7 have optional paths that send data to third parties (posting via Publora/Composio, scraping via Apify); skip those keys and they are draft-only as described.

### Cited Findings
- #1: all keys optional. `PUBLORA_API_KEY` enables posting/scheduling after approval; `APIFY_TOKEN` runs "no-cookies" LinkedIn scrapers (posts, comments, engagers); `PIXFARO_TOKEN` generates images. Without keys it is draft-only. - [.env.example](https://github.com/sergebulaev/linkedin-skills/blob/main/.env.example), [apify_client.py](https://github.com/sergebulaev/linkedin-skills/blob/main/lib/apify_client.py), [publora_client.py](https://github.com/sergebulaev/linkedin-skills/blob/main/lib/publora_client.py)
- #1: ships Python scripts the skill asks the agent to run (memory lookup). Security policy says scripts call only Apify, Publora, Pixfaro; one path executes a command for an optional custom poster set by shell env var `LINKEDIN_SKILLS_CUSTOM_POSTER` (ignored in `.env`). This is the maintainer's claim, not audited here. - [SECURITY.md](https://github.com/sergebulaev/linkedin-skills/blob/main/SECURITY.md)
- #1: `.claude/skills/*` are git symlinks; a third-party summary reports they can arrive as plain text files on Windows so no skills load when cloning (plugin install is the other route). Symlinks confirmed in the tree; Windows failure not verified. - [tree](https://github.com/sergebulaev/linkedin-skills/tree/main/.claude/skills), [heatdrop](https://heatdrop.ai/editorial/sergebulaev/linkedin-skills/2026-09-13)
- #2: post-writer says drafting does not authorize publishing. `post-scorer` can pull your own post history via a paid Apify actor (`apimaestro/linkedin-profile-posts`), tells the agent to confirm cost and never scrape comments. No runtime scripts found (only a test and a validate script). - [post-scorer](https://github.com/charlie947/social-media-skills/blob/main/skills/post-scorer/SKILL.md)
- #3: no scripts in the skill folder; frontmatter allows Read, Edit, Write, Glob, Grep, Agent, AskUserQuestion. - [SKILL.md](https://github.com/samber/cc-skills/blob/main/skills/linkedin-ghostwriting/SKILL.md)
- #5: two local Python scripts; skill states no posting, scheduling or fetching. Script code not reviewed. - [SKILL.md](https://github.com/borghei/Claude-Skills/blob/main/tools/linkedin/linkedin-post-writer/SKILL.md)
- #7: optional direct posting through Composio with `COMPOSIO_API_KEY`, after confirmation. - [SKILL.md](https://github.com/Varnan-Tech/opendirectory/blob/main/skills/linkedin-post-generator/SKILL.md)
- BenAI's writer may use Apify for YouTube/web sources and says never to scrape LinkedIn. - [SKILL.md](https://github.com/BenAIOS/benai-skills/blob/main/shared-skills/bens-linkedin-post-writer/SKILL.md)

### Inferences
- Third-party LinkedIn scraping may conflict with LinkedIn's terms even without cookies; for writing only, there is no need to add any of these keys.
- `npx` installers run remote package code; review before use.

### Gaps
- No script was audited line by line; hooks/permissions of whole plugin bundles not fully reviewed.
- LinkedIn's current terms were not fetched.
