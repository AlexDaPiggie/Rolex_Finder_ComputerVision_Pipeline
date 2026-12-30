# Installs and user opinions: agent skills for writing LinkedIn posts

All numbers were read on 2026-12-30 unless another date is given. Pages were read through a fetch tool that summarises with a small model, so re-check any quote at its link before printing it verbatim. Reddit could not be accessed (blocked to the search tool), so there is NO Reddit evidence here. X, YouTube and LinkedIn-native user comments were also not captured.

## Q1. Registry results, install counts, security audits

### Takeaway
The high install counts belong to general marketing and writing skills (coreyhaines31/marketingskills, blader/humanizer). Dedicated LinkedIn post-writing skills on skills.sh are small (about 1.5K-4K installs), apart from one vendor skill with an odd count, and several have failed or warning audits.

### Cited Findings

skills.sh search for "linkedin" (mostly ads, lookup and automation, not writing):
- code.deepline.com/linkedin-url-lookup 51,511; spirit-sh/superpowers/linkedin-thought-leadership-posts 16,873; paramchoudhary/resumeskills/linkedin-profile-optimizer 16,677; coreyhaines31/marketingskills/ad-creative 178,978; .../social 133,283; .../ads 123,266; .../social-content 67,019 — [skills.sh API](https://skills.sh/api/search?q=linkedin&limit=20)

skills.sh search for "linkedin-post":
- spirit-sh/superpowers/linkedin-thought-leadership-posts 16,873; kostja94/marketing-skills/linkedin-posts 4,052; social-media-skills/skills/linkedin-post-writer 2,569; sergebulaev/linkedin-skills/linkedin-marketing 2,648; blacktwist/social-media-skills/post-writer-sms 2,371; charlie947/social-media-skills/pinned-comment 2,240; ognjengt/founder-skills/linkedin-writer 1,591; langchain-ai/deepagents/social-media 2,800 — [skills.sh API](https://skills.sh/api/search?q=linkedin-post&limit=15)

"social content":
- coreyhaines31 content-strategy 213,578; social 133,283; social-content 67,019; then spirit-sh ai-social-media-post-generator 20,283; anthropics/knowledge-work-plugins/social-content-engine 682; sickn33 social-content 572 — [skills.sh API](https://skills.sh/api/search?q=social-content&limit=15)

"copywriting":
- coreyhaines31 copywriting 303,988; copy-editing 194,170; miqdadbadjuber/anti-slop/antislop-copywriting 16,424; leonxlnx/taste-skill/taste-copywriting 12,160; samber/cc-skills/copywriting-hooks 7,457 — [skills.sh API](https://skills.sh/api/search?q=copywriting&limit=15)

"humanizer" (English-relevant):
- blader/humanizer 18,611; softaworks/agent-toolkit/humanizer 4,571; samber humanizer-en-asd-ste100 3,767; aboudjem/humanizer-skill 1,832; nousresearch/hermes-agent/humanizer 1,510; zed-industries/zed/humanizer 1,322. The top result overall is a Chinese one, op7418/humanizer-zh 66,551 — [skills.sh API](https://skills.sh/api/search?q=humanizer&limit=15)

Skill pages (installs, GitHub stars of the repo, first seen, audits as Gen Agent Trust Hub / Socket / Snyk):

| Skill | Installs | Stars | First seen | Gen / Socket / Snyk | Source |
|---|---|---|---|---|---|
| coreyhaines31 copywriting | 304.2K | 69.4K | Jan 19, 2026 | Pass / Pass / Pass | [page](https://skills.sh/coreyhaines31/marketingskills/copywriting) |
| coreyhaines31 social | 133.7K | 69.4K | May 14, 2026 | FAIL / Pass / Warn | [page](https://skills.sh/coreyhaines31/marketingskills/social) |
| blader humanizer | 18.7K | 85.8K | Jan 20, 2026 | Pass / Pass / FAIL | [page](https://skills.sh/blader/humanizer/humanizer) |
| spirit-sh linkedin-thought-leadership-posts | 21.5K | not shown | "2 days ago" | Pass / Pass / FAIL | [page](https://skills.sh/spirit-sh/superpowers/linkedin-thought-leadership-posts) |
| sergebulaev linkedin-marketing | 2.7K | 9.5K | Apr 19, 2026 | Warn / no status shown / Warn | [page](https://skills.sh/sergebulaev/linkedin-skills/linkedin-marketing) |
| social-media-skills linkedin-post-writer | 2.6K | 738 | Jul 16, 2026 | Pass / Pass / FAIL | [page](https://skills.sh/social-media-skills/skills/linkedin-post-writer) |

- The `social` skill's Gen Agent Trust Hub failure is dated 2026-12-22, risk CRITICAL: `references/platforms.md` flagged by file-reputation scanners (FileRepMalware), URLs including tgscope.io flagged as phishing, plus command-execution and prompt-injection notes; recommendation "DO NOT USE". Automated scan, not checked by me; could be a false positive — [audit page](https://skills.sh/coreyhaines31/marketingskills/social/security/agent-trust-hub)
- spirit-sh skill needs the separate `belt` CLI and a login to inference.sh, so it is tied to a vendor service — [page](https://skills.sh/spirit-sh/superpowers/linkedin-thought-leadership-posts)
- skills.sh pages show a banner linking a Vercel security bulletin about malicious skills listed on the registry — [page](https://skills.sh/spirit-sh/superpowers/linkedin-thought-leadership-posts)

Other registries:
- ClawHub "linkedin": top items are API/automation skills, not post writers (biostartechnology/linkedin 16,526 downloads, 496 installs; byungkyu/linkedin-api 14,778 / 414; hith3sh/linkedin-social 8,183 / 87). The one style-named item, linkedin-style, has 154 downloads / 3 installs — [ClawHub API](https://clawhub.ai/api/v1/search?q=linkedin)
- skills-hub.ai shows 13 installs for jakeschincariol li-post vs 706 reported for it on skills.sh (read from a search summary, weak) — [skills.sh li-post](https://www.skills.sh/jakeschincariol/linkedin-agent-skill/li-post), [skills-hub.ai](https://skills-hub.ai/skills/linkedin-agent-skill-li-post)
- An automated audit site grades charlie947/social-media-skills "SAFE, quality 61/100" and listed 3,802 stars, 876 forks (date not shown; search summary) — [agentskillshub](https://agentskillshub.top/skill/charlie947/social-media-skills/)

### Inferences
- Install counts for bundle skills (coreyhaines31) likely reflect whole-bundle installs, so they overstate how many people chose that one skill for LinkedIn.
- spirit-sh's count (16,873 in search vs 21.5K on the page, "first seen 2 days ago") does not look like a reliable popularity signal. Possible re-listing or inflation; unproven.
- Low LinkedIn-specific numbers mean "popular and widely respected" cannot honestly be claimed for any dedicated LinkedIn writer skill.

### Gaps
- skillsmp.com and claude-plugins directories were not queried; skills.sh web search page renders empty (API used instead).
- "social" and "social-content" look like old and new names of the same skill (inference, not confirmed), so do not add their counts.
- Audit details for failures other than `social` were not opened.

## Q2. What users and reviewers say (with author status)

### Takeaway
The only real independent user feedback found is about humanizer skills (mostly short HN comments plus a few small blog tests): they remove surface tics but do not add voice or concrete detail. Independent first-hand feedback on LinkedIn-specific writer skills is nearly nonexistent.

### Cited Findings

Hacker News, independent commenters (not authors, as far as the comments show):
- "Worked like a charm." (jamesponddotco, 2026-10-19, after folding humanizer into a voice skill) — [HN](https://news.ycombinator.com/item?id=50153144)
- "using this excellent skill" linking blader/humanizer (sscarduzio, 2026-09-16) — [HN](https://news.ycombinator.com/item?id=49726251)
- "this skill may help", linking blader/humanizer (davidwritesbugs, 2026-09-08) — [HN](https://news.ycombinator.com/item?id=49607141)
- "Skills like Humanizer and avoid-ai-writing help get rid of some of the worst memes" (routelastresort, 2026-10-11) — [HN](https://news.ycombinator.com/item?id=50049162)
- "It's not perfect but definitely catches lots of slop." (moltar, 2026-08-17; also suggests a "simple English" skill) — [HN](https://news.ycombinator.com/item?id=49337155)
- "It removes AI tics, it doesn't add human voice." (wavemode, 2026-11-09, about the STE80 humanizer, a derivative) — [HN](https://news.ycombinator.com/item?id=50433896)
- "even with humanizer skills and all the other bullshit, I can smell it from a mile away" (bdangubic, 2026-09-20) — [HN](https://news.ycombinator.com/item?id=49776554)
- "many humanizers rewrite the text so that even humans have difficulty making sense of it" (nitishr, 2026-10-26, generic) — [HN](https://news.ycombinator.com/item?id=50248128)

Blog tests:
- Alexander Harte (2026-11-18, updated 12-16; promotes own newsletter, starter kit and services; no affiliate links seen): on one AI-written LinkedIn post, detection panel score went 26.1 (original), 37.8 (blader/humanizer), still "flagged"; hand-added (made-up, for the test) specifics gave 64.5. blader 5.0.0 scored 39.9 on 12-19. Versions 4.0.0+ can add details, so check new claims. One post only — [alexanderharte.com](https://www.alexanderharte.com/humanizer-claude-skill/)
- Max Nardit (2026-10-25, updated 11-03; no product pitch seen): 9 blog openings, blader/humanizer 2.5.1. Sentence-length variation barely moved (0.47 to 0.46); invented "our team" incidents in 8 of 9 texts were all kept. Author calls it a demonstration, not a measurement — [nardit.com](https://max.nardit.com/articles/make-claude-write-like-a-human)
- agentskillshub (skill directory; test run 2026-10-07, model judge, 3 texts): blader/humanizer 3/5 on the English post (mid-pack); sloptrim 4.5/5; anti-slop (miqdadbadjuber) 4/5. No rewriter removed structural tells (stated moral, tidy ending) — [agentskillshub](https://agentskillshub.top/best/anti-slop/)

LinkedIn-specific bundles:
- ScaleWise VA test (Alwaz Tahir, 2026-09-14; vendor selling VA/store services and a LinkedIn course) of jakeschincariol's linkedin-agent-skill: humaniser scripts scored a real post 66.4 and a bad one 33.7; automatic word swaps broke grammar ("Right now of e-commerce"); found the comment skill most useful; advises filling the voice file and reading every output — [scalewiseva.com](https://scalewiseva.com/blog/linkedin-agent-skill-tested)
- SCALR review (2026-10-17, updated 11-24; sells AI coaching and lead gen) of a LinkedIn skills repo: read files, did not clearly run the writers; dislikes "viral-ready" formula framing; notes scraping conflicts with LinkedIn's User Agreement — [scalr.sg](https://scalr.sg/blog/linkedin-skills-for-claude/)
- Show HN for sergebulaev/linkedin-skills (2026-09-03) is BY THE AUTHOR, 1 point; its one comment (tbrntbqm): "liked the skills, starred the repo", wished for cold outreach — [HN](https://news.ycombinator.com/item?id=49555534)
- Charlie Hills's statements ("I test every skill on my own accounts") are AUTHOR self-promotion; no independent in-depth review found — [Substack note](https://substack.com/@charliehills/note/c-248482255), [repo](https://github.com/charlie947/social-media-skills)

coreyhaines31/marketingskills:
- Directory/blog reviews call the bundle thorough but say installing it does not supply judgment; advise reading skills before trusting them. Not LinkedIn-specific; weak (search summary, several reviewers may be aggregators) — [growthmethod](https://growthmethod.com/marketing-skills/), [soymarketingultra](https://soymarketingultra.com/en/marketing-skills-ai-agents/)

### Inferences
- GitHub stars and installs show attention, not measured quality; agentskillshub makes the same point about stars.
- Several near-identical "eleven LinkedIn skills" repos exist (Jakeschincariol, maverickmaltin, pedrambuilds, ChrisOMetz). Check which is the original before installing ([search hits](https://github.com/Jakeschincariol/linkedin-agent-skill)).

### Gaps
- No Reddit, X, YouTube comment or LinkedIn user feedback obtained.
- No first-hand account from a software/ML developer using any of these skills to post about projects.

## Q3. Repeated independent recommendations and criticisms

### Takeaway
blader/humanizer is the only skill that several unconnected people recommend. No LinkedIn post-writer skill has repeated independent endorsement.

### Cited Findings
- Independent mentions of blader/humanizer: HN users [sscarduzio](https://news.ycombinator.com/item?id=49726251), [davidwritesbugs](https://news.ycombinator.com/item?id=49607141), [jamesponddotco](https://news.ycombinator.com/item?id=50153144), [routelastresort](https://news.ycombinator.com/item?id=50049162); tested by [Harte](https://www.alexanderharte.com/humanizer-claude-skill/) and [Nardit](https://max.nardit.com/articles/make-claude-write-like-a-human)
- Recurring criticisms: no added voice ([wavemode](https://news.ycombinator.com/item?id=50433896)); no added specifics, still flagged ([Harte](https://www.alexanderharte.com/humanizer-claude-skill/)); invented experiences left in ([Nardit](https://max.nardit.com/articles/make-claude-write-like-a-human)); structural tells survive ([agentskillshub](https://agentskillshub.top/best/anti-slop/)); broken grammar from regex swaps in one bundle's humaniser ([ScaleWise](https://scalewiseva.com/blog/linkedin-agent-skill-tested))
- LinkedIn bundles depend on a voice file; without it output is generic (setup guides, weak, search summary) — [claudecodeclub](https://www.claudecodeclub.ai/free-resources/linkedin-agent-skills)

### Inferences
- For a developer sharing projects, the useful setup is probably: own facts and numbers + own voice samples + a drafting skill (or none) + a humanizer pass as a check, then hand edit. The skill matters less than the raw material.
- Candidates to mention, with caveats: blader/humanizer (best independent support; Snyk fail); coreyhaines31 copywriting (most installed, all audits pass, but not LinkedIn-specific); coreyhaines31 social (LinkedIn-relevant by name, but current Gen audit FAIL); jakeschincariol or sergebulaev bundles (LinkedIn-specific, weak independent evidence).
- Engagement-bait parts of LinkedIn skills (comment prompts, formula hooks) are a risk given LinkedIn's stated stance (Q4).

### Gaps
- Could not verify that the skill content of the `social` skill covers LinkedIn (page text truncated).

## Q4. AI-sounding LinkedIn posts and reach

### Takeaway
LinkedIn says it limits the spread of generic, AI-seeming posts. Engagement studies conflict: detector-vendor or tool-vendor studies find a penalty, a large preprint finds more engagement for AI-assisted posts.

### Cited Findings
- LinkedIn (published 2026-05-20, newsroom page dated June 4): generic content "feels generic or repetitive, even if it appears polished on the surface"; posts that appear AI-generated and lack a clear viewpoint are less likely to spread beyond the immediate network; initial tests identify generic content "94% of the time" (company claim) — [LinkedIn News](https://news.linkedin.com/2026/keeping-conversations-real-on-linkedin)
- Flypost study (data Apr-Sep 2026, verified 10-21; sells an AI LinkedIn writing tool): 2,016 posts, 336 B2B creators, Pangram detector; within 236 creators, AI-written posts got about 24% fewer reactions, about 12% fewer comments; about 6 in 10 did worse, 4 in 10 better; cannot prove causation — [flypost.io](https://www.flypost.io/learn/ai-generated-linkedin-posts-study)
- Wu et al. preprint (2026-11-26, not peer-reviewed): 995,629 posts, 420,288 authors; AI-generated or AI-edited posts got MORE comments and reactions than the same authors' other posts, partly explained by length, fewer links, more asks to engage — [arXiv 2611.35492](https://arxiv.org/abs/2611.35492)
- LigoSocial (tool vendor): 134,522 posts, AI-reading posts 21% less engagement. Page returned 403; figure from search summary only, weak — [ligosocial](https://ligosocial.com/research/ai-linkedin-posts)
- Originality.ai (detector vendor): reported 45% lower engagement for likely-AI posts in an earlier sample (search summary, weak); its July 2026 data classed 81.2% of 5,000 posts as "Likely AI" — [velut summary](https://www.velut.ai/en/blog/ai-written-linkedin-posts-engagement), [Originality.ai](https://originality.ai/blog/linkedin-ai-study-engagement)

### Inferences
- Safest reading: AI help is not clearly harmful; generic text with no personal viewpoint or specifics is the risk. Judge a skill by whether it asks for your real facts and voice and avoids inventing experiences.

### Gaps
- No independent data on false positives of LinkedIn's classifier; no study specific to developer/ML project posts.
