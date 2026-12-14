from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core import LoginDep, ServiceClient
from app.core.error import Conflict
from app.core.service.event import Event
from app.schemas import EventParticipant, EventParticipationStatus, EventResponse, UserPermission
from app.schemas.event import EVENT_MEMO_MAX_LENGTH, EVENT_NAME_MAX_LENGTH, EventMemoText, EventNameText
from app.schemas.response import ResponseModel, api_responses

client = ServiceClient()


async def require_manage_event(auth_data: LoginDep) -> None:
    """이벤트 방명록 관리 권한이 없으면 403을 던집니다. 이 라우터의 모든 엔드포인트에 적용됩니다."""
    user, _ = auth_data
    if not user.has_permission(UserPermission.MANAGE_EVENT):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="이벤트 방명록을 관리할 권한이 없습니다.",
        )


router = APIRouter(prefix="/event", tags=["event"], dependencies=[Depends(require_manage_event)])


class EventCreate(BaseModel):
    name: EventNameText = Field(..., description=f"이벤트 이름 (앞뒤 공백 제외 1~{EVENT_NAME_MAX_LENGTH}자)")


class EventParticipationCreate(BaseModel):
    user_id: int = Field(..., description="참여를 기록할 학생의 고유 ID")
    memo: EventMemoText = Field(
        None,
        description=f"기록에 남길 메모 (선택, 앞뒤 공백 제외 최대 {EVENT_MEMO_MAX_LENGTH}자. 비어 있으면 저장하지 않음)",
    )


async def _get_event_or_404(event_id: int) -> Event:
    event = await client.get_event(event_id)
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="이벤트를 찾을 수 없습니다.")
    return event


@router.get(
    "",
    operation_id="list_events",
    response_model=ResponseModel[list[EventResponse]],
    responses=api_responses(
        {
            200: "이벤트 목록 조회 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="이벤트 목록",
    description="모든 이벤트를 참여자 수와 함께 최신순으로 가져옵니다.",
)
async def list_events():
    return ResponseModel(success=True, data=await Event.list_all())


@router.post(
    "",
    operation_id="create_event",
    response_model=ResponseModel[EventResponse],
    responses=api_responses(
        {
            201: "이벤트 생성 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            409: "같은 이름의 이벤트가 이미 있음",
        }
    ),
    status_code=status.HTTP_201_CREATED,
    summary="이벤트 생성",
    description="새 이벤트(방명록)를 만듭니다. 만들어진 이벤트는 권한이 있는 모든 담당자에게 공유됩니다.",
)
async def create_event(operation: EventCreate, auth_data: LoginDep):
    user, _ = auth_data

    try:
        event = await user.create_event(name=operation.name)
    except Conflict as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    return ResponseModel(
        success=True,
        data=EventResponse.model_validate(event._payload, update={"participant_count": 0}),
    )


@router.delete(
    "/{event_id}",
    operation_id="delete_event",
    responses=api_responses(
        {
            204: "이벤트 삭제 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "이벤트를 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_204_NO_CONTENT,
    summary="이벤트 삭제",
    description="이벤트를 삭제합니다. 방명록(참여 기록)도 함께 지워지며 되돌릴 수 없습니다.",
)
async def delete_event(event_id: int):
    event = await _get_event_or_404(event_id)
    await event.delete()


@router.post(
    "/{event_id}/reset",
    operation_id="reset_event",
    response_model=ResponseModel[int],
    responses=api_responses(
        {
            200: "방명록 초기화 성공 (지운 참여 기록 수)",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "이벤트를 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="방명록 초기화",
    description="이벤트의 참여 기록을 모두 지웁니다. 이벤트는 남으며, 지운 기록은 되돌릴 수 없습니다.",
)
async def reset_event(event_id: int):
    event = await _get_event_or_404(event_id)
    return ResponseModel(success=True, data=await event.reset())


@router.get(
    "/{event_id}/participants",
    operation_id="list_event_participants",
    response_model=ResponseModel[list[EventParticipant]],
    responses=api_responses(
        {
            200: "참여자 목록 조회 성공",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "이벤트를 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="참여자 목록",
    description="이벤트 방명록에 기록된 학생을 최근 기록 순으로 가져옵니다.",
)
async def list_event_participants(event_id: int):
    event = await _get_event_or_404(event_id)
    return ResponseModel(success=True, data=await event.list_participants())


@router.get(
    "/{event_id}/participants/{user_id}",
    operation_id="get_event_participation",
    response_model=ResponseModel[EventParticipationStatus],
    responses=api_responses(
        {
            200: "참여 여부 조회 성공",
            400: "대상 유저가 학생이 아님",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "이벤트 또는 유저를 찾을 수 없음",
        }
    ),
    status_code=status.HTTP_200_OK,
    summary="참여 여부 확인",
    description="학생이 이벤트 방명록에 기록되어 있는지 확인합니다.",
)
async def get_event_participation(event_id: int, user_id: int):
    event = await _get_event_or_404(event_id)
    target = await client.get_user(user_id, cache=True)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="유저를 찾을 수 없습니다.")

    try:
        result = await event.get_participation_status(target)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return ResponseModel(success=True, data=result)


@router.post(
    "/{event_id}/participants",
    operation_id="record_event_participation",
    response_model=ResponseModel[EventParticipationStatus],
    responses=api_responses(
        {
            201: "참여 기록 성공",
            400: "대상 유저가 학생이 아님",
            401: "세션이 만료되었거나 유효하지 않음",
            403: "권한이 없음",
            404: "이벤트 또는 유저를 찾을 수 없음",
            409: "이미 방명록에 기록된 학생",
        }
    ),
    status_code=status.HTTP_201_CREATED,
    summary="참여 기록",
    description="학생의 참여를 이벤트 방명록에 기록합니다. 한 학생은 이벤트마다 한 번만 기록할 수 있습니다.",
)
async def record_event_participation(event_id: int, operation: EventParticipationCreate, auth_data: LoginDep):
    user, _ = auth_data

    event = await _get_event_or_404(event_id)
    target = await client.get_user(operation.user_id, cache=True)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="유저를 찾을 수 없습니다.")

    try:
        result = await user.record_event_participation(event, target, memo=operation.memo)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Conflict as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    return ResponseModel(success=True, data=result)
