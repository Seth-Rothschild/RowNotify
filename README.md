# RowNotify

A personal tool that scrapes training partner data from the Concept2 Logbook and sends notifications via Gotify when friends log new workouts. Built for my own use as a way to experiment with Claude Code.

## Setup

```
cp .env.example .env
make install
# Fill in your Concept2 cookies and Gotify credentials
make run
```

## Commands

- `make install` - Install Python and dependencies via uv
- `make format` - Lint and format with ruff
- `make test` - Format then run tests
- `make run` - Format then run the scraper
