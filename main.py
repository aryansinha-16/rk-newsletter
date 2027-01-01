#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RK Intelligence: daily radar edition (Sonal's format, Jan 2027).

The whole pipeline lives in radar.py, shared word-for-word with the other
newsletter repo (radar.py, sources.py, radar_render.py). This file only picks
the edition. The pre-radar version is in git history (before Jan 2027).
"""
import sys

from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import radar  # noqa: E402  (after load_dotenv, so the API key is in the env)

if __name__ == "__main__":
    radar.run("rk")
