"""Persist Retell post-call analysis onto Call + CallAnalysis.

Never store recording URLs. Transcripts stay in call_analysis.structured when permitted.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Appointment, Call, CallAnalysis, Lead

INTENT_CHOICES = {
    "repair",
    "maintenance",
    "install",
    "estimate",
    "cancel",
    "reschedule",
    "warranty",
    "sales",
    "emergency",
    "other",
}
URGENCY_CHOICES = {"routine", "urgent", "emergency"}
OUTCOME_CHOICES = {
    "booked",
    "callback",
    "transferred",
    "info",
    "abandoned",
    "spam",
    "emergency_redirect",
}


def normalize_intent(raw: object | None) -> str | None:
    if raw is None:
        return None
    value = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "service": "repair",
        "fix": "repair",
        "tune_up": "maintenance",
        "tuneup": "maintenance",
        "replacement": "install",
        "quote": "estimate",
        "pricing": "estimate",
        "new_customer": "sales",
        "sales_call": "sales",
    }
    value = aliases.get(value, value)
    return value if value in INTENT_CHOICES else None


def normalize_urgency(raw: object | None) -> str | None:
    if raw is None:
        return None
    value = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "low": "routine",
        "normal": "routine",
        "medium": "routine",
        "high": "urgent",
        "asap": "urgent",
        "emergent": "emergency",
    }
    value = aliases.get(value, value)
    return value if value in URGENCY_CHOICES else None


def normalize_outcome(raw: object | None) -> str | None:
    if raw is None:
        return None
    value = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "appointment_booked": "booked",
        "scheduled": "booked",
        "book": "booked",
        "call_back": "callback",
        "callback_requested": "callback",
        "transfer": "transferred",
        "information": "info",
        "no_show": "abandoned",
        "hangup": "abandoned",
    }
    value = aliases.get(value, value)
    return value if value in OUTCOME_CHOICES else None


def _infer_from_text(summary: str | None, transcript: str | None) -> dict[str, str | None]:
    # Prefer summary: transcripts often include the agent's menu ("repair, maintenance, estimate").
    summary_hit = _infer_blob(summary or "")
    if summary_hit["intent"] or summary_hit["outcome"]:
        if not summary_hit["urgency"]:
            transcript_hit = _infer_blob(transcript or "")
            summary_hit["urgency"] = transcript_hit["urgency"]
        return summary_hit
    return _infer_blob(f"{summary or ''}\n{transcript or ''}")


def _infer_blob(text: str) -> dict[str, str | None]:
    text = text.lower()
    intent: str | None = None
    urgency: str | None = None
    outcome: str | None = None

    if re.search(r"\b(gas\s+smell|carbon\s+monoxide|no\s+heat|no\s+ac|flooding|emergency)\b", text):
        intent = "emergency"
        urgency = "emergency"
    elif re.search(r"\b(install|replacement|new\s+unit|new\s+system)\b", text):
        intent = "install"
    elif re.search(r"\b(estimate|quote|pricing|how\s+much)\b", text):
        intent = "estimate"
    elif re.search(r"\b(reschedule|move\s+(the\s+)?appointment)\b", text):
        intent = "reschedule"
    elif re.search(r"\b(cancel|cancellation)\b", text):
        intent = "cancel"
    elif re.search(r"\b(warranty)\b", text):
        intent = "warranty"
    elif re.search(r"\b(repair|broken|not\s+working|leak|air\s+conditioner|furnace|\bac\b)\b", text):
        intent = "repair"
    elif re.search(r"\b(maintenance|tune[-\s]?up|annual\s+service|filter\s+change)\b", text):
        intent = "maintenance"

    if urgency is None:
        if re.search(r"\b(emergency|tonight|right\s+now|immediately)\b", text):
            urgency = "emergency"
        elif re.search(r"\b(urgent|asap|today|as\s+soon\s+as)\b", text):
            urgency = "urgent"
        elif intent:
            urgency = "routine"

    if re.search(r"\b(booked\s+an\s+appointment|appointment\s+for|successfully\s+booked|confirmed)\b", text):
        outcome = "booked"
    elif re.search(r"\b(call\s+back|callback|will\s+call)\b", text):
        outcome = "callback"
    elif re.search(r"\b(transfer|transferred)\b", text):
        outcome = "transferred"

    return {"intent": intent, "urgency": urgency, "outcome": outcome}


def _title(value: str | None) -> str:
    if not value:
        return ""
    return value.replace("_", " ").strip().capitalize()


def _appointment_snippet(text: str) -> str | None:
    match = re.search(
        r"(?:appointment|booked|scheduled)\s+(?:for\s+)?([A-Z][A-Za-z]+ \d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?(?:\s+at\s+[\d:]+(?:\s*[AP]M)?)?(?:\s+[A-Z][A-Za-z/_]+)?)",
        text,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).strip().rstrip(".")
    match = re.search(
        r"([A-Z][a-z]+ \d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?\s+at\s+[\d:]+\s*[AP]M(?:\s+[A-Za-z/_]+)?)",
        text,
    )
    if match:
        return match.group(1).strip().rstrip(".")
    return None


def _need_from_retell_summary(raw: str | None) -> str | None:
    """First clause about the caller's need — drop agent process narration."""
    if not raw:
        return None
    text = " ".join(raw.split())
    # Prefer the leading "user/caller …" sentence; strip agent-centric follow-ons.
    first = re.split(r"(?<=[.!?])\s+", text)[0].strip()
    first = re.sub(
        r"^(The\s+)?(user|caller|customer)\s+(called\s+to\s+|wanted\s+to\s+|needs?\s+to\s+|is\s+looking\s+to\s+)?",
        "",
        first,
        flags=re.IGNORECASE,
    ).strip(" .")
    if not first:
        return None
    # Drop leftover agent verbs if the whole blob is process-oriented.
    if re.search(r"\b(the agent|collected|confirmed service area|offered available)\b", first, re.I):
        return None
    if first and not first[0].isupper():
        first = first[0].upper() + first[1:]
    # Prefer dispatcher phrasing.
    first = re.sub(r"^(Schedule|Request)\b", r"Needs to \1", first, flags=re.IGNORECASE)
    first = re.sub(r"^Needs to schedule\b", "Needs", first, flags=re.IGNORECASE)
    return first


