#!/bin/bash
command -v uv || curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.13
uv pip install -r requirements.txt --python .venv/bin/python
