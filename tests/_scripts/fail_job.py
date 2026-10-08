#!/usr/bin/env python3
"""Fixture job: exits non-zero."""
import sys
print("about to fail")
sys.exit(3)