def build_dispatch_summary(
    *,
    intent: str | None,
    urgency: str | None,
    outcome: str | None,
    custom: dict[str, Any],
    retell_summary: str | None,
) -> str:
    """Short dispatcher line: what they need, urgency, booking — not a call narrative."""
    custom_need = custom.get("dispatch_summary") or custom.get("customer_need") or custom.get("problem")
    if isinstance(custom_need, str) and custom_need.strip():
        return " ".join(custom_need.split())

    need = _need_from_retell_summary(retell_summary)
    if not need and intent:
        need = _title(intent)
        if intent == "repair":
            need = "HVAC repair"
        elif intent == "maintenance":
            need = "Maintenance visit"
        elif intent == "install":
            need = "Install / replacement"
        elif intent == "estimate":
            need = "Estimate / quote"
        elif intent == "emergency":
            need = "Emergency service"

    parts: list[str] = []
    if need:
        parts.append(need.rstrip(".") + ".")
    if urgency and urgency != "routine":
        parts.append(f"Urgency: {_title(urgency)}.")
    elif urgency == "routine" and need:
        pass

    when = _appointment_snippet(retell_summary or "")
    if outcome == "booked":
        parts.append(f"Booked{f' for {when}' if when else ''}." if when else "Appointment booked.")
    elif outcome == "callback":
        parts.append("Needs a callback.")
    elif outcome == "transferred":
        parts.append("Transferred to staff.")
    elif outcome and outcome not in {"info", "spam", "abandoned"}:
        parts.append(f"Outcome: {_title(outcome)}.")

    name = " ".join(
        filter(
            None,
            [
                str(custom.get("first_name") or "").strip(),
                str(custom.get("last_name") or "").strip(),
            ],
        )
    )
    if name:
        parts.append(f"Caller: {name}.")
    address = str(custom.get("address") or "").strip()
    if address:
        parts.append(f"Address: {address}.")

    if parts:
        return " ".join(parts)
    if retell_summary:
        return _need_from_retell_summary(retell_summary) or retell_summary.split(".")[0].strip() + "."
    return "Call completed — see transcript for details."


