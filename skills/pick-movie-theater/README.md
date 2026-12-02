# Pick Movie Theater

**English** | [简体中文](README.zh-CN.md)

Recommend the best cinema, auditorium format (IMAX, Dolby Cinema, CINITY, CGS, Cinema LED, ScreenX), and seating zone grounded in live showtime and hardware evidence.

## Design Guardrails

- **Four-Object Verification**: Independently verifies film release format, venue hardware, exact auditorium number, and live showtime — never inheriting chain marketing claims blindly.
- **Zero Paid API / Anti-Abuse Boundary**: Never bypasses logins, CAPTCHAs, or ticketing walls; never performs automated checkout or seat locking.
- **Evidence-Bound Seat Selection**: Recommends viewing zones first, and pinpoints specific seats only when an actual seating screenshot is supplied.

## What It Does

- Builds a film format card distinguishing filming aspect ratio, local theatrical master, and auditorium capabilities.
- Explains what ticketing badges guarantee vs. what they do not, balancing viewing quality against travel distance.
- Includes deterministic format helpers and unit tests under `scripts/` and `tests/`.

## Quick Install

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill pick-movie-theater
```

Full execution rules and schemas live in [`SKILL.md`](./SKILL.md).

---

*Part of [AlphaMao_Skills](../../README.md) · More workflows at [github.com/AlphaMao1](https://github.com/AlphaMao1) · [MIT License](../../LICENSE).*
