# Video ideas: 2026-12-02 (quick run, second pass)

Second pass on today's data. It reuses the 2026-12-01 crawl (0 new searches), adds two
newly measured title patterns, reads two winners' transcripts and sidebars, and scores
23 sidebar videos (8 quota units).

## Where the channel stands
- The bottleneck is reach and packaging, not the topic. People who search for your topics
  click you at 10-18%. In the home feed and suggested videos only 1-3% click.
- What works so far is search traffic for Hermes ("grok bot vs hermes", "hermes agent",
  "hermes kanban", "hermes desktop app").
- Your job-application video (71 views, 0.4x your median) had a strong topic but
  mechanism-first packaging. "Job search with AI" titles hit 3x on small channels 50% of
  the time (n=12). The winners there lead with the outcome ("I Automated My Job Search");
  yours ended with "(Hermes Tutorial)". This is a packaging fix, not a reason to drop the
  topic.
- Earlier predictions: the five ideas logged this afternoon have no upload yet, so there
  is nothing to check.

## Ideas, strongest evidence first

### 1. What Is an Agent Harness? (Why the Same AI Is Smart in One App and Useless in Another)
- **Evidence:** "agent harness" is the strongest topic in the data for small channels:
  67% hit 3x, 0% landed below median, n=24 (all channels: 47% / 21%, n=53, 10+ channels).
  Examples: AI Systems with Andy, 3.4k subs, 171k views (239x). Tarz N., **226 subs**,
  14k views ("Harness Engineering Is a Buzzword", found through the sidebar). Caleb Writes
  Code, 130k subs, 944k (14.7x). Sean's AI Stories, 42.6k subs, 377k (67x).
- **Why it works:** people use Claude Code, Hermes and Grok Bot every day and can't tell
  why the same model behaves so differently. This video names the reason and makes them
  better at picking and tuning their tools.
- **Failure pattern to avoid:** follow-ups and news angles do worse than the plain
  explainer. Andy's own "Harness² Explained" got 2.1x and n8n's "it's a harness now" got
  2.3x. Keep it the first, definitive explainer, not a news update.
- **Outcome-first framing:** the result the viewer wants is dependable work from their
  agent. The harness is the mechanism that explains how to get it. Your edge, which the
  pure explainers lack: run one job through the same model in Hermes and in Claude Code
  on screen.
