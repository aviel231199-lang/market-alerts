# Redesign brief (for the Juice design skill)

Requested by the owner on 2026-12-10. Use `.claude/skills/juice/SKILL.md`.

## The brief to send Juice (keep it close to the owner's words)
A Hebrew (RTL) website for finding cheap flights and vacations independently, without depending on travel agents: catch the cheapest prices and get real-time deal alerts on Telegram.
The page opens with a card explaining the platform's goal: helping people find cheap flights and vacations on their own, without agents, catching the low prices and getting real-time alerts.
Below it: a free-text search box (e.g. "סופ"ש ביוון בפברואר עד 500 ש"ח"), and tabs for advanced search, hot deals, alerts and preferences, then flight result cards (destination, price in ₪, outbound/return times, direct/stops badge, "build package", "book" buttons).
Larger, more readable text than today. All copy in Hebrew.

## What must keep working when porting the Juice page into `travel/app/static/index.html`
- All element ids and JS in the current file (`#askText`, tabs, `#results`, `/api/*` calls, `tripHtml`, packages, alerts, prefs).
- The Travelpayouts Drive `<script>` in `<head>`.
- Hebrew fixes the owner asked for: proofread all Hebrew copy.
