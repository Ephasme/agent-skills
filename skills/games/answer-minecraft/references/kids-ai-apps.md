# AI apps a child can use

Checked 2026-11-29. Age rules and features change: re-read the linked pages before advising.

## General assistants

| App | Child access | Source |
|---|---|---|
| Claude (consumer app) | **18+ only.** "We require all users to be at least 18 years old." In some US states the app reads the app-store age; accounts showing signs of a minor are disabled until age is verified | [Minimum age requirement](https://support.claude.com/en/articles/13117299-minimum-age-requirement-access-restriction) (2026-03-16); [Age assurance](https://support.claude.com/en/articles/15171100-age-assurance-on-claude) |
| ChatGPT | **13–17** via ChatGPT for Teens. Linked parents control content, voice, images, quiet hours and study hours, but "cannot read or monitor" chats; limited safety notifications | [ChatGPT for Teens](https://help.openai.com/en/articles/20001421-chatgpt-for-teens); [Parental controls](https://help.openai.com/en/articles/12315553-managing-parental-controls-in-chatgpt) |
| Gemini | **Under 13** through a supervised Google account (Family Link), parent-enabled, with extra minor filters. "Not available for supervised accounts in the European Economic Area, Switzerland, and the United Kingdom" | [Google for Families: Gemini](https://support.google.com/families/answer/16109150?hl=en) |

So in the EEA, Switzerland and the UK, none of the three is open to a child under 13.

## Child-focused apps

Pip, Askie (voice-first), HeyOtto and Khanmigo (individual plans US-only) are on the App Store;
KidsChat and Kudu also appear there. Feature claims below come from a
[comparison published by Pip's maker](https://guidedaiforkids.com/guides/best-ai-apps-for-kids)
(last checked by them 2026-09-25), which declares "a commercial interest in Pip": treat them as
vendor claims, not verified.

| App | Claimed parent visibility and controls |
|---|---|
| Pip | Parent-owned account, ages 3–17; full conversation history, topic controls, daily limits, quiet hours; $9.99/month |
| HeyOtto | Searchable transcripts, topic blocks, time limits; free tier |
| Askie | Parent review, usage limits; voice-first; free tier |
| Khanmigo | Full transcripts; tutoring; US-only individual plans |

**Unverified:** whether any of them accepts a custom system prompt. None documents it in the
pages read.

## Building your own

Anthropic allows its **API** (not the consumer app) in products used by minors, with
safeguards: age verification, content moderation, monitoring, compliance with child-privacy law
(e.g. COPPA), and disclosure that the user talks to an AI
([guidelines for organizations serving minors](https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors),
2026-03-16). The page addresses "organizations"; whether a parent building an app for their own
child is covered is **unverified**: check the terms or ask Anthropic.

A parent-built iOS app can use the system prompt in `young-player.md`, store transcripts for
the parent, and run a moderation check before each reply. Apple's Guided Access locks an
iPhone or iPad to one app:
[iPhone](https://support.apple.com/guide/iphone/lock-iphone-to-one-app-iph7fad0d10/ios),
[iPad](https://support.apple.com/guide/ipad/lock-ipad-to-one-app-ipada16d1374/ipados).

## Recommendation pattern

- Wants something working today: a child-focused app's trial where parents can review chats.
- Wants a specific prompt and full control: a parent-built app on the API, with the
  safeguards above.
