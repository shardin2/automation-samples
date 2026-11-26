#!/usr/bin/env python3
"""SessionStart: tell Claude the real date, weekday and timezone (models often guess wrong)."""
import json
import datetime as dt

now = dt.datetime.now().astimezone()
print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": (
            f"Current local date/time: {now.strftime('%A, %Y-%m-%d %H:%M')} {now.tzname()} "
            f"(UTC{now.strftime('%z')}). Use this for any date, weekday, or day-count; "
            "count days by enumeration, and check year rollover in December/January."),
    }
}))