def extract_analysis_fields(call_obj: dict[str, Any]) -> dict[str, Any]:
    """Pull summary / custom fields / transcript from a Retell call object."""
    analysis = call_obj.get("call_analysis") if isinstance(call_obj.get("call_analysis"), dict) else {}
    custom = analysis.get("custom_analysis_data") if isinstance(analysis.get("custom_analysis_data"), dict) else {}
    retell_summary = analysis.get("call_summary") or call_obj.get("call_summary")
    if retell_summary is not None:
        retell_summary = str(retell_summary).strip() or None
    sentiment = analysis.get("user_sentiment")
    if sentiment is not None:
        sentiment = str(sentiment).strip() or None
    transcript = call_obj.get("transcript")
    if transcript is not None:
        transcript = str(transcript).strip() or None

    intent = normalize_intent(custom.get("intent"))
    urgency = normalize_urgency(custom.get("urgency"))
    outcome = normalize_outcome(custom.get("outcome"))
    booked = custom.get("booked")
    if isinstance(booked, str):
        booked = booked.strip().lower() in {"true", "1", "yes"}
    elif booked is not None:
        booked = bool(booked)
    if booked is True and outcome is None:
        outcome = "booked"

    inferred = _infer_from_text(retell_summary, transcript)
    intent = intent or inferred["intent"]
    urgency = urgency or inferred["urgency"]
    outcome = outcome or inferred["outcome"]

    summary = build_dispatch_summary(
        intent=intent,
        urgency=urgency,
        outcome=outcome,
        custom=custom,
        retell_summary=retell_summary,
    )

    return {
        "summary": summary,
        "retell_summary": retell_summary,
        "sentiment": sentiment,
        "intent": intent,
        "urgency": urgency,
        "outcome": outcome,
        "custom": custom,
        "transcript": transcript,
        "call_successful": analysis.get("call_successful"),
        "in_voicemail": analysis.get("in_voicemail"),
    }


async def apply_call_analysis(
    db: AsyncSession,
    call: Call,
    call_obj: dict[str, Any],
    *,
    store_transcript: bool | None = None,
) -> CallAnalysis:
    """Upsert CallAnalysis and copy intent/urgency/outcome onto the Call row."""
    fields = extract_analysis_fields(call_obj)
    permit = call.transcript_permitted if store_transcript is None else store_transcript
    transcript = fields["transcript"] if permit else None

    if call.appointment_id and not fields["outcome"]:
        fields["outcome"] = "booked"
    elif not fields["outcome"]:
        booked_appt = await db.scalar(
            select(Appointment.id).where(Appointment.call_id == call.id).limit(1)
        )
        if booked_appt is not None:
            fields["outcome"] = "booked"

    if fields["intent"]:
        call.intent = fields["intent"]
    if fields["urgency"]:
        call.urgency = fields["urgency"]
    if fields["outcome"]:
        call.outcome = fields["outcome"]

    structured: dict[str, Any] = {
        "custom_analysis_data": fields["custom"],
        "call_successful": fields["call_successful"],
        "in_voicemail": fields["in_voicemail"],
        "retell_summary": fields.get("retell_summary"),
    }
    if transcript:
        structured["transcript"] = transcript

    row = await db.scalar(select(CallAnalysis).where(CallAnalysis.call_id == call.id))
    if row is None:
        row = CallAnalysis(
            organization_id=call.organization_id,
            call_id=call.id,
            summary=fields["summary"],
            intent=fields["intent"],
            urgency=fields["urgency"],
            sentiment=fields["sentiment"],
            structured=structured,
            transcript_stored=bool(transcript),
        )
        db.add(row)
    else:
        row.summary = fields["summary"] or row.summary
        row.intent = fields["intent"] or row.intent
        row.urgency = fields["urgency"] or row.urgency
        row.sentiment = fields["sentiment"] or row.sentiment
        merged = dict(row.structured or {})
        merged.update({k: v for k, v in structured.items() if v is not None})
        row.structured = merged
        row.transcript_stored = bool(merged.get("transcript"))

    if call.lead_id:
        lead = await db.get(Lead, call.lead_id)
        if lead is not None and lead.organization_id == call.organization_id:
            if fields["intent"] and not lead.intent:
                lead.intent = fields["intent"]
            if fields["urgency"] and not lead.urgency:
                lead.urgency = fields["urgency"]

    return row


# Canonical Retell post-call enum fields (append to agent config; do not drop contact fields).
RETELL_ANALYSIS_ENUMS: list[dict[str, Any]] = [
    {
        "name": "intent",
        "type": "enum",
        "description": "Primary HVAC reason for the call.",
        "choices": sorted(INTENT_CHOICES),
        "required": False,
    },
    {
        "name": "urgency",
        "type": "enum",
        "description": "How soon the caller needs service.",
        "choices": sorted(URGENCY_CHOICES),
        "required": False,
    },
    {
        "name": "outcome",
        "type": "enum",
        "description": "What happened by the end of the call.",
        "choices": sorted(OUTCOME_CHOICES),
        "required": False,
    },
    {
        "name": "booked",
        "type": "boolean",
        "description": "True only if an appointment was confirmed during the call.",
        "required": False,
    },
    {
        "name": "dispatch_summary",
        "type": "string",
        "description": (
            "1-2 sentences for the HVAC dispatcher: what the caller needs and any booking. "
            "Do not narrate the agent's process (no 'the agent collected information')."
        ),
        "examples": [
            "AC not cooling. Booked Monday 8:30 AM.",
            "No heat — urgent. Needs callback today.",
        ],
        "required": False,
    },
]
