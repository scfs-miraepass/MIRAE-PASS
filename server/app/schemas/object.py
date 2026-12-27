from pydantic import BaseModel
from typing import TypeVar, Any, Literal

T = TypeVar("T", default=Any)

KaraokePubType = Literal["status", "highest", "sync"]
AuctionPubType = Literal["auction", "ranking"]
"""포인트 경매 Pub/Sub 메시지 종류. auction: 경매 정보(상태·설정·낙찰자) 전체, ranking: 실시간 순위 전체"""


class SubscribeObject[T](BaseModel):
    type: str
    pattern: str | None = None
    channel: str
    data: T


class KaraokeSubData[T](BaseModel):
    type: KaraokePubType
    data: T


class AuctionSubData[T](BaseModel):
    type: AuctionPubType
    data: T
