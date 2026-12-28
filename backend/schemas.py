from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

QuestionKind = Literal["single", "multiple", "text"]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class QuestionInput(Input):
    kind: QuestionKind
    prompt: str = Field(min_length=1, max_length=1000)
    options: list[str] = Field(default_factory=list, max_length=26)

    @model_validator(mode="after")
    def validate_options(self):
        self.options = [value.strip() for value in self.options]
        if self.kind == "text":
            if self.options:
                raise ValueError("简答题不包含选项")
        elif (
            len(self.options) < 2
            or any(not value or len(value) > 300 for value in self.options)
            or len(set(self.options)) != len(self.options)
        ):
            raise ValueError("选择题须有 2～26 个不同的选项，每个选项最多 300 字")
        return self


class SurveyQuestionInput(QuestionInput):
    required: bool = True


class SurveyInput(Input):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=3000)
    questions: list[SurveyQuestionInput] = Field(default_factory=list, max_length=200)


class SubmissionInput(Input):
    key: UUID
    answers: dict[int, str | list[int]] = Field(max_length=200)


class LoginInput(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


class PollInput(Input):
    title: str = Field(min_length=1, max_length=160)
    survey_id: int
    question_ids: list[int] = Field(min_length=1, max_length=200)


class VoteInput(Input):
    round_id: int
    option: int
