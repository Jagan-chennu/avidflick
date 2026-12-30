---
title: Anthropic Hid a Device Check Inside Claude. That Is the Real Problem.
subtitle: The fraud problem may be real, but quietly checking people's computers and explaining only after somebody found it is not how trust works.
date: 2026-12-30
updated:
categories: [Tech News]
type: news
tags: [anthropic, claude, privacy, open-source, ai]
excerpt: Anthropic quietly tested a device check inside Claude, then removed it after people found it. Here is what was collected, what users should do, and why I am worried.
seo_title: Anthropic's Hidden Claude Desktop Device Check (Umber Finch) Explained
seo_description: Anthropic hid the Umber Finch device check in Claude Desktop. What data was collected, what the code could access, what users should do now, and why it matters.
cover: /assets/anthropic-hidden-claude-device-check.svg
cover_alt: Illustration of a laptop with a fingerprint scan and warning symbol, representing a hidden device check
cover_caption: Original AVIDFLICK illustration — not a publisher photo.
youtube_url:
draft: false
toc: auto
comments: true
lang: en
featured: false
---

So, Anthropic quietly put a device checker inside the Claude desktop app.

They did not announce it. Users were not asked. Most people found out only after independent developers dug into the app, found a module called **Umber Finch**, and posted what it could do.

Anthropic has now switched the test off, removed the code in an update, and says the collected data is being deleted. Good. But honestly, that is not the part that worries me most.

The worrying part is simple: **Anthropic wrote this code. Anthropic knew it was there. Why did the public have to find it first?**

## What was Anthropic's Umber Finch device check?

Anthropic says it saw a spike in account abuse: fake accounts created in bulk and resold to people who were banned or living in regions where Claude is not supported. To catch those account farms, it ran a fraud-prevention test in Claude Desktop from **15 to 27 December 2026**.

The test reached fewer than 10% of Free, Pro, Max and Ultra personal accounts. Anthropic says it never ran on Team, Enterprise or API accounts, and not on Claude Code in the terminal. If you used a personal account on a work laptop, though, you may still have been included.

That is Anthropic's explanation, from its own [support notice](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude).

I understand the fraud problem. Fake accounts and resale are real headaches for any popular service. But understanding the reason is not the same as accepting the method.

## Anthropic engineer says sorry

After the backlash, Anthropic engineer **Addy Osmani** posted an apology on X on 29 December 2026. This is the part I wish had come before users had to find the code themselves.

> [!XPOST] Addy Osmani (@addyosmani) · 29 Dec 2026
> “I want to say that we're sorry. This system fingerprinting check in the Claude apps is something we should have been way more transparent about and the code was broader than it needed to be. That wasn't okay at all, whatever our reasons were.”
>
> “People have every right to be upset based on the code they found, and the lack of communication from us.”

That apology matters because it says the quiet part clearly: the problem was not only the code. It was also the lack of communication.

## What data did Claude Desktop collect?

Anthropic says the details varied by device, but included:

- **Device identifiers:** machine IDs, hardware serial numbers and public keys from the computer's security chip. Most were hashed — scrambled — on the computer before being sent.
- **Hardware:** processor, memory, graphics card and disk model.
- **System and security settings:** operating-system version, whether disk encryption was on, and antivirus status.
- **Network settings:** connection type, including whether a VPN or proxy was being used.
- **Region settings:** timezone, language and country.
- Whether the computer was accessed remotely or managed by an employer or school, and whether certain tools were present.

Anthropic also says clearly what it did **not** do: it did not read chats, documents or anything users typed, and the check could not control the computer.

That matters, and we should be fair about it. This was not Anthropic reading your conversations through a hidden backdoor.

But then there is the other half of the story.

## What could the Umber Finch code access?

Independent researchers who reverse-engineered the module found that, in an offline test, it could run **153 system queries** and build a report with **136 fields**. That included things like motherboard and BIOS details, listening network ports, usernames, security software, and even a five-second count of keyboard and mouse activity inside the Claude window.

To be precise: counting activity is not recording what you typed. The researchers did not find keystroke content or mouse coordinates being captured. And an offline test shows what the code *could* ask, not proof of what was sent from every real user's computer. In one live exchange the researchers captured, Anthropic's server asked for 26 checks.

Still, Anthropic itself admitted the key point: **“this code was broader than the test required, and could have allowed for access to data that we did not collect.”**

That sentence is the whole issue for me.

In DevOps, we say this all the time about cloud permissions: do not give a service admin access and then say, “Trust us, we only used a small part of it.” The access itself is the risk. You take only the permission you need, you document why, and you make it visible to the people responsible.

