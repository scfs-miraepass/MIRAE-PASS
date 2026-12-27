from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Annotated, Any, Literal

from pydantic import AfterValidator, ConfigDict, StringConstraints, field_serializer
from sqlalchemy import Column, String, func
from sqlmodel import Field, Relationship, SQLModel

from .core import KSTDateTime, SchemaCore

if TYPE_CHECKING:
    from .users import Users


class PointHistoryType(StrEnum):
    teacher = "teacher"  # 교사 지급
    cafe = "cafe"  # 음료 구매
    food = "food"  # 음식 구매
    etc = "etc"  # 기타
    grant = "grant"  # 학생 포인트 지급에 대한 교사 포인트 지급
    quest = "quest"  # 퀘스트 보상 (퀘스트 기능은 제거됨. 이전 포인트 기록 표시를 위해 값만 유지)
    stamp = "stamp"  # 스탬프 발급
    stamp_bonus = "stamp_bonus"  # 스탬프 보너스
    karaoke_bid = "karaoke_bid"  # 노래방 예약 입찰
    karaoke_cancel = "karaoke_cancel"  # 노래방 예약 취소
    auction_win = "auction_win"  # 포인트 경매 낙찰
    once_grant = "once_grant"  # 유저당 1회 한정 지급


class PointHistory(SQLModel, table=True):
    id: int | None = Field(None, primary_key=True, index=True)  # autoincrement

    user: Users = Relationship(back_populates="history")
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE", index=True)

    changed_amount: int = Field(description="변경된 포인트의 정도")

    # 기록 이유 (프론트에는 memo가 없는 경우 reason이 표기)
    # 기존 reason만 있다가 처리 이유를 따로 담을 필요성이 있어서 memo를 추가했지만
    # 기존에 있는 데이터 마이그레이션을 고려해 아래와 같이 분리함
    reason: str = Field(description="누구의 무엇의 의해서 포인트가 변경되었는지 이유")
    memo: str | None = Field(None, description="포인트가 어떠한 사유로 변경되었는지 이유")

    type: PointHistoryType | None = Field(None, description="기록 종류", sa_column=Column(String(20)))

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(SchemaCore.timezone),
        sa_column=Column(
            KSTDateTime(timezone=True),
            server_default=func.now(),
            onupdate=func.now(),
        ),
    )

    @field_serializer("type")
    def serialize_type(self, type_value: Any, _info):
        if isinstance(type_value, PointHistoryType):
            return type_value.value
        return type_value


POINT_ONCE_AMOUNTS = (3000, 5000)
"""1회 한정 지급에서 고를 수 있는 포인트"""

POINT_ONCE_MEMO_MAX_LENGTH = 100
"""1회 한정 지급 메모의 최대 길이"""

type PointOnceAmount = Literal[3000, 5000]
"""1회 한정 지급 포인트 입력 타입. `POINT_ONCE_AMOUNTS`와 같은 값만 허용한다."""


def _empty_to_none(value: str | None) -> str | None:
    """공백만 있는 메모는 저장하지 않도록 None으로 바꾼다. (앞뒤 공백은 StringConstraints가 먼저 지운다)"""
    return value or None


PointOnceMemoText = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, max_length=POINT_ONCE_MEMO_MAX_LENGTH),
    AfterValidator(_empty_to_none),
]
"""1회 한정 지급 메모 입력 타입. 앞뒤 공백을 지우고, 비어 있으면 None으로 저장한다."""


class PointOnceGrants(SQLModel, table=True):
    """
    유저당 1회 한정 포인트 지급 기록.

    `user_id`를 기본 키로 두어 같은 유저에게 두 번 지급되는 것을 DB에서 막는다.
    """

    __tablename__ = "point_once_grant"  # type: ignore[assignment]

    user_id: int = Field(
        foreign_key="users.id",
        ondelete="CASCADE",
        primary_key=True,
        description="포인트를 받은 유저의 고유 ID",
    )
    amount: int = Field(description="지급한 포인트 (3000 또는 5000)")
    actor_id: int | None = Field(
        default=None,
        foreign_key="users.id",
        ondelete="SET NULL",
        description="지급한 유저의 고유 ID (삭제된 유저면 null)",
    )
    memo: str | None = Field(
        default=None,
        sa_column=Column(String(POINT_ONCE_MEMO_MAX_LENGTH)),
        description="지급할 때 남긴 메모 (선택)",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(SchemaCore.timezone),
        sa_column=Column(KSTDateTime(timezone=True), server_default=func.now()),
        description="지급 시각",
    )


class PointOnceGrantStatus(SQLModel):
    """특정 유저의 1회 한정 포인트 지급 여부"""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    user_id: int = Field(..., description="유저의 고유 ID")
    granted: bool = Field(..., description="이미 지급받았으면 true")
    amount: int | None = Field(None, description="지급받은 포인트 (지급 전이면 null)")
    granted_at: datetime | None = Field(None, description="지급 시각 (지급 전이면 null)")
    memo: str | None = Field(None, description="지급할 때 남긴 메모 (없으면 null)")
