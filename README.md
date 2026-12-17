# lp_audit: a one-file landing page audit

![Landing Page CRO Kit](assets/cover.png)

Run it on any landing page before you turn ads on. Python 3.8+, standard library only, no installs.

```bash
curl -O https://raw.githubusercontent.com/trangro1496/landing-page-audit/main/lp_audit.py
python3 lp_audit.py https://your-page.com --pixel 1234567890 --out audit/
```

It prints ✅ / ⚠️ / ❌ for:
- **Speed:** HTML load time (median of 3), image weight, images over 300 KB, videos that preload.
- **Share preview:** title, description, og:title / og:description / og:image, and draft words ("test", "copy of", "lorem", `{{ }}`) where customers can see them.
- **Text:** every visible line saved to `page_text.txt` for proofreading, common typos, every price on the page (so you can match it to the checkout and follow-up emails).
- **Tracking:** Meta Pixel ID, GA4, GTM, events fired, whether internal tests (`?qa=1`) are kept out of your data.
- **Links:** `#anchors` with no target, broken images, failing links, tel/mail/chat links to tap on a phone.

Exit code 1 when something blocking is found, so it fits in CI.

Example on a weak page:
```
❌ Title / description / OG free of draft words: found ['test', 'copy of']
❌ 1 images, 0.0 MB total; broken: 1
❌ 3 #anchors; anchors with no target: ['#demo', '#newsletter', '#start']
❌ 7 blocking issue(s)
```

## The full kit
The audit catches what a machine can. The **Landing Page CRO Kit** is the Claude skill that reviews the rest: does the headline keep the ad's promise, section order, proof, offer, form, mobile, measurement, live-page safety and A/B tests read down to revenue. Includes 30 rules with before → after examples, a six-step launch checklist, per-section scroll tracking and a worked before/after page.
→ **[Get the kit on Gumroad](https://misatrangro.gumroad.com/l/landing-page-cro)** · this script also on [Gumroad](https://misatrangro.gumroad.com/l/landing-page-audit)

More from the same maker: [PM Review Skills](https://github.com/trangro1496/claude-pm-skills) · [Two Ways Shorts](https://github.com/trangro1496/two-ways-shorts) · [Motion Shelf](https://github.com/trangro1496/motion-shelf) · [Funnel Math](https://github.com/trangro1496/funnel-math) · [Objection Flip](https://github.com/trangro1496/objection-flip)

MIT licence.
