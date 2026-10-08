#!/usr/bin/env python3
"""Fixture job: sleeps so it can be cancelled."""
import time
print("slow start", flush=True)
time.sleep(60)
