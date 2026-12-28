from asyncio import Task, create_task
from json import dumps, loads
from typing import TYPE_CHECKING, Any, Awaitable, Callable, overload

from redis.asyncio.client import PubSub
from sqlmodel import col, delete, select

from app.schemas import (
    AuctionBids,
    AuctionRanking,
    AuctionRankingItem,
    AuctionResponse,
    Auctions,
    AuctionStatus,
    PointHistoryType,
    Users,
    UserSummary,
)
from app.schemas.core import SchemaCore
from app.schemas.object import AuctionPubType, AuctionSubData, SubscribeObject

from ..cache_events import on_auction_bid, on_auction_changed, on_auction_deleted
from ..core import ServiceCore
from ..error import Conflict, PointInsufficient
from ..redis_keys import BoundKey, Keys
from .user import User

if TYPE_CHECKING:
    _Type = Auctions
else:
    _Type = object


class Auction(ServiceCore[Auctions], _Type):
    """
    포인트 경매 물품 서비스

    관리자가 수동으로 시작·종료하며, 입찰 시점에는 포인트를 차감하지 않는다.
    종료 시 순위대로 포인트가 충분한 첫 입찰자에게 낙찰하고 그때 포인트를 차감한다.
    관련된 Redis Key는 `app.core.redis_keys.Keys.Auction`에 정의되어 있다.
    """

    @classmethod
    async def get_by_id(cls, auction_id: int, **kwargs) -> Auction | None:
        """
        ID로 경매 물품을 가져옵니다.

        Args:
            auction_id: 경매 물품 ID

        Returns:
            Auction | None
        """
        return await cls._get_item(
            _id=auction_id,
            wrapper_cls=cls,
            model_cls=Auctions,
            key=Keys.Auction.ITEM(auction_id=auction_id),
            **kwargs,
        )

    @property
    def channel(self) -> BoundKey:
        """경매 이벤트 Pub/Sub 채널"""
        return Keys.Auction.CHANNEL(auction_id=self.id)

    @property
    def is_finished(self) -> bool:
        """종료(낙찰·유찰) 또는 취소되어 더 이상 바뀌지 않는 상태인지"""
        return self.status in (AuctionStatus.CLOSED, AuctionStatus.CANCELLED)

    # ---------- 조회 ----------

    async def get_ranking(self, *, cache: bool = True) -> AuctionRanking:
        """
        실시간 순위를 가져옵니다. 유저별 마지막(최고) 입찰 하나씩을 금액 내림차순으로 담습니다.

        Args:
            cache: Redis 캐시가 있으면 사용할지 여부

        Returns:
            AuctionRanking
        """
        cache_key = Keys.Auction.RANKING(auction_id=self.id)
        if cache:
            cached = await self.redis.get(cache_key)
            if cached is not None:
                return AuctionRanking.model_validate(cached)

        async with self.session as session:
            # 입찰은 항상 직전 최고가보다 높아야 하므로 금액 순으로 읽으면 유저별 첫 행이 그 유저의 최고 입찰이다.
            query = (
                select(AuctionBids, Users)
                .outerjoin(Users, col(Users.id) == col(AuctionBids.bidder_id))
                .where(col(AuctionBids.auction_id) == self.id)
                .order_by(col(AuctionBids.amount).desc(), col(AuctionBids.id).desc())
            )
            rows = (await session.execute(query)).all()

        items: list[AuctionRankingItem] = []
        seen: set[int] = set()
        for bid, user in rows:
            if bid.bidder_id in seen:
                continue
            seen.add(bid.bidder_id)
            items.append(
                AuctionRankingItem(
                    rank=len(items) + 1,
                    amount=bid.amount,
                    created_at=bid.created_at,
                    bidder_id=bid.bidder_id,
                    bidder=UserSummary.model_validate(user) if user is not None else None,
                )
            )

        ranking = AuctionRanking(
            auction_id=self.id,
            highest_bid=items[0].amount if items else None,
            bid_count=len(items),
            ranking=items,
        )
        await self.redis.set(cache_key, ranking.model_dump(mode="json"))
        return ranking

    async def to_response(self, *, cache: bool = True) -> AuctionResponse:
        """
        경매 물품 정보에 현재 최고가 · 입찰 수 · 낙찰자 요약을 더한 응답 모델을 만듭니다.

        Args:
            cache: 순위 · 낙찰자 조회에 캐시를 사용할지 여부

        Returns:
            AuctionResponse
        """
        ranking = await self.get_ranking(cache=cache)
        winner: UserSummary | None = None
        if self.winner_id is not None:
            winner_user = await User.get_by_id(self.winner_id, cache=cache)
            if winner_user is not None:
                winner = UserSummary.model_validate(winner_user._payload)

        return AuctionResponse.model_validate(
            self._payload,
            update={"highest_bid": ranking.highest_bid, "bid_count": ranking.bid_count, "winner": winner},
        )

    def next_min_bid(self, highest: int | None) -> int:
        """
        다음 입찰이 만족해야 하는 최소 금액을 계산합니다.

        첫 입찰은 시작 가격 이상, 이후 입찰은 현재 최고가 + 최소 변동 가격 이상이어야 합니다.
        진행 중에 시작 가격을 올린 경우에도 시작 가격 미만으로는 입찰할 수 없습니다.

        Args:
            highest: 현재 최고 입찰가 (입찰이 없으면 None)

        Returns:
            int
        """
        if highest is None:
            return self.start_price
        return max(self.start_price, highest + self.min_increment)

    def next_max_bid(self, highest: int | None) -> int | None:
        """
        다음 입찰이 넘을 수 없는 최대 금액을 계산합니다. (최대 변동 가격이 없으면 None)

        첫 입찰은 시작 가격 + 최대 변동 가격, 이후 입찰은 현재 최고가 + 최대 변동 가격까지만 걸 수 있습니다.
        진행 중에 시작 가격을 크게 올려 최소 입찰 금액이 이 값을 넘는 경우에는, 입찰이 아예 막히지 않도록
        최소 입찰 금액을 그대로 상한으로 둡니다.

        Args:
            highest: 현재 최고 입찰가 (입찰이 없으면 None)

        Returns:
            int | None
        """
        if self.max_increment is None:
            return None
        base = self.start_price if highest is None else highest
        return max(self.next_min_bid(highest), base + self.max_increment)

    async def _get_highest_bid(self) -> AuctionBids | None:
        """DB 기준 현재 최고 입찰 행을 가져옵니다. (락을 잡은 상태에서 Redis 캐시 대신 사용)"""
        async with self.session as session:
            query = (
                select(AuctionBids)
                .where(col(AuctionBids.auction_id) == self.id)
                .order_by(col(AuctionBids.amount).desc(), col(AuctionBids.id).desc())
                .limit(1)
            )
            return (await session.execute(query)).scalar_one_or_none()

    async def _lock_row(self) -> Auctions:
        """
        경매 Row에 `SELECT ... FOR UPDATE` 락을 걸고 최신 값을 돌려줍니다.
        입찰 · 종료 · 설정 변경이 동시에 섞이지 않도록 같은 경매에 대한 변경을 직렬화합니다.
        열린 세션 안에서 호출해야 합니다.
        """
        async with self.session as session:
            query = select(Auctions).where(col(Auctions.id) == self.id).with_for_update()
            locked = (await session.execute(query)).scalar_one_or_none()
        if locked is None:
            raise ValueError("경매 물품을 찾을 수 없습니다.")
        self._payload = locked
        return locked

    # ---------- 관리 ----------

    async def update_settings(
        self,
        *,
        name: str | None = None,
        description: str | None = None,
        clear_description: bool = False,
        start_price: int | None = None,
        min_increment: int | None = None,
        max_increment: int | None = None,
        clear_max_increment: bool = False,
    ) -> AuctionResponse:
        """
        물품 이름 · 설명 · 시작 가격 · 최소 · 최대 변동 가격을 바꿉니다. 진행 중에도 바꿀 수 있습니다.

        시작 가격을 올려도 이미 들어온 입찰은 그대로 두고, 다음 입찰의 최소 금액에만 반영됩니다.

        Args:
            name: 새 물품 이름 (None이면 유지)
            description: 새 설명 (None이면 유지)
            clear_description: True면 설명을 지웁니다.
            start_price: 새 시작 가격 (None이면 유지)
            min_increment: 새 최소 변동 가격 (None이면 유지)
            max_increment: 새 최대 변동 가격 (None이면 유지)
            clear_max_increment: True면 최대 변동 가격을 없앱니다. (제한 없음)

        Raises:
            ValueError: 종료 · 취소된 경매이거나, 최대 변동 가격이 최소 변동 가격보다 작은 경우 발생합니다.

        Returns:
            AuctionResponse
        """
        async with self.session as session:
            auction = await self._lock_row()
            if self.is_finished:
                raise ValueError("종료되거나 취소된 경매는 설정을 바꿀 수 없습니다.")

            # 바뀐 뒤의 값으로 최소 · 최대 변동 가격 관계를 확인한다. (한쪽만 보내도 DB 값과 함께 검사)
            new_min = min_increment if min_increment is not None else auction.min_increment
            new_max = (
                None if clear_max_increment else (max_increment if max_increment is not None else auction.max_increment)
            )
            if new_max is not None and new_max < new_min:
                raise ValueError("최대 변동 가격은 최소 변동 가격 이상이어야 합니다.")

            auction = await session.merge(auction)
            if name is not None:
                auction.name = name
            if clear_description:
                auction.description = None
            elif description is not None:
                auction.description = description
            if start_price is not None:
                auction.start_price = start_price
            auction.min_increment = new_min
            auction.max_increment = new_max
        self._payload = auction

        await on_auction_changed(self.id)
        response = await self.to_response()
        await self.publish("auction", response.model_dump(mode="json"))

        self.logs.service_auction.info(
            f"경매 설정 변경 - ID {self.id}({self.name}) 시작 가격 {self.start_price}, "
            f"최소 변동 {self.min_increment}, 최대 변동 {self.max_increment}"
        )
        return response

    async def start(self) -> AuctionResponse:
        """
        경매를 시작합니다. (`Pending` → `In_Progress`)

        Raises:
            ValueError: 대기 상태가 아닌 경우 발생합니다.

        Returns:
            AuctionResponse
        """
        async with self.session as session:
            auction = await self._lock_row()
            if auction.status != AuctionStatus.PENDING:
                raise ValueError("대기 중인 경매만 시작할 수 있습니다.")

            auction = await session.merge(auction)
            auction.status = AuctionStatus.IN_PROGRESS
            auction.started_at = SchemaCore.now()
        self._payload = auction

        await on_auction_changed(self.id)
        response = await self.to_response()
        await self.publish("auction", response.model_dump(mode="json"))

        self.logs.service_auction.info(f"경매 시작 - ID {self.id}({self.name})")
        return response

    async def cancel(self) -> AuctionResponse:
        """
        경매를 취소합니다. 포인트는 차감하지 않습니다. (`Pending` · `In_Progress` → `Cancelled`)

        Raises:
            ValueError: 이미 종료 · 취소된 경우 발생합니다.

        Returns:
            AuctionResponse
        """
        async with self.session as session:
            auction = await self._lock_row()
            if self.is_finished:
                raise ValueError("이미 종료되거나 취소된 경매입니다.")

            auction = await session.merge(auction)
            auction.status = AuctionStatus.CANCELLED
            auction.closed_at = SchemaCore.now()
        self._payload = auction

        await on_auction_changed(self.id)
        response = await self.to_response()
        await self.publish("auction", response.model_dump(mode="json"))

        self.logs.service_auction.info(f"경매 취소 - ID {self.id}({self.name})")
        return response

    async def close(self) -> AuctionResponse:
        """
        경매를 종료하고 낙찰 처리합니다. (`In_Progress` → `Closed`)

        순위 1위부터 차례로 보유 포인트를 확인해, 입찰 금액을 낼 수 있는 첫 유저에게 낙찰하고 그 자리에서 포인트를 차감합니다.
        (입찰 후 다른 곳에 포인트를 써서 부족해진 유저는 건너뜁니다) 아무도 낼 수 없으면 낙찰자 없이(유찰) 종료합니다.

        Raises:
            ValueError: 진행 중이 아닌 경우 발생합니다.

        Returns:
            AuctionResponse
        """
        skipped: list[tuple[int, int]] = []
        async with self.session as session:
            auction = await self._lock_row()
            if auction.status != AuctionStatus.IN_PROGRESS:
                raise ValueError("진행 중인 경매만 종료할 수 있습니다.")

            winner: User | None = None
            winning_amount: int | None = None
            ranking = await self.get_ranking(cache=False)
            for item in ranking.ranking:
                # 포인트는 동시에 바뀔 수 있으므로 유저 Row를 잠근 뒤 최신 값으로 확인한다.
                user = await User.get_by_id(item.bidder_id, lock=True)
                if user is None:
                    continue
                if user.point < item.amount:
                    skipped.append((user.id, item.amount))
                    continue
                await user.point_deduct(
                    item.amount,
                    reason="포인트 경매 낙찰",
                    memo=f"{auction.name} 낙찰",
                    type=PointHistoryType.auction_win,
                )
                winner, winning_amount = user, item.amount
                break

            auction = await session.merge(auction)
            auction.status = AuctionStatus.CLOSED
            auction.closed_at = SchemaCore.now()
            auction.winner_id = winner.id if winner is not None else None
            auction.winning_amount = winning_amount
        self._payload = auction

        await on_auction_changed(self.id)
        response = await self.to_response(cache=False)
        await self.publish("auction", response.model_dump(mode="json"))

        for user_id, amount in skipped:
            self.logs.service_auction.warning(
                f"경매 낙찰 건너뜀 (포인트 부족) - ID {self.id}({self.name}) 유저 {user_id} 입찰가 {amount}"
            )
        if winner is not None:
            self.logs.service_auction.info(
                f"경매 종료 (낙찰) - ID {self.id}({self.name}) 낙찰자 {winner.name}({winner.id}) {winning_amount} 포인트"
            )
        else:
            self.logs.service_auction.info(f"경매 종료 (유찰) - ID {self.id}({self.name})")
        return response

    async def delete(self):
        """
        경매 물품을 삭제합니다. 입찰 기록은 외래 키 CASCADE로 함께 지워집니다.

        Raises:
            ValueError: 낙찰이 완료되어 포인트가 차감된 경매인 경우 발생합니다. (기록 보존)
        """
        async with self.session as session:
            # 확인과 삭제 사이에 종료(낙찰) 요청이 끼어들면 포인트는 차감됐는데 기록만 사라질 수 있으므로,
            # 행을 잠근 뒤 최신 상태로 다시 확인하고 같은 트랜잭션 안에서 지운다.
            auction = await self._lock_row()
            if auction.status == AuctionStatus.CLOSED and auction.winner_id is not None:
                raise ValueError("낙찰이 완료된 경매는 삭제할 수 없습니다.")
            await session.execute(delete(Auctions).where(col(Auctions.id) == self.id))

        await on_auction_deleted(self.id)
        self.logs.service_auction.info(f"경매 삭제 - ID {self.id}({self.name})")

    # ---------- 입찰 ----------

    async def add_bid(self, bidder: User, amount: int) -> AuctionBids:
        """
        경매에 입찰합니다. 포인트는 차감하지 않고 보유 포인트가 입찰 금액 이상인지만 확인합니다.

        입찰은 항상 현재 최고가보다 높아야 하므로 마지막으로 입찰한 사람이 곧 현재 1위입니다.
        따라서 현재 1위인 유저는 다른 유저가 입찰하기 전까지 다시 입찰할 수 없습니다.

        Args:
            bidder: 입찰하는 유저
            amount: 입찰 금액

        Raises:
            ValueError: 진행 중이 아니거나 금액이 최소 입찰 금액 미만 · 최대 입찰 금액 초과인 경우 발생합니다.
            Conflict: 입찰자가 이미 현재 1위(마지막 입찰자)인 경우 발생합니다.
            ServiceError.PointInsufficient: 보유 포인트가 입찰 금액보다 적은 경우 발생합니다.

        Returns:
            AuctionBids
        """
        async with self.session as session:
            auction = await self._lock_row()
            if auction.status != AuctionStatus.IN_PROGRESS:
                raise ValueError("진행 중인 경매가 아닙니다.")

            # 락을 잡은 상태에서 DB 기준 최고 입찰을 다시 읽는다. (Redis 캐시는 동시 요청 사이에 어긋날 수 있음)
            highest_bid = await self._get_highest_bid()
            if highest_bid is not None and highest_bid.bidder_id == bidder.id:
                raise Conflict("지금 1위예요. 다른 사람이 입찰한 뒤에 다시 입찰할 수 있어요.")

            highest = highest_bid.amount if highest_bid is not None else None
            min_bid = self.next_min_bid(highest)
            if amount < min_bid:
                raise ValueError(f"입찰 금액은 {min_bid:,} 포인트 이상이어야 합니다.")
            max_bid = self.next_max_bid(highest)
            if max_bid is not None and amount > max_bid:
                raise ValueError(f"한 번에 {max_bid:,} 포인트까지만 입찰할 수 있습니다.")

            # 보유 포인트도 최신 값으로 확인한다. (차감은 하지 않으므로 락은 걸지 않음)
            latest = await User.get_by_id(bidder.id, save_cache=False)
            if latest is None or latest.point < amount:
                raise PointInsufficient(user=latest or bidder)

            bid = AuctionBids(auction_id=self.id, bidder_id=bidder.id, amount=amount)
            session.add(bid)
            await session.flush()

        await on_auction_bid(self.id)
        ranking = await self.get_ranking(cache=False)
        await self.publish("ranking", ranking.model_dump(mode="json"))

        self.logs.service_auction.info(
            f"경매 입찰 - ID {self.id}({self.name})에 {bidder.name}({bidder.id})님이 {amount} 포인트로 입찰"
        )
        return bid

    # ---------- Pub/Sub ----------

    @overload
    async def subscribe(self, callback: None) -> PubSub: ...

    @overload
    async def subscribe(
        self, callback: Callable[[SubscribeObject[AuctionSubData]], Awaitable]
    ) -> tuple[Task, PubSub]: ...

    async def subscribe(
        self,
        callback: Callable[[SubscribeObject[AuctionSubData]], Awaitable] | None = None,
    ) -> PubSub | tuple[Task, PubSub]:
        """
        경매의 Redis Pub/Sub 채널을 구독합니다.

        Args:
            callback: 메시지를 받을 때마다 호출할 함수. None이면 PubSub 객체만 돌려줍니다.

        Returns:
            PubSub | tuple[Task, PubSub]: callback이 있으면 수신 Task와 PubSub 객체
        """
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(self.channel)
        self.logs.service_auction.debug(f"[PubSub] 채널 구독 - {self.channel}")

        if callback is None:
            return pubsub

        async def listener():
            async for message in pubsub.listen():
                if isinstance(message["data"], str):
                    message["data"] = AuctionSubData(**loads(message["data"]))
                await callback(SubscribeObject.model_validate(message))

        task = create_task(listener())
        return task, pubsub

    async def unsubscribe(self, pubsub: PubSub):
        """
        경매의 Redis Pub/Sub 채널 구독을 해제합니다.

        Args:
            pubsub: 구독을 해제할 PubSub 객체
        """
        await pubsub.unsubscribe(self.channel)
        await pubsub.close()
        self.logs.service_auction.debug(f"[PubSub] 채널 구독 해제 - {self.channel}")

    async def publish(self, pub_type: AuctionPubType, data: Any):
        """
        경매의 Redis Pub/Sub 채널에 메시지를 발행합니다.

        Args:
            pub_type: 메시지 종류 ("auction": 경매 정보 전체, "ranking": 순위 전체)
            data: 발행할 데이터 (JSON으로 직렬화 가능한 값)
        """
        val = dumps(AuctionSubData(type=pub_type, data=data).model_dump())
        await self.redis.publish(self.channel, message=val)
        self.logs.service_auction.debug(f"[PubSub] 메시지 발행 - {self.channel} / type={pub_type}")
