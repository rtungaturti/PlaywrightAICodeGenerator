#!/usr/bin/env bash
# build.sh - Render.com build script

set -o errexit

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers and dependencies
playwright install --with-deps chromium

# Optional: Install system dependencies if needed
# apt-get update && apt-get install -y libglib2.0-0 libnss3 libnspr4 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2 libasound2