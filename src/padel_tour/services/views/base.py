"""The base every view shares."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class View(BaseModel):
    """Base for everything below: read off ORM rows and engine objects by attribute.

    A single line, but repeated seven times it was seven chances for one class to be built
    a different way from its neighbours.
    """

    model_config = ConfigDict(from_attributes=True)
