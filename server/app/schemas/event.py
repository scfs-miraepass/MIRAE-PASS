from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, ConfigDict, StringConstraints
from sqlalchemy import Column, String, func
from sqlmodel import Field, SQLModel

from .core import KSTDateTime, SchemaCore
from .users import UserSummary

EVENT_NAME_MAX_LENGTH = 50
"""이벤트 이름의 최대 길이"""

EVENT_MEMO_MAX_LENGTH = 100
"""참여 기록 메모의 최대 길이"""

EventNameText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=EVENT_NAME_MAX_LENGTH)]
"""이벤트 이름 입력 타입. 앞뒤 공백을 지운 뒤 길이를 검사한다."""


def _empty_to_none(value: str | None) -> str | None:
    """공백만 있는 메모는 저장하지 않도록 None으로 바꾼다. (앞뒤 공백은 StringConstraints가 먼저 지운다)"""
    return value or None


EventMemoText = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, max_length=EVENT_MEMO_MAX_LENGTH),
    AfterValidator(_empty_to_none),
]
"""참여 기록 메모 입력 타입. 앞뒤 공백을 지우고, 비어 있으면 None으로 저장한다."""


class EventBase(SQLModel):
    """`Events` 테이블과 응답 모델이 함께 쓰는 필드"""

    id: int | None = Field(default=None, primary_key=True, description="고유 ID")
    name: str = Field(
        sa_column=Column(String(EVENT_NAME_MAX_LENGTH), nullable=False),
        description="이벤트 이름",
    )
    author_id: int | None = Field(
        default=None,
        foreign_key="users.id",
        ondelete="SET NULL",
        description="이벤트를 만든 유저의 고유 ID (삭제된 유저면 null)",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(SchemaCore.timezone),
        sa_column=Column(KSTDateTime(timezone=True), server_default=func.now()),
        description="생성 시각",
    )


class Events(EventBase, table=True):
    """
    이벤트 방명록.

    담당자가 만든 이벤트 하나가 방명록 하나이며, 학생은 이벤트마다 한 번만 참여를 기록할 수 있다.
    모든 이벤트는 권한을 가진 담당자 전원에게 공유되므로 작성자가 삭제되어도 이벤트는 남긴다(`author_id`는 SET NULL).
    """


class EventParticipations(SQLModel, table=True):
    """
    이벤트 참여 기록 (방명록의 한 줄).

    `(event_id, user_id)`를 복합 기본 키로 두어 같은 학생이 같은 이벤트에 두 번 기록되는 것을 DB에서 막는다.
    """

    __tablename__ = "event_participation"  # type: ignore[assignment]

    event_id: int = Field(
        foreign_key="events.id",
        ondelete="CASCADE",
        primary_key=True,
        index=True,
        description="이벤트의 고유 ID",
    )
    user_id: int = Field(
        foreign_key="users.id",
        ondelete="CASCADE",
        primary_key=True,
        index=True,
        description="참여한 학생의 고유 ID",
    )
    actor_id: int | None = Field(
        default=None,
        foreign_key="users.id",
        ondelete="SET NULL",
        description="참여를 기록한 담당자의 고유 ID (삭제된 유저면 null)",
    )
    memo: str | None = Field(
        default=None,
        sa_column=Column(String(EVENT_MEMO_MAX_LENGTH)),
        description="담당자가 기록할 때 남긴 메모 (선택)",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(SchemaCore.timezone),
        sa_column=Column(KSTDateTime(timezone=True), server_default=func.now()),
        description="참여 기록 시각",
    )


class EventResponse(EventBase):
    """이벤트 조회 응답. 방명록에 기록된 참여자 수를 함께 담는다."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    id: int = Field(..., description="고유 ID")  # type: ignore[assignment]
    participant_count: int = Field(0, description="방명록에 기록된 참여자 수")


class EventParticipant(SQLModel):
    """방명록에 기록된 참여자 한 명"""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    user: UserSummary | None = Field(None, description="참여한 학생 (삭제된 유저면 null)")
    user_id: int = Field(..., description="참여한 학생의 고유 ID")
    participated_at: datetime = Field(..., description="참여 기록 시각")
    memo: str | None = Field(None, description="담당자가 기록할 때 남긴 메모 (없으면 null)")


class EventParticipationStatus(SQLModel):
    """특정 학생의 이벤트 참여 여부"""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    event_id: int = Field(..., description="이벤트의 고유 ID")
    user_id: int = Field(..., description="학생의 고유 ID")
    participated: bool = Field(..., description="방명록에 기록되어 있으면 true")
    participated_at: datetime | None = Field(None, description="참여 기록 시각 (기록이 없으면 null)")
    memo: str | None = Field(None, description="담당자가 기록할 때 남긴 메모 (없으면 null)")
