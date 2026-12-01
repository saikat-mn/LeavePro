from pydantic import BaseModel, Field


class ApproveRequest(BaseModel):
    remarks: str | None = Field(default=None, max_length=1000)


class RejectRequest(BaseModel):
    remarks: str = Field(min_length=3, max_length=1000)