Why should a desktop app on my personal computer get a lower standard than an IAM role?

## What should Claude users do now?

No panic needed. A few simple steps:

1. **Update Claude Desktop.** Anthropic lists stable version **20.3155.2** as the release that removes the inactive code. On Linux, if you installed Claude with apt, run `sudo apt update && sudo apt upgrade`.
2. **Update the mobile apps when updates arrive.** Similar test code was present in the iOS and Android apps. Anthropic says it is switched off, the data is being deleted, and upcoming updates will remove the code.
3. **Do not panic if you see an “Umber Finch” file.** Anthropic says the file alone does not prove the check ran or that data was collected; the app created it when asking Anthropic's servers for permission.
4. **You do not need to request deletion.** Anthropic says deletion is already in progress, except where the law requires it to keep data.
5. **Accept one uncomfortable fact:** there is currently no way for a user to check whether their own account was included. For a test about trust, that is a strange place to end up.
6. **While you are in settings, check your privacy choice.** In Claude, open **Settings → Privacy** and look at **Help improve our AI models**. That is a separate issue from Umber Finch, but if you do not want your consumer chats and coding sessions used for training, make sure it is off.

If you used a personal Claude account on a work laptop, I would also tell your IT or security team. They may want to know that a vendor app quietly ran a device check on a company machine, even if the account was personal.

## Has Anthropic hidden Claude tracking before?

This is where my worry grows, because Umber Finch does not look like a one-off mistake.

Earlier in 2026, researchers found hidden code in **Claude Code** that marked requests coming from certain Chinese timezones or proxy endpoints. Anthropic later said it was an experiment to prevent account abuse by unauthorised resellers and protect against model distillation. The code was removed after it was exposed.

Different tool, different technique, same pattern: hidden anti-abuse detection, discovered by outsiders, explained afterwards.

There was also the 2025 consumer training-policy change. That one was announced, so it is not the same as a hidden test. But many users disliked how it was presented: training use for consumer chats and coding sessions, retention extending to five years for people who did not opt out, and a prompt where the toggle was already on below a large Accept button.

Put together, the pattern I see is not “Anthropic is evil.” It is something more ordinary and more worrying: when Anthropic wants data or detection for its own protection, transparency seems to come second.

## My honest take: trust, privacy and open-source models

Anthropic may have had a genuine fraud problem. I am not defending account farms or resellers. They make life worse for real users and for the company.

But Anthropic should have known exactly what code it shipped, how broad that code was, and how it would look when — not if — somebody found it. A company that talks so much about safety and trust should have told users before the test, explained the limits, and given people a choice.

Instead, the sequence was: ship quietly, get caught, explain, delete, apologise.

That sequence is exactly why I struggle to fully trust corporate-controlled software. You never really know what is being collected behind the scenes. You only know what the company chooses to tell you, and sometimes you learn the rest from a reverse-engineering post.

This is why I think more of us should shift serious focus toward **open-source and open-weight models**, especially models we can run locally or self-host. Open source is not magic — code still needs review, models still need evaluation, and a local setup can be slower or less capable than a frontier hosted model. But the direction of control is different. You can inspect the client, limit network access, keep data on your own machine, and decide what leaves it.

For everyday chat, many people will still use hosted tools like Claude. I understand that; convenience and quality matter. But for sensitive work, company code, personal documents and anything you would not want quietly profiled, “trust the vendor” should not be the only option.

Anthropic has removed Umber Finch. That is the right correction.

My question is simpler: why did users have to catch it first?

You can follow future stories like this in [AVIDFLICK Tech News](/tech-news/), where I will explain what changed and give my honest view instead of just repeating announcements.

## Sources

- Addy Osmani, [apology on X](https://x.com/addyosmani/status/2137782466043654191) — quoted above, 29 Dec 2026.
- Anthropic, [Removing a fraud prevention test from Claude](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude) — official dates, scope, collected-data categories, deletion and update versions.
- Engadget, [Anthropic removes device fingerprinting code from Claude apps following public backlash](https://www.engadget.com/2358950/anthropic-removes-device-fingerprinting-code-from-claude-apps/) — independent findings and Anthropic's response.
- USA TODAY, [Anthropic collected Claude user data. Should you worry?](https://www.usatoday.com/story/tech/2026/12/29/anthropic-claude-data-collection-privacy-concerns/93408491007/) — collected-data list, no user check for inclusion, and privacy-setting steps.
- TechCrunch, [Anthropic users face a new choice – opt out or share your chats for AI training](https://techcrunch.com/2025/08/28/anthropic-users-face-a-new-choice-opt-out-or-share-your-data-for-ai-training/) — the 2025 consumer training and retention change.
