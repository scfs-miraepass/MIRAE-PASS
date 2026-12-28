from math import ceil

from fastapi import APIRouter, HTTPException, Query, Response, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel, Field, model_validator
from sqlmodel import case, col, func, select

from app.core import LoginDep, ServiceClient
from app.core.cache_events import on_auction_changed
from app.core.error import Conflict, PointInsufficient
from app.core.redis_keys import Keys
from app.core.service.auction import Auction
from app.schemas import AuctionBids, AuctionRanking, AuctionResponse, Auctions, AuctionStatus, UserPermission
from app.schemas.auction import (
    AUCTION_DESCRIPTION_MAX_LENGTH,
    AUCTION_NAME_MAX_LENGTH,
    AuctionDescriptionText,
    AuctionNameText,
)
from app.schemas.object import AuctionSubData, SubscribeObject
from app.schemas.response import ResponseModel, api_responses

router = APIRouter(prefix="/auction", tags=["auction"])
client = ServiceClient()

MAX_PAGE_LIMIT = 100

# 목록 정렬 순서: 진행 중 → 대기 → 종료 → 취소. 같은 상태 안에서는 최신 등록순.
STATUS_ORDER = {
    AuctionStatus.IN_PROGRESS.value: 0,
    AuctionStatus.PENDING.value: 1,
    AuctionStatus.CLOSED.value: 2,
    AuctionStatus.CANCELLED.value: 3,
}


class AuctionCreate(BaseModel):
    name: AuctionNameText = Field(..., description=f"물품 이름 (앞뒤 공백 제외 1~{AUCTION_NAME_MAX_LENGTH}자)")
    description: AuctionDescriptionText = Field(
        None, description=f"물품 설명 (선택, 앞뒤 공백 제외 최대 {AUCTION_DESCRIPTION_MAX_LENGTH}자)"
    )
    start_price: int = Field(0, ge=0, description="시작 가격 (첫 입찰은 이 금액 이상)")
    min_increment: int = Field(100, ge=1, description="최소 변동 가격 (다음 입찰은 현재 최고가 + 이 금액 이상)")
    max_increment: int | None = Field(
        None, ge=1, description="최대 변동 가격 (한 번에 현재 최고가 + 이 금액까지만 입찰 가능, 생략하면 제한 없음)"
    )

    @model_validator(mode="after")
    def _check_increments(self):
        if self.max_increment is not None and self.max_increment < self.min_increment:
            raise ValueError("최대 변동 가격은 최소 변동 가격 이상이어야 합니다.")
        return self


class AuctionUpdate(BaseModel):
    """
    설정 변경 요청. 보낸 필드만 바뀝니다.
    `description`에 빈 문자열을 보내면 설명을 지우고, `max_increment`에 null을 보내면 최대 변동 가격을 없앱니다.
    """

    name: AuctionNameText | None = Field(
        None, description=f"물품 이름 (앞뒤 공백 제외 1~{AUCTION_NAME_MAX_LENGTH}자, 생략하면 유지)"
    )
    description: str | None = Field(
        None,
        max_length=AUCTION_DESCRIPTION_MAX_LENGTH,
        description=f"물품 설명 (최대 {AUCTION_DESCRIPTION_MAX_LENGTH}자, 생략하면 유지, 빈 문자열이면 지움)",
    )
    start_price: int | None = Field(None, ge=0, description="시작 가격 (생략하면 유지)")
    min_increment: int | None = Field(None, ge=1, description="최소 변동 가격 (생략하면 유지)")
    max_increment: int | None = Field(
        None, ge=1, description="최대 변동 가격 (생략하면 유지, null을 보내면 제한 없음으로 바꿈)"
    )


class AuctionBidCreate(BaseModel):
    amount: int = Field(..., gt=0, description="입찰 금액")


def _require(user, permission: UserPermission, detail: str):
    if not user.has_permission(permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


async def _get_auction_or_404(auction_id: int, *, cache: bool = False) -> Auction:
    auction = await client.get_auction(auction_id, cache=cache)
    if auction is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="경매 물품을 찾을 수 없습니다.")
    return auction


