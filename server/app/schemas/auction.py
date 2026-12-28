from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any

from pydantic import AfterValidator, ConfigDict, StringConstraints, field_serializer
from sqlalchemy import Column, String, func
from sqlmodel import Field, Index, SQLModel

from .core import KSTDateTime, SchemaCore
from .users import UserSummary

AUCTION_NAME_MAX_LENGTH = 50
"""경매 물품 이름의 최대 길이"""

AUCTION_DESCRIPTION_MAX_LENGTH = 200
"""경매 물품 설명의 최대 길이"""

AuctionNameText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=AUCTION_NAME_MAX_LENGTH)
]
"""물품 이름 입력 타입. 앞뒤 공백을 지운 뒤 길이를 검사한다."""


def _empty_to_none(value: str | None) -> str | None:
    """공백만 있는 설명은 저장하지 않도록 None으로 바꾼다. (앞뒤 공백은 StringConstraints가 먼저 지운다)"""
    return value or None


AuctionDescriptionText = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, max_length=AUCTION_DESCRIPTION_MAX_LENGTH),
    AfterValidator(_empty_to_none),
]
"""물품 설명 입력 타입. 앞뒤 공백을 지우고, 비어 있으면 None으로 저장한다."""


class AuctionStatus(StrEnum):
    PENDING = "Pending"  # 등록만 되고 아직 시작하지 않음
    IN_PROGRESS = "In_Progress"  # 진행 중 (입찰 가능)
    CLOSED = "Closed"  # 관리자가 종료함 (낙찰 또는 유찰)
    CANCELLED = "Cancelled"  # 관리자가 취소함 (포인트 차감 없음)


class AuctionBase(SQLModel):
    """`Auctions` 테이블과 응답 모델이 함께 쓰는 필드"""

    id: int | None = Field(default=None, primary_key=True, description="고유 ID")
    name: str = Field(
        sa_column=Column(String(AUCTION_NAME_MAX_LENGTH), nullable=False),
        description="물품 이름",
    )
    description: str | None = Field(
        default=None,
        sa_column=Column(String(AUCTION_DESCRIPTION_MAX_LENGTH), nullable=True),
        description="물품 설명",
    )
    status: AuctionStatus = Field(
        default=AuctionStatus.PENDING,
        sa_column=Column(String(20), nullable=False, index=True),
        description="경매 상태",
    )
    start_price: int = Field(default=0, description="시작 가격 (첫 입찰은 이 금액 이상)")
    min_increment: int = Field(default=100, description="최소 변동 가격 (다음 입찰은 현재 최고가 + 이 금액 이상)")
    max_increment: int | None = Field(
        default=None,
        description="최대 변동 가격 (한 번에 현재 최고가 + 이 금액까지만 입찰 가능, null이면 제한 없음)",
    )

    winner_id: int | None = Field(
        default=None,
        foreign_key="users.id",
        ondelete="SET NULL",
        description="낙찰자의 고유 ID (유찰이거나 종료 전이면 null)",
    )
    winning_amount: int | None = Field(default=None, description="낙찰 금액 (유찰이거나 종료 전이면 null)")

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(SchemaCore.timezone),
        sa_column=Column(KSTDateTime(timezone=True), server_default=func.now()),
        description="등록 시각",
    )
    started_at: datetime | None = Field(
        default=None,
        sa_column=Column(KSTDateTime(timezone=True), nullable=True),
        description="경매 시작 시각",
    )
    closed_at: datetime | None = Field(
        default=None,
        sa_column=Column(KSTDateTime(timezone=True), nullable=True),
        description="경매 종료·취소 시각",
    )

    @field_serializer("status")
    def serialize_status(self, _status: Any, _info):
        # status 컬럼은 String(20)이라 DB에서 AuctionStatus가 아닌 순수 str로 로드됩니다.
        # 필드 타입은 enum이므로 그대로 직렬화하면 Pydantic이 경고를 내므로 문자열로 바꿔 줍니다.
        if isinstance(_status, AuctionStatus):
            return _status.value
        return _status


class Auctions(AuctionBase, table=True):
    """
    포인트 경매 물품.

    관리자가 물품을 등록하고 수동으로 시작·종료한다. 입찰 시점에는 포인트를 차감하지 않고,
    종료 시 순위대로 포인트가 충분한 첫 입찰자에게 낙찰하며 그때 포인트를 차감한다.
    """

    __tablename__ = "auction"  # type: ignore[assignment]


class AuctionBids(SQLModel, table=True):
    """
    경매 입찰 기록 (추가 전용).

    입찰은 항상 현재 최고가보다 높아야 하므로, 유저별 마지막 행이 그 유저의 최고 입찰이다.
    """

    __tablename__ = "auction_bid"  # type: ignore[assignment]
    __table_args__ = (Index("ix_auction_bid_auction_id_amount", "auction_id", "amount"),)

    id: int | None = Field(default=None, primary_key=True, description="고유 ID")
    auction_id: int = Field(
        foreign_key="auction.id", nullable=False, index=True, ondelete="CASCADE", description="경매의 고유 ID"
    )
    bidder_id: int = Field(
        foreign_key="users.id", nullable=False, index=True, ondelete="CASCADE", description="입찰한 유저의 고유 ID"
    )
    amount: int = Field(nullable=False, description="입찰 금액")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(SchemaCore.timezone),
        sa_column=Column(KSTDateTime(timezone=True), server_default=func.now()),
        description="입찰 시각",
    )


class AuctionResponse(AuctionBase):
    """경매 조회 응답. 테이블 필드에 현재 최고가·입찰 수·낙찰자 요약을 더한다."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    highest_bid: int | None = Field(None, description="현재 최고 입찰가 (입찰이 없으면 null)")
    bid_count: int = Field(0, description="입찰에 참여한 유저 수")
    winner: UserSummary | None = Field(None, description="낙찰자 요약 (유찰이거나 종료 전이면 null)")


class AuctionRankingItem(SQLModel):
    """순위 한 줄. 유저별 마지막(최고) 입찰 하나를 나타낸다."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    rank: int = Field(description="순위 (1부터)")
    amount: int = Field(description="입찰 금액")
    created_at: datetime = Field(description="입찰 시각")
    bidder_id: int = Field(description="입찰한 유저의 고유 ID")
    bidder: UserSummary | None = Field(None, description="입찰한 유저 요약 (삭제된 유저면 null)")


class AuctionRanking(SQLModel):
    """경매 실시간 순위. 입찰한 모든 유저를 금액 내림차순으로 담는다."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    auction_id: int = Field(description="경매의 고유 ID")
    highest_bid: int | None = Field(None, description="현재 최고 입찰가 (입찰이 없으면 null)")
    bid_count: int = Field(0, description="입찰에 참여한 유저 수")
    ranking: list[AuctionRankingItem] = Field(default_factory=list, description="금액 내림차순 순위")
