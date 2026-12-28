"""The JSON formats the agents produce."""
from typing import Literal

from pydantic import BaseModel, Field

Slot = Literal["09-11", "11-13", "14-16", "16-18"]
Day = Literal["tomorrow", "day_after_tomorrow"]


class CustomerReply(BaseModel):
    """What one customer reply means. Leave a field empty if the customer did not say it."""

    language: Literal["en", "hi"] = Field("en", description="hi for Hindi or Hinglish, otherwise en")
    intent: Literal["give_details", "not_home", "cancel", "do_not_call"] = Field(
        "give_details",
        description="not_home: will not be home for the booked visit. do_not_call: wants no more calls.",
    )
    appliance: str | None = Field(None, description="Appliance in English, e.g. 'washing machine'")
    problem: str | None = Field(None, description="Problem in a few English words, e.g. 'not cooling'")
    landmark: str | None = Field(None, description="Landmark near the address, e.g. 'near City Mall'")
    preferred_day: Day | None = None
    preferred_slot: Slot | None = Field(
        None, description="Only when the customer clearly picks one slot. Never guess from a vague time."
    )
    possible_slots: list[Slot] = Field(
        default_factory=list, description="Slots a vague time could mean, e.g. 'after lunch' -> 14-16, 16-18"
    )
    urgent: bool = Field(False, description="True for danger: burning smell, smoke, sparks, shock, gas leak")
    question: str | None = Field(None, description="A question the customer asked, in their own words")


class GroundedAnswer(BaseModel):
    """An answer based only on the FAQ and price list."""

    answerable: bool = Field(description="False unless the context directly answers the question")
    answer: str = ""


class Decision(BaseModel):
    """What the decision agent chose for one visit."""

    action: Literal["confirm", "move", "release", "hold", "offer_other_slots"]
    reason: str
    send_to_human: bool = False
    priority: Literal["normal", "high"] = "normal"
