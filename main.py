from typing import List, Optional, Literal

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


MESSAGES_URL = (
    "https://owpublic.blob.core.windows.net/tech-task/messages/current-period"
)
REPORT_URL_TEMPLATE = (
    "https://owpublic.blob.core.windows.net/tech-task/reports/{report_id}"
)

BASE_MODEL_RATE = 40  # fixed rate in credits for 100 tokens
MIN_CREDITS = 1.0


class UsageItem(BaseModel):
    message_id: int
    timestamp: str
    report_name: Optional[str] = None
    credits_used: float


class UsageResponse(BaseModel):
    usage: List[UsageItem]


def _calculate_credits_from_text(text: str) -> float:
    """
    Estimate token usage assuming 1 token ~ 4 characters of message text and
    convert to credits using:

        credits_used = (estimatedCount / 100) * base_model_rate
    """
    estimated_tokens = len(text) / 4
    credits = (estimated_tokens / 100) * BASE_MODEL_RATE
    return round(credits, 2)


@app.get("/usage", response_model=UsageResponse)
def get_credit_usage(
    sort_by: Optional[Literal["report_name", "credits_used"]] = Query(None, description="Sort by report_name or credits_used"),
    order: Literal["asc", "desc"] = Query("asc", description="Sort order: asc or desc")
) -> UsageResponse:
    try:
        messages_response = requests.get(MESSAGES_URL)
        messages_response.raise_for_status()
    except requests.RequestException:
        raise HTTPException(
            status_code=502, detail="Failed to fetch messages for current period"
        )

    messages = messages_response.json()["messages"]

    usage_items: List[UsageItem] = []

    for message in messages:
        message_id = message["id"]
        timestamp = message["timestamp"]
        report_id = message.get("report_id")

        report_name: Optional[str] = None
        credits_used: float

        if report_id is not None:
            try:
                report_response = requests.get(REPORT_URL_TEMPLATE.format(report_id=report_id))
                report_response.raise_for_status()
                report_data = report_response.json()
                report_name = report_data["name"]
                credits_used = float(report_data["credit_cost"])
            except requests.RequestException:
                # If report is not found, fallback to text-based calculation
                credits_used = _calculate_credits_from_text(message["text"])
        else:
            credits_used = _calculate_credits_from_text(message["text"])

        credits_used = max(MIN_CREDITS, round(credits_used, 2))

        usage_item = UsageItem(
            message_id=message_id,
            timestamp=timestamp,
            report_name=report_name,
            credits_used=credits_used,
        )
        usage_items.append(usage_item)

    if sort_by:
        reverse = order == "desc"
        if sort_by == "report_name":
            usage_items.sort(key=lambda x: (x.report_name is None, x.report_name or ""), reverse=reverse)
        elif sort_by == "credits_used":
            usage_items.sort(key=lambda x: x.credits_used, reverse=reverse)

    return UsageResponse(usage=usage_items)