- **Structure that goes with it** (from Andy's 11-minute transcript):
  - Open on the gap: the same model scores far apart depending only on the code around it.
  - A one-line analogy (a horse and its harness).
  - "Five parts": loop, tools, context, memory, control.
  - Follow one task step by step.
  - When you need an agent and when a plain workflow is enough.
  - A tiny build (a loop of about 20 lines).
  - Recap, then a challenge plus a comment prompt.
  - Format: visual explainer with clear boards, 10-14 minutes.
- **Free resource:** a one-page "5 parts of a harness" checklist, plus the actual
  AGENTS.md / skill files you use in Hermes and Claude Code.
- **Prediction:** beats the channel's median long video (182 views) by 3x within 28 days
  (550+ views), with search the largest traffic source.

### 2. Build Your First AI Agent for Free in 15 Minutes (Hermes, No Coding)
- **Evidence:** this merges the earlier "Run Hermes for free" idea with a pattern the
  first pass did not measure. "Build your first AI agent" titles: 56% hit, 19% flop, n=16
  (only 5 on small channels). The phrase "build your first ai" scored 73% hit (n=11,
  11 channels). "Free / unlimited" on small channels: 46% hit, 15% flop, n=79. Hermes on
  small channels: 36%, n=76. Examples: Ai with Rajpalsinh, 5.2k subs, "Set Up Hermes
  Agent for FREE & Unlimited", 65k views (19x). Aaghaz, 27.6k subs, 147k (7.8x). The
  Tech Girl, 149k subs, 924k (32x).
- **Why it works:** it promises a first win quickly, without code, without paying.
- **Failure pattern to avoid:** this format is now crowded with Claude Code versions.
  The sidebar beside Aaghaz's video was almost all "first agent in Claude Code" videos
  from November. The later and more generic entries did worse (Lavin 1.8x, AI Hub 0.6x,
  Alicia Lyttle 0.3x, all November). Hermes plus free is the differentiator. A plain
  "first agent in Claude Code" would be the 10th one this month.
- **Outcome-first framing:** "your first agent doing a real chore for you" is the
  outcome. Hermes and the free setup are the mechanism.
- **Structure that goes with it** (Aaghaz, 17 minutes, 19 chapters):
  - Open by showing the finished agent clearing a real to-do list.
  - Chatbot vs agent, explained with an everyday analogy.
  - "The parts of every agent."
  - An honest "is it free?" chapter.
  - Setup, a rules file, one real task.
  - Opening the agent on your phone.
  - A safety point: the agent drafts, never sends without asking.
  - An honest reality check, three beginner mistakes, homework.
  - Raw screen recording with a talking head.
- **Free resource:** your setup checklist and config file, so the viewer gets the same
  agent running in one go.
- **Prediction:** beats the median by 3x within 28 days. It depends on Hermes search
  traffic, so watch impressions from search.

### 3. A Hermes feature deep-dive: "Bot Mode vs Kanban in Hermes: Which Should You Use?"
- **Evidence:** this is a lead, not proof. It comes from one tiny channel found through
  the sidebar: Percy Kintu / AI Made Simple, 1,980 subs, gets 9-28x on nearly every
  Hermes feature video ("Bot Mode vs Kanban" 34k, "6-Agent Team in Hermes Bot Mode" 33k,
  "5 Official Hermes Plugins" 14k). "Hermes kanban" and "hermes desktop app" are already
  searches that find you.
- **Why it works:** Hermes users want to know which features to use. Few channels cover
  this.
- **Failure pattern to avoid:** "update" and news framing from the same creator does
  less well (around 9x vs 28x). Frame it as a decision the viewer has to make, not as
  changelog news.
- **Prediction:** at least 2x the median within 28 days. Cheap to make; a good test of
  whether Hermes feature videos travel for you too.

### 4. I Made Hermes, Grok Bot & OpenClaw Do the Same 3 Jobs (Raw Results)
- Unchanged from the first pass. High ceiling, but on small channels it splits 50%
  hit / 50% flop (n=10, mostly one channel, Pat Simmons). Make it after #1 or #2, when
  you have more search traffic behind you.

## What to skip
- "Use cases / real things it does" titles: 59% below median on small channels (n=17).
  This demotes idea 4 from the first pass ("5 Real Jobs It Does for Me").
- Agency / clients / business: 7% hit, 52% flop. n8n: 10% small-channel hit.
- Model-name titles (Fable / Opus): 22% small hit, 40% flop. The phrase "than opus" is
  0% hit (n=9).
- "Stop doing X" (7% hit, 86% flop), "top 1% / 99%" (10% / 60%), "every X" (6%). Your
  "Every Type of AI Agent Explained" fits this pattern.

## Formats from other niches worth trying
- No new scouting in this pass. In the saved pool, "full course" (67% hit, n=18) and
  "how to actually" (46%) are the clean teaching formats. Idea 1 could borrow the
  "full, definitive" promise, but that is my judgement, not measured in this niche.

## What this run could not cover
- Quick mode, no new searches. Four format-scout seeds have never been searched (excel,
  linkedin, notion, seo).
- Transcripts and sidebars were read for only 2 winners (skill norm in quick mode is 5).
  No thumbnail contact sheet was read in this pass.
- The "build your first agent" pattern has only 5 small-channel examples.
- Tarz N.'s 14k views have no channel multiple (too few uploads to score).
- Your proof line and what viewers can do next are still UNKNOWN in channel-profile.md.
