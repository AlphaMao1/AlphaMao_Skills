# Pick Movie Theater

**English** | [简体中文](README.zh-CN.md)

**Stop guessing whether IMAX, Dolby Cinema, CINITY, or LED is actually worth the trip — match a movie's real release format to exact auditorium hardware, live showtimes, and the best seat zone.**

## Why This Exists

Ticket apps slap flashy badges like "IMAX", "Dolby", or "Giant Screen" onto showtimes, yet two IMAX halls in the same city can have completely different screen sizes, projectors, and aspect ratios — and half the time a movie wasn't even filmed to take advantage of the premium format you're paying extra for.

**Pick Movie Theater** checks the movie itself, the exact hall hardware (not just the theater chain), and real showtimes near you, then gives you a clear recommendation balancing picture/sound quality against travel time.

## What You Get

- **A clear movie format check** — tells you whether the film actually benefits from IMAX, Dolby Vision/Atmos, CINITY, or Cinema LED, or if a standard good hall is smarter.
- **Exact hall-level comparison** — verifies the specific auditorium number and hardware specs alongside live showtimes in your area.
- **Practical seat-zone advice** — recommends the ideal row/zone first, and pinpoints exact seats if you share a seating screenshot.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill pick-movie-theater
```

Example prompt:

> *"I want to watch [Movie Name] this Saturday afternoon near [District/City]. Which cinema and exact auditorium should I book, and roughly which rows are best?"*

---

## For AI Agents & Developers

- **Four-Object Verification**: Independently checks film release spec, cinema venue, exact auditorium number/hardware, and live showtime — never assuming chain marketing applies to every hall.
- **Respects Site Boundaries**: Never bypasses logins, CAPTCHAs, or ticketing walls, and never auto-locks seats or runs checkout.
- **Full Protocol & Tests**: See [`SKILL.md`](./SKILL.md), `references/`, `scripts/`, and unit tests in `tests/`.

---

*Part of [AlphaMao_Skills](../../README.md) · More tools at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](./LICENSE).*
