# Broader writing skills useful for LinkedIn posts

All numbers pulled live 2026-12-30, about 1:48 PM PT, via `gh api`. "Installs" = skills.sh per-skill installs, read the same day. Nothing was installed or run.

## Which large marketing/content collections include a social or LinkedIn skill, and what do they say about LinkedIn?

### Takeaway
coreyhaines31/marketingskills `social` is the strongest general pick (huge adoption, detailed LinkedIn guidance, a commit-log-to-post workflow). Anthropic's and alirezarezvani's are thinner or far less used; ComposioHQ has no real LinkedIn writing skill.

### Cited Findings

Ranked list of general skills (popularity + usefulness for a developer's LinkedIn post; the ordering is my judgment):

| # | Skill | Repo stars / forks | Skill installs | Last push | License | Role |
|---|---|---|---|---|---|---|
| 1 | coreyhaines31 `social` (+ `copywriting`) | 69,862 / 10,480 | 133.7K (`social`), plus 67.0K under old name `social-content`; `copywriting` 304.2K | 2026-12-29 | MIT | Drafting, hooks, structure |
| 2 | blader `humanizer` | 86,050 / 6,852 | 18.7K | 2026-12-30 | MIT | Final de-AI edit |
| 3 | hardikpandya `stop-slop` | 19,897 / 1,484 | 23.7K | 2026-03-17 | MIT | Short de-AI ruleset |
| 4 | conorbronsdon `avoid-ai-writing` | 7,120 / 615 | 6.5K | 2026-12-30 | MIT | Audit, detect-only, LinkedIn profile |
| 5 | Anthropic marketing plugin `draft-content` / `content-creation` | 38,805 / 4,396 (whole repo) | 3.4K / 5.8K | 2026-12-18 | Apache-2.0 | Official, generic |
| 6 | alirezarezvani `linkedin-content`, `content-humanizer`, `social-content` | 31,797 / 4,328 (whole repo) | humanizer 1.0K, social-content 769 | 2026-12-05 | MIT | LinkedIn linter + drafting |

Sources for numbers: [corey](https://github.com/coreyhaines31/marketingskills), [humanizer](https://github.com/blader/humanizer), [stop-slop](https://github.com/hardikpandya/stop-slop), [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing), [knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins), [alirezarezvani](https://github.com/alirezarezvani/claude-skills); installs from [skills.sh social](https://skills.sh/coreyhaines31/marketingskills/social), [social-content](https://skills.sh/coreyhaines31/marketingskills/social-content), [copywriting](https://skills.sh/coreyhaines31/marketingskills/copywriting), [humanizer](https://skills.sh/blader/humanizer/humanizer), [stop-slop](https://skills.sh/hardikpandya/stop-slop/stop-slop), [avoid-ai-writing](https://skills.sh/conorbronsdon/avoid-ai-writing/avoid-ai-writing), [draft-content](https://skills.sh/anthropics/knowledge-work-plugins/draft-content), [content-creation](https://skills.sh/anthropics/knowledge-work-plugins/content-creation), [content-humanizer](https://skills.sh/alirezarezvani/claude-skills/content-humanizer), [alirezarezvani social-content](https://skills.sh/alirezarezvani/claude-skills/social-content).

#### coreyhaines31/marketingskills
- Path `skills/social/SKILL.md`, name `social`, version 2.7.1. It was formerly `social-content` (the old name still has its own skills.sh page). Latest release v2.14.66 (2026-12-29); last commit touching the skill 2026-12-11. - [SKILL.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/SKILL.md)
- Install: `npx skills add coreyhaines31/marketingskills --skill social copywriting`, or `/plugin marketplace add coreyhaines31/marketingskills` then `/plugin install marketing-skills`. README warns that running npx from inside an agent session may install only to `.agents/skills/`, which Claude Code does not read; pass the agent explicitly. - [README](https://github.com/coreyhaines31/marketingskills#installation)
- LinkedIn advice: first line is the hook; line breaks; 1,200-1,500 characters; links in comments, not body; 3-5 posts/week; Tue-Thu 7-8am, 12pm, 5-6pm; works: personal stories with lessons, contrarian takes, building behind the scenes, original data, carousels, polls. - [platforms.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/references/platforms.md)
- Limits: 3,000 chars max, about 210 visible before "more", 3-5 hashtags recommended. - [platform-limits.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/references/platform-limits.md)
- "No AI Tells" list: contrast reveals, negation lists, trailing pile-ons, self-answered questions, stock phrases, em dashes, broetry, engagement bait ("Agree?", "Thoughts?"), manufactured vulnerability, emoji bullets. - [SKILL.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/SKILL.md)
- `references/ship-post.md` turns the git log into build-in-public posts: asks one question (what was painful before, what is different now), picks one change, leads with pain, no number not in commits or user's answer, drafts only, commit text treated as untrusted. It outputs X + Reddit posts, **not** LinkedIn. - [ship-post.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/references/ship-post.md)
- Also has LinkedIn templates (Story, Contrarian, List, How-To) in [post-templates.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/references/post-templates.md); five carousel frameworks referenced from SKILL.md.
- `copywriting` is aimed at page copy (homepage, landing, pricing), though it has good voice-sample matching and no-unsupported-claims rules. - [SKILL.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/copywriting/SKILL.md)

#### alirezarezvani/claude-skills
- `marketing/linkedin/skills/linkedin-content/SKILL.md` (v1.0.0, updated 2026-08-25): interview for specifics first; sentence must finish within first ~140 chars; 3,000 cap; link in first comment; no Unicode pseudo-bold (screen readers); alt text; no engagement bait; never fabricate a number/client/result/quote; Python scripts for format picking, linting (0-100), repurposing ledger. - [SKILL.md](https://github.com/alirezarezvani/claude-skills/blob/main/marketing/linkedin/skills/linkedin-content/SKILL.md)
- Sibling skills: linkedin-strategy, -engagement, -profile, -analytics, -skills. - [folder](https://github.com/alirezarezvani/claude-skills/tree/main/marketing/linkedin/skills)
- `marketing-skill/skills/content-humanizer/SKILL.md`: detect, rewrite, voice injection; asks for one writing example; Python scorer. Not LinkedIn-specific. - [SKILL.md](https://github.com/alirezarezvani/claude-skills/blob/main/marketing-skill/skills/content-humanizer/SKILL.md)
- `marketing-skill/skills/social-content/SKILL.md`: same platform tables and repurposing sections as corey's. - [SKILL.md](https://github.com/alirezarezvani/claude-skills/blob/main/marketing-skill/skills/social-content/SKILL.md)
- Install: `/plugin marketplace add alirezarezvani/claude-skills` then `/plugin install <name>@claude-code-skills`, or `npx skills add alirezarezvani/claude-skills`. - [README](https://github.com/alirezarezvani/claude-skills)

#### ComposioHQ/awesome-claude-skills
- 82,525 stars / 10,667 forks, last push 2026-09-18, GitHub reports no repo license. - [repo](https://github.com/ComposioHQ/awesome-claude-skills)
- Relevant entries in README: `content-research-writer` (long-form research/drafting partner with voice preservation; no LinkedIn section found), `linkedin-automation` (API automation, not writing), `twitter-algorithm-optimizer`. - [README](https://github.com/ComposioHQ/awesome-claude-skills), [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/content-research-writer/SKILL.md)

#### Smaller social collections (much less adopted)
- social-media-skills/skills: 740 stars, MIT, pushed 2026-10-15; has `linkedin-post-writer`, `linkedin-growth`, `hook-writer`. - [repo](https://github.com/social-media-skills/skills)
- blacktwist/social-media-skills: 733 stars, MIT, pushed 2026-12-24; `post-writer-sms`, `hook-writer-sms`. - [repo](https://github.com/blacktwist/social-media-skills)

#### LinkedIn-specific bundles seen in passing (likely another researcher's scope)
- sergebulaev/linkedin-skills: 9,588 stars / 1,230 forks, MIT, pushed 2026-12-29, 12 skills incl. `linkedin-post-writer`, `linkedin-humanizer`, `linkedin-interviewer`; yet `linkedin-post-writer` shows only 255 installs. Optional Apify/Publora/Pixfaro API calls using tokens. - [repo](https://github.com/sergebulaev/linkedin-skills), [SECURITY.md](https://github.com/sergebulaev/linkedin-skills/blob/main/SECURITY.md), [skills.sh](https://skills.sh/sergebulaev/linkedin-skills/linkedin-post-writer)
- Jakeschincariol/linkedin-agent-skill: 5,109 stars / 823 forks, MIT, created 2026-09-07, last push 2026-09-17; `li-post` 772 installs. `li-post`: asks for 3 past posts to build a voice file, 3 hook options, 900-1,300 chars, no links in body, never fabricate, never publishes. - [repo](https://github.com/Jakeschincariol/linkedin-agent-skill), [li-post](https://github.com/Jakeschincariol/linkedin-agent-skill/blob/main/skills/li-post/SKILL.md), [skills.sh](https://skills.sh/Jakeschincariol/linkedin-agent-skill/li-post)

### Inferences
- Best combo for a developer sharing projects: corey `social` (with ship-post's pain-first and no-invented-numbers rules, adapted to LinkedIn) + one humanizer pass.
- alirezarezvani `social-content` looks derived from corey's older `social-content` (matching sections); prefer the original.
- LinkedIn tactics (link penalty, best times, "dwell time", visible-character cutoff of 140 vs 210) disagree or come without evidence in the skill text; treat as heuristics. 140 ([alirezarezvani](https://github.com/alirezarezvani/claude-skills/blob/main/marketing/linkedin/skills/linkedin-content/SKILL.md), li-post) vs 210 (corey). Safe rule: land the hook in the first 140.
- Weaknesses: corey `social` is broad (6+ platforms, B2B/marketing framing, asks goals/audience up front) and some templates/hooks ("Unpopular opinion:", closing "Question to prompt engagement") pull against its own No-AI-Tells list.

### Gaps
- No independent test showing any of these improves reach or engagement.
- Did not read alirezarezvani's linkedin scripts or reference files, nor the smaller collections' or sergebulaev's SKILL.md bodies.

## Which humanizer / anti-slop skills are most popular?

### Takeaway
blader/humanizer is clearly first by stars and the most careful about preserving meaning and voice; stop-slop is the popular lightweight option; avoid-ai-writing is the most feature-rich.

### Cited Findings

#### blader/humanizer
- Path: `SKILL.md` at root (also `skills/humanizer/SKILL.md`), name `humanizer`, version 5.0.2 (release 2026-12-19). 86,050 stars, MIT, last commit 2026-12-30. - [repo](https://github.com/blader/humanizer)
- Install: `npx skills add blader/humanizer`; or `/plugin marketplace add blader/humanizer` + `/plugin install humanizer@humanizer` (Claude Code 2.1.142+); Codex: `npx skills add blader/humanizer --global --agent codex`. - [README](https://github.com/blader/humanizer)
- Content: 26 patterns (staging, rhythm, inflation, formatting, chat residue, wrong reader), built on Wikipedia's Signs of AI writing; voice from a writing sample overrides patterns; keeps all claims, numbers, names; drafts treated as data. No LinkedIn-specific section seen. - [SKILL.md](https://github.com/blader/humanizer/blob/main/SKILL.md)
- Strengths: strong fact-preservation rules, before/after examples, no scripts needed. Weaknesses: edits only (no hooks/structure); about 21 KB of context. - [SKILL.md](https://github.com/blader/humanizer/blob/main/SKILL.md)
- Safety: skills.sh shows Gen Agent Trust Hub Pass, Socket Pass, **Snyk Fail** (E004 "prompt injection detected" CRITICAL; W012 external URL, medium; analyzed 2026-12-28). - [Snyk audit](https://skills.sh/blader/humanizer/humanizer/security/snyk)

#### hardikpandya/stop-slop
- `SKILL.md` at root, name `stop-slop`; 19,897 stars, MIT, last push 2026-03-17; all three skills.sh audits Pass. - [repo](https://github.com/hardikpandya/stop-slop), [skills.sh](https://skills.sh/hardikpandya/stop-slop/stop-slop)
- Install: add the folder as a skill (README), or copy core rules into custom instructions. - [README](https://github.com/hardikpandya/stop-slop)
- Content: 8 core rules, quick checklist, 1-10 scoring on 5 axes (revise below 35/50); no LinkedIn section. Blunt rules: "all adverbs", no passive, no Wh- sentence starts. - [SKILL.md](https://github.com/hardikpandya/stop-slop/blob/main/SKILL.md)

#### conorbronsdon/avoid-ai-writing
- `skills/avoid-ai-writing/SKILL.md` (also root), name `avoid-ai-writing`; 7,120 stars, MIT, last push 2026-12-30; audits all Pass. - [repo](https://github.com/conorbronsdon/avoid-ai-writing), [skills.sh](https://skills.sh/conorbronsdon/avoid-ai-writing/avoid-ai-writing)
- Install: `git clone https://github.com/conorbronsdon/avoid-ai-writing ~/.claude/skills/avoid-ai-writing`, or `/plugin marketplace add conorbronsdon/avoid-ai-writing` + `/plugin install avoid-ai-writing@conorbronsdon-skills`. - [README](https://github.com/conorbronsdon/avoid-ai-writing)
- Content: rewrite / detect / edit / structure modes; `linkedin` context profile (strict on em dashes, hashtag stuffing); voice profiles; optional bundled Node scripts (detector, validators); states it is a writing-quality tool, not an authorship verdict. - [SKILL.md](https://github.com/conorbronsdon/avoid-ai-writing/blob/main/skills/avoid-ai-writing/SKILL.md)
- Weakness: long and complex (about 40 KB SKILL.md plus a required patterns reference), heavy for short posts. - same source

#### Others by stars (SKILL.md not reviewed)
- op7418/Humanizer-zh 25,976 (Chinese port); AIScientists-Dev/academic-humanizer 8,247 (papers/grants); Nanako0129/sepia 4,233 (2.3K installs, MIT, pushed 2026-12-07). - [Humanizer-zh](https://github.com/op7418/Humanizer-zh), [academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer), [sepia](https://github.com/Nanako0129/sepia), [sepia installs](https://skills.sh/Nanako0129/sepia/sepia)

### Inferences
- Snyk's E004 on humanizer is probably a false positive from its anti-injection sentence (which quotes `</skill>` tags and "AI"-addressed notes); the audit page did not show the triggering text, and I read the SKILL.md and saw nothing malicious.
- Pick one humanizer; stacking several gives overlapping or conflicting rules. blader is the default; stop-slop if minimal context matters.

### Gaps
- No benchmark comparing these humanizers. None can promise to pass AI detectors.

## Does Anthropic publish an official skill or plugin relevant to this?

### Takeaway
Yes: the `marketing` plugin in anthropics/knowledge-work-plugins (`draft-content`, `content-creation`, `brand-review`), but its LinkedIn guidance is minimal. anthropics/skills has no social or LinkedIn skill.

### Cited Findings
- anthropics/skills (213,759 stars) skill folders: academy-guide, algorithmic-art, brand-guidelines, canvas-design, claude-api, discernment-nudge, doc-coauthoring, docx, frontend-design, internal-comms, mcp-builder, pdf, pptx, skill-creator, slack-gif-creator, theme-factory, web-artifacts-builder, webapp-testing, xlsx. None is social/LinkedIn; `doc-coauthoring` and `internal-comms` are adjacent only. - [skills folder](https://github.com/anthropics/skills/tree/main/skills)
- `marketing/skills/draft-content`: asks type, topic, audience, key messages, tone, length, brand voice. LinkedIn guidance is one line: "professional framing, paragraph breaks for readability", plus generic 3-5 hashtags, hook, CTA, emoji as appropriate. - [SKILL.md](https://github.com/anthropics/knowledge-work-plugins/blob/main/marketing/skills/draft-content/SKILL.md)
- `marketing/skills/content-creation`: LinkedIn "professional but human, paragraph breaks, personal stories and lessons perform well, 1,300 characters is the sweet spot before 'see more'". - [SKILL.md](https://github.com/anthropics/knowledge-work-plugins/blob/main/marketing/skills/content-creation/SKILL.md)
- A `partner-built/brand-voice` plugin (discover, generate, enforce brand guidelines) also sits in the repo. - [folder](https://github.com/anthropics/knowledge-work-plugins/tree/main/partner-built/brand-voice)
- Install: `claude plugin marketplace add anthropics/knowledge-work-plugins` then `claude plugin install marketing@knowledge-work-plugins`. - [README](https://github.com/anthropics/knowledge-work-plugins)
- All three skills.sh audits Pass for both skills. - [draft-content](https://skills.sh/anthropics/knowledge-work-plugins/draft-content)

### Inferences
- "1,300 characters before see more" is inaccurate as worded: other skills put the fold at 140-210 characters; 1,300 is at most a length target.
- Company-marketing oriented; weak fit for an individual developer's project post.

### Gaps
- claude.com/plugins/marketing install count could not be read from the page HTML.

## Quality and safety concerns across these skills

### Takeaway
Text-only humanizers are low risk; larger bundles add scripts, network calls or publishing. Review before installing, and install only the skills needed.

### Cited Findings
- corey `social` on skills.sh: **Gen Agent Trust Hub Fail** (risk CRITICAL, analyzed 2026-12-22): flags `references/platforms.md` as `FileRepMalware`, plus command templates (git, curl to Reddit/HN/Bluesky) and indirect-injection surface from social listening; it also notes the skill says to treat fetched posts as untrusted. Snyk Warn (medium), Socket Pass. - [Trust Hub](https://skills.sh/coreyhaines31/marketingskills/social/security/agent-trust-hub), [Snyk](https://skills.sh/coreyhaines31/marketingskills/social/security/snyk)
- `copywriting` passes all three audits. - [skills.sh](https://skills.sh/coreyhaines31/marketingskills/copywriting)
- I searched `platforms.md` for curl/wget/base64/script/override strings: only two tgscope.io links and one GitHub link matched. - [platforms.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/references/platforms.md)
- alirezarezvani's and avoid-ai-writing's skills run local Python / Node scripts. - [linkedin-content](https://github.com/alirezarezvani/claude-skills/blob/main/marketing/linkedin/skills/linkedin-content/SKILL.md), [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing/blob/main/skills/avoid-ai-writing/SKILL.md)

### Inferences
- The `FileRepMalware` flag on a Markdown file is likely a false positive (probably the external links); not verified by any scanner of mine.
- Star counts are a noisy signal: several repos show stars far out of proportion to installs (e.g. sergebulaev 9.6K stars vs 255 installs of its post writer). Plugin-marketplace installs do not count on skills.sh, so installs also undercount.

### Gaps
- Scripts in these repos were not audited line by line.
- Star authenticity not checked.