@router.get(
    "",
    operation_id="get_auction_list",
    response_model=ResponseModel[list[AuctionResponse]],
    responses=api_responses(
        {
            200: "경매 목록 조회 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="경매 목록",
    description="포인트 경매 물품 목록을 가져옵니다. 진행 중 → 대기 → 종료 → 취소 순이며 같은 상태 안에서는 최신 등록순입니다.",
)
async def get_auction_list(
    response: Response,
    auth_data: LoginDep,
    limit: int = Query(20, ge=1, le=MAX_PAGE_LIMIT, description=f"페이지 당 데이터 갯수 (최대 {MAX_PAGE_LIMIT})"),
    offset: int = Query(0, ge=0, description="건너뛸 데이터 갯수"),
):
    user, _ = auth_data
    _require(user, UserPermission.VIEW_AUCTION, "포인트 경매를 볼 권한이 없습니다.")

    ver = await client.redis.get_version(Keys.Auction.VERSION())
    cache_key = Keys.Auction.PAGE(ver=ver, limit=limit, offset=offset)
    count_key = Keys.Auction.COUNT()

    cached = await client.redis.get(cache_key)
    cached_count = await client.redis.get(count_key)
    if cached is not None and cached_count is not None:
        response.headers["X-CACHED"] = "true"
        response.headers["X-MAX-PAGE"] = str(ceil(int(cached_count) / limit))
        return ResponseModel[list[AuctionResponse]](
            success=True, data=[AuctionResponse.model_validate(item) for item in cached]
        )

    async with client.session as session:
        if cached_count is not None:
            count = int(cached_count)
        else:
            count = (await session.execute(select(func.count()).select_from(Auctions))).scalar() or 0
            await client.redis.set(count_key, count)

        order = case(STATUS_ORDER, value=col(Auctions.status), else_=9)
        query = select(Auctions).order_by(order, col(Auctions.id).desc()).limit(limit).offset(offset)
        rows = list((await session.execute(query)).scalars().all())

    items = [await Auction(row).to_response() for row in rows]
    await client.redis.set(cache_key, [item.model_dump(mode="json") for item in items])

    response.headers["X-CACHED"] = "false"
    response.headers["X-MAX-PAGE"] = str(ceil(count / limit))
    return ResponseModel[list[AuctionResponse]](success=True, data=items)


@router.post(
    "",
    operation_id="create_auction",
    response_model=ResponseModel[AuctionResponse],
    responses=api_responses(
        {
            201: "경매 물품 등록 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
        }
    ),
    status_code=status.HTTP_201_CREATED,
    summary="경매 물품 등록",
    description="새 경매 물품을 대기(`Pending`) 상태로 등록합니다. 시작은 [경매 시작] API로 따로 합니다.",
)
async def create_auction(body: AuctionCreate, auth_data: LoginDep):
    user, _ = auth_data
    _require(user, UserPermission.MANAGE_AUCTION, "포인트 경매를 관리할 권한이 없습니다.")

    async with client.session as session:
        row = Auctions(
            name=body.name,
            description=body.description,
            start_price=body.start_price,
            min_increment=body.min_increment,
            max_increment=body.max_increment,
        )
        session.add(row)
        await session.flush()

    await on_auction_changed(row.id)
    client.logs.service_auction.info(
        f"경매 물품 등록 - ID {row.id}({row.name}) 시작 가격 {row.start_price}, 최소 변동 {row.min_increment}, "
        f"최대 변동 {row.max_increment} By. {user.name}({user.id})"
    )
    return ResponseModel[AuctionResponse](success=True, data=await Auction(row).to_response())


@router.get(
    "/{auction_id}",
    operation_id="get_auction",
    response_model=ResponseModel[AuctionResponse],
    responses=api_responses(
        {
            200: "경매 조회 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="경매 조회",
    description="경매 물품 하나를 현재 최고가 · 입찰 수 · 낙찰자와 함께 가져옵니다.",
)
async def get_auction(auction_id: int, auth_data: LoginDep):
    user, _ = auth_data
    _require(user, UserPermission.VIEW_AUCTION, "포인트 경매를 볼 권한이 없습니다.")

    auction = await _get_auction_or_404(auction_id, cache=True)
    return ResponseModel[AuctionResponse](success=True, data=await auction.to_response())


@router.patch(
    "/{auction_id}",
    operation_id="update_auction",
    response_model=ResponseModel[AuctionResponse],
    responses=api_responses(
        {
            200: "설정 변경 성공",
            400: "종료되거나 취소된 경매이거나, 최대 변동 가격이 최소 변동 가격보다 작음",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="경매 설정 변경",
    description=(
        "물품 이름 · 설명 · 시작 가격 · 최소 · 최대 변동 가격을 바꿉니다. 진행 중에도 바꿀 수 있으며, "
        "시작 가격을 올려도 이미 들어온 입찰은 유지되고 다음 입찰의 최소 금액에만 반영됩니다. "
        "`max_increment`에 null을 보내면 최대 변동 가격을 없앱니다."
    ),
)
async def update_auction(auction_id: int, body: AuctionUpdate, auth_data: LoginDep):
    user, _ = auth_data
    _require(user, UserPermission.MANAGE_AUCTION, "포인트 경매를 관리할 권한이 없습니다.")

    auction = await _get_auction_or_404(auction_id)
    description = body.description.strip() if body.description is not None else None
    try:
        data = await auction.update_settings(
            name=body.name,
            description=description or None,
            clear_description=description == "",
            start_price=body.start_price,
            min_increment=body.min_increment,
            max_increment=body.max_increment,
            # 생략(유지)과 null(제한 없음)을 구분하기 위해 요청에 실제로 들어 있었는지 확인한다.
            clear_max_increment="max_increment" in body.model_fields_set and body.max_increment is None,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    client.logs.service_auction.info(f"경매 설정 변경 요청 - ID {auction_id} By. {user.name}({user.id})")
    return ResponseModel[AuctionResponse](success=True, data=data)


@router.delete(
    "/{auction_id}",
    operation_id="delete_auction",
    responses=api_responses(
        {
            204: "경매 삭제 성공",
            400: "낙찰이 완료된 경매는 삭제할 수 없음",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_204_NO_CONTENT,
    summary="경매 삭제",
    description="경매 물품을 입찰 기록과 함께 삭제합니다. 낙찰이 완료되어 포인트가 차감된 경매는 기록 보존을 위해 삭제할 수 없습니다.",
)
async def delete_auction(auction_id: int, auth_data: LoginDep):
    user, _ = auth_data
    _require(user, UserPermission.MANAGE_AUCTION, "포인트 경매를 관리할 권한이 없습니다.")

    auction = await _get_auction_or_404(auction_id)
    try:
        await auction.delete()
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    client.logs.service_auction.info(f"경매 삭제 요청 - ID {auction_id} By. {user.name}({user.id})")


async def _transition(auction_id: int, auth_data: LoginDep, action: str) -> ResponseModel[AuctionResponse]:
    user, _ = auth_data
    _require(user, UserPermission.MANAGE_AUCTION, "포인트 경매를 관리할 권한이 없습니다.")

    auction = await _get_auction_or_404(auction_id)
    try:
        data = await getattr(auction, action)()
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    client.logs.service_auction.info(f"경매 {action} 요청 - ID {auction_id} By. {user.name}({user.id})")
    return ResponseModel[AuctionResponse](success=True, data=data)


@router.post(
    "/{auction_id}/start",
    operation_id="start_auction",
    response_model=ResponseModel[AuctionResponse],
    responses=api_responses(
        {
            200: "경매 시작 성공",
            400: "대기 중인 경매가 아님",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="경매 시작",
    description="대기 중인 경매를 시작합니다. 이때부터 입찰할 수 있습니다.",
)
async def start_auction(auction_id: int, auth_data: LoginDep):
    return await _transition(auction_id, auth_data, "start")


@router.post(
    "/{auction_id}/close",
    operation_id="close_auction",
    response_model=ResponseModel[AuctionResponse],
    responses=api_responses(
        {
            200: "경매 종료 성공 (응답의 `winner`가 null이면 유찰)",
            400: "진행 중인 경매가 아님",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="경매 종료 (낙찰)",
    description=(
        "진행 중인 경매를 종료하고 낙찰 처리합니다. 순위 1위부터 보유 포인트를 확인해 낼 수 있는 첫 유저에게 낙찰하며 "
        "그 자리에서 포인트를 차감합니다. 아무도 낼 수 없으면 낙찰자 없이(유찰) 종료합니다."
    ),
)
async def close_auction(auction_id: int, auth_data: LoginDep):
    return await _transition(auction_id, auth_data, "close")


@router.post(
    "/{auction_id}/cancel",
    operation_id="cancel_auction",
    response_model=ResponseModel[AuctionResponse],
    responses=api_responses(
        {
            200: "경매 취소 성공",
            400: "이미 종료되거나 취소된 경매",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="경매 취소",
    description="대기 중이거나 진행 중인 경매를 포인트 차감 없이 취소합니다.",
)
async def cancel_auction(auction_id: int, auth_data: LoginDep):
    return await _transition(auction_id, auth_data, "cancel")


@router.post(
    "/{auction_id}/bid",
    operation_id="create_auction_bid",
    response_model=ResponseModel[AuctionBids],
    responses=api_responses(
        {
            201: "입찰 성공",
            400: "진행 중이 아니거나 금액이 최소 입찰 금액 미만 · 최대 입찰 금액 초과",
            401: "세션이 만료되었거나 유효하지 않음",
            402: "보유 포인트 부족",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
            409: "이미 현재 1위(마지막 입찰자)라 다른 사람이 입찰하기 전까지 다시 입찰할 수 없음",
        }
    ),
    status_code=status.HTTP_201_CREATED,
    summary="입찰",
    description=(
        "진행 중인 경매에 입찰합니다. 첫 입찰은 시작 가격 이상, 이후 입찰은 현재 최고가 + 최소 변동 가격 이상이어야 하며, "
        "최대 변동 가격이 있으면 현재 최고가 + 최대 변동 가격까지만 걸 수 있습니다. "
        "현재 1위(마지막 입찰자)는 다른 사람이 입찰하기 전까지 다시 입찰할 수 없습니다. "
        "포인트는 입찰 시점에 차감하지 않고 보유 포인트가 입찰 금액 이상인지만 확인합니다."
    ),
)
async def create_auction_bid(auction_id: int, body: AuctionBidCreate, auth_data: LoginDep):
    user, _ = auth_data
    _require(user, UserPermission.JOIN_AUCTION, "포인트 경매에 입찰할 권한이 없습니다.")

    auction = await _get_auction_or_404(auction_id)
    try:
        bid = await auction.add_bid(bidder=user, amount=body.amount)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Conflict as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except PointInsufficient as e:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(e))

    return ResponseModel[AuctionBids](success=True, data=bid)


@router.get(
    "/{auction_id}/ranking",
    operation_id="get_auction_ranking",
    response_model=ResponseModel[AuctionRanking],
    responses=api_responses(
        {
            200: "순위 조회 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "경매 물품을 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="실시간 순위 조회",
    description="입찰한 모든 유저를 금액 내림차순으로 가져옵니다. 유저마다 마지막(최고) 입찰 하나만 포함됩니다.",
)
async def get_auction_ranking(auction_id: int, auth_data: LoginDep):
    user, _ = auth_data
    _require(user, UserPermission.VIEW_AUCTION, "포인트 경매를 볼 권한이 없습니다.")

    auction = await _get_auction_or_404(auction_id, cache=True)
    return ResponseModel[AuctionRanking](success=True, data=await auction.get_ranking())


@router.websocket("/{auction_id}/ws")
async def auction_websocket(websocket: WebSocket, auth_data: LoginDep, auction_id: int):
    """
    경매 정보와 실시간 순위를 전달하는 WebSocket. 연결 직후 `auction`, `ranking` 메시지를 한 번씩 보내고,
    이후 입찰 · 설정 변경 · 상태 변경이 있을 때마다 Pub/Sub으로 전파된 메시지를 그대로 전달합니다.
    """
    user, _ = auth_data
    await websocket.accept()
    client.logs.service_auction.info(f"[WS] 연결 수락 - 경매 {auction_id} / {user.name}({user.id})")

    if not user.has_permission(UserPermission.VIEW_AUCTION):
        client.logs.service_auction.warning(f"[WS] 연결 거부(권한 없음) - 경매 {auction_id} / {user.name}({user.id})")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    auction = await client.get_auction(auction_id, cache=True)
    if auction is None:
        client.logs.service_auction.warning(f"[WS] 연결 거부(경매 없음) - 경매 {auction_id} / {user.name}({user.id})")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # 초기 상태를 보내는 동안 들어온 입찰 · 설정 변경을 놓치지 않도록 구독을 먼저 열고,
    # 초기 전송이 끝날 때까지 받은 메시지는 버퍼에 모아 두었다가 그 뒤에 순서대로 전달한다.
    # (초기 상태보다 먼저 보내면 더 오래된 초기 상태가 최신 메시지를 덮어쓴다)
    initial_sent = False
    buffered: list[AuctionSubData] = []

    async def redis_callback(data: SubscribeObject[AuctionSubData]):
        if data.type != "message":
            return
        if not initial_sent:
            buffered.append(data.data)
            return
        await websocket.send_json(data.data.model_dump(mode="json"))

    listener_task, pubsub = await auction.subscribe(redis_callback)
    try:
        # 연결 직후 현재 상태를 한 번 보내 화면이 바로 채워지도록 한다. (캐시 대신 최신 값)
        await websocket.send_json(
            AuctionSubData(
                type="auction", data=(await auction.to_response(cache=False)).model_dump(mode="json")
            ).model_dump()
        )
        await websocket.send_json(
            AuctionSubData(
                type="ranking", data=(await auction.get_ranking(cache=False)).model_dump(mode="json")
            ).model_dump()
        )
        initial_sent = True
        for message in buffered:
            await websocket.send_json(message.model_dump(mode="json"))
        buffered.clear()

        while True:
            # 클라이언트가 보내는 메시지는 사용하지 않지만, 연결 종료를 감지하기 위해 계속 받는다.
            await websocket.receive_text()
    except WebSocketDisconnect:
        client.logs.service_auction.info(f"[WS] 연결 종료 - 경매 {auction_id} / {user.name}({user.id})")
    finally:
        listener_task.cancel()
        await auction.unsubscribe(pubsub)
