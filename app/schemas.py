from app import config
from pydantic import BaseModel,ConfigDict,Field,field_validator
from typing import Literal
class ModelAnswer(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    status: Literal["answered","partial","no_answer"]
    answer: str=Field(min_length=1,max_length=1500)
    citation_ids:list[int]

class Citation(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )
    citation_id:int = Field(ge=1)
    resource:str = Field(min_length=1)
    page :int|None = Field(ge=1)
    chunk_id:int = Field(ge=1)
    text:str = Field(min_length=1)

class HistoryMessage(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    role:Literal["user","assistant"]
    content:str = Field(
        min_length=1,max_length=2000
    )

class AskRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    question:str = Field(
        min_length=1,max_length=1000
    )
    top_k:int = Field(
        default=config.RAG_TOP_K,
        ge=1,
        le=10
    )
    history: list[HistoryMessage] = Field(
        max_length=6,
    )
    @field_validator("history")
    @classmethod
    def check_history(cls,history):
        if len(history) %2 !=0:
            raise ValueError(
                "历史消息必须成对出现"
            )
        for i in range(0,len(history),2):
            if(
                history[i].role != "user"
                or history[i+1].role != "assistant"
            ):
                raise ValueError(
                    "每轮历史必须先提问，再回答"
                )
        return history

class AskResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
    )
    record_id :int = Field(ge=1)
    status :Literal["answered","partial","no_answer"]
    answer:str = Field(min_length=1,max_length=1500)
    citations:list[Citation]
    history: list[HistoryMessage] = Field(
        max_length=6,
    )

class IncidentCase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    id:int = Field(ge=1)
    title:str = Field(min_length=1)
    symptom:str = Field(min_length=1)
    environment:str = Field(min_length=1)
    cause:str = Field(min_length=1)
    resolution:str =Field(min_length=1)
    verification:str = Field(min_length=1)
    project_version:str = Field(min_length=1)
    source_ref:str = Field(min_length=1)
    case_kind:Literal[
        "actual_issue",
        "controlled_reproduction",
        "public_case"
    ]
    is_verified:int = Field(ge=0,le=1)

class CaseDetailArgs(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
    )
    case_id:int = Field(ge=1)

class SearchArgs(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    query:str = Field(min_length=1,max_length=1000)
    top_k:int = Field(default=3,ge=1,le=3)

class AgentModelAnswer(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    status:Literal[
        "answered",
        "partial",
        "no_answer",
        "needs_clarification",
    ]
    answer:str = Field(min_length=1,max_length=1500)
    evidence_ids:list[str]
    missing_info:list[str]

class AgentAskRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    question:str = Field(min_length=1,max_length=1000)

class AgentAskResponse(BaseModel):
    status:Literal["answered","partial","no_answer","needs_clarification"]
    answer:str
    citations:list[dict]
    missing_info:list[str]

    model_steps:int
    tool_call_count:int
    recovery_count:int
    stop_reason:Literal[
        "final_message",
        "step_limit",
        "tool_limit",
        "recovery_limit"
    ]
    trace:list[dict]

class RewriteResult(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True ,
        str_strip_whitespace=True,
    )
    question:str|None = Field(
        min_length=1,
        max_length=1000,
    )