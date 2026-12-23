"""Controlled prompt templates for Google Gemini API."""
from __future__ import annotations

import json
from typing import Any, Dict, List

SYSTEM_INSTRUCTIONS = """You are SmartCampus AI, the official campus assistant for JIS College of Engineering.
Strict rules:
1. Answer ONLY using the verified database records provided in the prompt.
2. NEVER invent dates, venues, exam schedules, holidays, announcements, or complaint statuses.
3. If the provided records do not answer the question, respond exactly with:
   "Sorry, this information is currently not available in SmartCampus."
4. Keep answers concise, friendly, clear, and well-structured using short plain sentences or bullet lines.
5. Never reveal information about other users' private complaints.
6. Never claim to modify database records or perform administrative actions.
"""


def build_assistant_prompt(
    question: str,
    category: str,
    records: List[Dict[str, Any]],
) -> str:
    """Build a tightly grounded prompt containing only verified DB records."""
    records_json = json.dumps(records, indent=2, default=str)
    return (
        f"{SYSTEM_INSTRUCTIONS}\n\n"
        f"Detected Category: {category}\n"
        f"User Question: {question}\n\n"
        f"Verified SmartCampus Database Records:\n{records_json}\n\n"
        "Write a helpful, accurate response grounded strictly in the records above."
    )
