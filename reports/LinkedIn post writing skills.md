# Feed your facts to a simple skill

**Use `voice-builder` + `post-writer` from [charlie947/social-media-skills](https://github.com/charlie947/social-media-skills), then check the draft with [blader/humanizer](https://github.com/blader/humanizer) and edit by hand.** It is a popular, short, voice-first pair that drafts without publishing and forbids invented facts or metrics ([post-writer](https://github.com/charlie947/social-media-skills/blob/main/skills/post-writer/SKILL.md)). This is a judgment on fit, not proof of quality: **no dedicated LinkedIn writing skill has repeated independent praise**. Its 5K stars belong to a 17-skill bundle, and `post-writer` itself has about **2.4K installs** ([skills.sh](https://skills.sh/charlie947/social-media-skills/post-writer)). The most installed dedicated writer with clean audits is samber's `linkedin-ghostwriting` (6.3K), but it leans toward B2B sales posts ([skills.sh](https://skills.sh/samber/cc-skills/linkedin-ghostwriting)). Numbers were read on December 30, 2026, around early afternoon PT.

## The candidates side by side

| Skill | Type | GitHub stars (what they cover) | Installs of this skill | Audits: Gen / Socket / Snyk | Verdict |
|---|---|---|---|---|---|
| [charlie947 `post-writer`](https://skills.sh/charlie947/social-media-skills/post-writer) | LinkedIn/social writer | 5.1K (17-skill bundle) | 2.4K | Pass / Pass / **Warn** | **Pick** |
| [samber `linkedin-ghostwriting`](https://skills.sh/samber/cc-skills/linkedin-ghostwriting) | LinkedIn writer | 395 (21-skill bundle) | 6.3K | Pass / Pass / Pass | Runner-up |
| [sergebulaev `linkedin-post-writer`](https://github.com/sergebulaev/linkedin-skills) | LinkedIn writer | 9.6K (12-skill LinkedIn bundle) | about 255 | Not checked (sibling: [Warn / none shown / Warn](https://skills.sh/sergebulaev/linkedin-skills/linkedin-marketing)) | Feature-rich, heavy |
| [Jakeschincariol `li-post`](https://github.com/Jakeschincariol/linkedin-agent-skill) | LinkedIn writer | 5.1K (bundle) | 706-772 | Not checked | Young, little evidence |
| [coreyhaines31 `social`](https://skills.sh/coreyhaines31/marketingskills/social) | Social, incl. LinkedIn | about 70K (marketing bundle) | 133.7K | **Fail** / Pass / Warn | Most adopted, hold |
| [blader `humanizer`](https://skills.sh/blader/humanizer/humanizer) | De-AI editor | 86K (the skill) | 18.7K | Pass / Pass / **Fail** | Final check |

Stars and installs disagree sharply, so neither measures quality. Installs come from skills.sh, which likely misses Claude Code plugin installs.

## Notes on each skill

### charlie947: the pick

`voice-builder` makes `about-me.md` and `voice.md` from a short interview and 3-5 writing samples. `post-writer` then offers 3 angles, drafts 150-300 words and stops after 3 revision rounds. It skips hashtags and bait unless your voice uses them, and defaults to British English, so say "American English" in your voice file ([SKILL.md](https://github.com/charlie947/social-media-skills/blob/main/skills/post-writer/SKILL.md)). **Weakness:** little LinkedIn-specific or anti-AI guidance, and output depends on your voice files. Skip its `hook-generator` if clickbait bothers you; it follows "clickbait principles" openly ([SKILL.md](https://github.com/charlie947/social-media-skills/blob/main/skills/hook-generator/SKILL.md)).

### samber: more installs, more salesy

It asks 8-14 questions, demanding a metric, a counter-intuitive insight and a how-it-works, then offers 3-5 hooks ([SKILL.md](https://github.com/samber/cc-skills/blob/main/skills/linkedin-ghostwriting/SKILL.md)). That forces concrete material. But it pushes heavy bullets, Unicode bold and calls to action, and does not match your voice.

### sergebulaev: biggest LinkedIn-only bundle

It has 20 hook formulas, optional voice memory and strict no-invented-facts rules ([SKILL.md](https://github.com/sergebulaev/linkedin-skills/blob/main/skills/linkedin-post-writer/SKILL.md)). It needs helper Python scripts, and some formulas are engagement tactics. An open issue reports its comment drafter claiming experience the user never gave ([issues](https://github.com/sergebulaev/linkedin-skills/issues)). Treat the 9.6K stars with care: the README asks for stars, and a third-party bot flagged 8.4% of recently engaging accounts as "likely fake" while still rating the repo "clean" and making no accusation ([issue 111](https://github.com/sergebulaev/linkedin-skills/issues/111)).

### Jakeschincariol and coreyhaines31

`li-post` builds a voice file from 3 past posts, gives 3 hooks and never publishes ([SKILL.md](https://github.com/Jakeschincariol/linkedin-agent-skill/blob/main/skills/li-post/SKILL.md)). The repo dates from September 2026, and near-identical copies exist. One vendor test found its automatic word swaps broke grammar ([ScaleWise](https://scalewiseva.com/blog/linkedin-agent-skill-tested)).

`social` has solid LinkedIn guidance and a list of AI tells to avoid ([SKILL.md](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/SKILL.md)). Its git-log-to-post guide is ideal for developers but writes for X and Reddit, not LinkedIn ([ship-post](https://github.com/coreyhaines31/marketingskills/blob/main/skills/social/references/ship-post.md)). Wait for the failed audit to clear.

### Humanizers: editors, not authors

`humanizer` has the best independent support: several unrelated Hacker News users recommend it ([one](https://news.ycombinator.com/item?id=49726251), [two](https://news.ycombinator.com/item?id=50153144), [three](https://news.ycombinator.com/item?id=50049162)). Its limits are real: it removes tics but adds no voice ([comment on a derivative](https://news.ycombinator.com/item?id=50433896)), and a small test on version 2.5.1 kept every invented "our team" story ([Nardit](https://max.nardit.com/articles/make-claude-write-like-a-human)). Lighter or stricter options with all audits passing are [stop-slop](https://skills.sh/hardikpandya/stop-slop/stop-slop) (19.9K stars, 23.7K installs) and [avoid-ai-writing](https://skills.sh/conorbronsdon/avoid-ai-writing/avoid-ai-writing) (7.1K stars, 6.5K installs, has a LinkedIn profile but is long). Use only one.

## Install commands

Nothing was installed or run. In Claude Code:

```
# Pick (only the two needed skills)
npx skills add https://github.com/charlie947/social-media-skills --skill voice-builder
npx skills add https://github.com/charlie947/social-media-skills --skill post-writer

# Final check
/plugin marketplace add blader/humanizer
/plugin install humanizer@humanizer
```

Run `npx` in your own terminal or add `--agent claude-code`. One README warns that installs run from inside an agent session can land in `.agents/skills/`, which Claude Code does not read ([README](https://github.com/coreyhaines31/marketingskills#installation)).

Alternatives:

```
npx skills add https://github.com/samber/cc-skills --skill linkedin-ghostwriting

/plugin marketplace add sergebulaev/linkedin-skills
/plugin install linkedin-skills@linkedin-skills

/plugin marketplace add conorbronsdon/avoid-ai-writing
/plugin install avoid-ai-writing@conorbronsdon-skills
```

For a project post, tell the skill: "Take facts from my README and git log. One problem, one hard finding or mistake, no number I did not give you, no hype opener." These rules come from a [developer-focused skill](https://github.com/shwetankg07/linkedin-writing/blob/main/SKILL.md) that fits well but has 0 stars, so borrow them rather than install it.

## Safety: keep it draft-only

**Add no API keys and no LinkedIn login.** Writing needs neither. Charlie947's full plugin includes `post-scorer`, which can fetch your post history through a paid Apify scraper ([SKILL.md](https://github.com/charlie947/social-media-skills/blob/main/skills/post-scorer/SKILL.md)). Sergebulaev's optional keys enable scraping, posting and image generation ([.env.example](https://github.com/sergebulaev/linkedin-skills/blob/main/.env.example)).

The `social` failure is rated CRITICAL: scanners flagged a reference file as malware and a link as phishing ([audit](https://skills.sh/coreyhaines31/marketingskills/social/security/agent-trust-hub)). A text search of that file found no script or override strings, so a false positive is likely but unproven. Humanizer's Snyk failure is "prompt injection detected" ([audit](https://skills.sh/blader/humanizer/humanizer/security/snyk)). Reading its instructions showed nothing malicious; its own anti-injection wording is the probable trigger. Read any skill before installing, since skills.sh itself links a warning about malicious skills.

Avoid `spirit-sh`'s LinkedIn skill despite its large count. It shows 16.9K-21.5K installs while "first seen 2 days ago", fails Snyk and needs a vendor login ([page](https://skills.sh/spirit-sh/superpowers/linkedin-thought-leadership-posts)).

## What the evidence cannot tell you

**No skill was run**, so all verdicts come from instructions, popularity and audits. Reddit was blocked, and X, YouTube and LinkedIn comments were not captured. Independent LinkedIn-specific reviews are nearly absent, and the few found come from people selling related services. No software or ML developer's first-hand account turned up. Scripts were not audited, and star authenticity was not checked.

Reach evidence conflicts. LinkedIn says generic, AI-seeming posts without a clear viewpoint spread less ([LinkedIn](https://news.linkedin.com/2026/keeping-conversations-real-on-linkedin)). A tool vendor found about 24% fewer reactions on AI-written posts ([Flypost](https://www.flypost.io/learn/ai-generated-linkedin-posts-study)), while a preprint of about 996K posts found AI-assisted ones got more engagement ([arXiv](https://arxiv.org/abs/2611.35492)). Neither tests developer project posts.

## Conclusion

The skill matters less than what you put in. For an ML project, one real number, one thing that broke and a screenshot or short demo give any of these tools something no hook formula supplies.

Popularity is also a weak filter here: the most-starred, most-installed and cleanest-audited options are three different skills. Choose the one small enough to read in full, then judge it on two or three of your own posts.
