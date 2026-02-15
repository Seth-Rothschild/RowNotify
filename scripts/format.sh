#!/bin/bash
./.venv/bin/ruff check --fix main.py
./.venv/bin/ruff format main.py
