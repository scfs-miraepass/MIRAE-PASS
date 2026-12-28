from enum import IntFlag, StrEnum
from typing import Any, cast

from hangulpy import get_chosung_string, split_hangul_string
from pydantic import ConfigDict, GetJsonSchemaHandler, field_serializer
from pydantic_core import core_schema
from sqlalchemy import BigInteger, Connection, event, insert
from sqlmodel import Field, Relationship, SQLModel, delete
from functools import reduce
from operator import or_

from app.core import LoggerCore

from .point import PointHistory, PointHistoryType
from .post import Posts
from .stamp import Stamps


class UserType(StrEnum):
    student = "student"
    teacher = "teacher"
    service = "service"


class UserPermission(IntFlag):
    """
    유저 권한 IntFlag.
    작명시 `동사_목적`으로 작성하며, 대문자로만 작성한다.
    예) 포인트 관리 -> MANAGE_POINT

    사용할 수 있는 비트는 2**0 ~ 2**52 입니다.
    - DB 컬럼(`users.permissions`)은 BIGINT이지만, 권한 값은 JSON 숫자로 프런트엔드에 전달되므로
      JS `Number.MAX_SAFE_INTEGER`(2**53 - 1)를 넘으면 정확하게 표현되지 않습니다.
    - 프런트엔드는 32비트 비트 연산(`&`, `|`) 대신 BigInt 기반 헬퍼(`hasPermission` 등)로 판정합니다.
    - 2**53 이상 비트를 정의하면 모듈 끝의 검사에서 import 시점에 실패합니다.
    """

    NONE = 0

    SEARCH_USER = 2**17
    """사용자를 검색할 수 있는 권한"""

    _DEDUCT_POINT = 2**0
    DEDUCT_POINT = _DEDUCT_POINT | SEARCH_USER
    """포인트를 차감할 수 있는 권한"""

    _GRANT_POINT = 2**1
    GRANT_POINT = _GRANT_POINT | SEARCH_USER
    """포인트를 지급할 수 있는 권한"""

    _MANAGE_POINT = 2**2
    MANAGE_POINT = _MANAGE_POINT | SEARCH_USER
    """
    포인트 관리 권한
    - 교사/학생 상관없으며 제한을 받지 않는 포인트 지급이 가능해짐
    **해당 권한을 가진 사용자는 포인트 랭킹에 표기되지 않습니다**
    """

    # 2**3, 2**4 (CREATE_QUEST, MANAGE_QUEST): 퀘스트 기능 제거로 사용 중지. 이미 저장된 권한 값과 섞이지 않도록 재사용하지 않습니다.

    _GIVE_STAMP = 2**5
    GIVE_STAMP = _GIVE_STAMP | SEARCH_USER
    """스탬프를 다른 유저에게 지급할 권한"""

    VIEW_RANK = 2**6
    """포인트 랭크를 확인 할 수 있는 권한"""

    VIEW_POINT = 2**7
    """보유중인 포인트를 확인 할 수 있는 권한"""

    VIEW_POINT_HISTORY = 2**8
    """자기 자신의 포인트 기록을 확인 할 수 있는 권한"""

    MANAGE_POST = 2**9
    """
    게시글 관리 권한
    - 다른 유저의 게시글 삭제
    """

    CREATE_POST = 2**10
    """게시글 생성 권한"""

    _VIEW_USER_POINT = 2**11
    VIEW_USER_POINT = _VIEW_USER_POINT | SEARCH_USER
    """다른 사용자의 보유중인 포인트를 확인 할 수 있는 권한"""

    # 2**12 (JOIN_QUEST): 퀘스트 기능 제거로 사용 중지. 재사용하지 않습니다.

    _MANAGE_USER = 2**13
    MANAGE_USER = _MANAGE_USER | SEARCH_USER
    """
    유저 관리 권한
    - 유저 생성, 수정, 삭제
    - 일괄 포인트 지급
    - 유저 목록 조회
    """

    VIEW_POST = 2**14
    """게시글을 볼 수 있는 권한"""

    VIEW_STAMP = 2**15
    """스템프를 볼 수 있는 권한"""

    # 2**16 (VIEW_QUEST): 퀘스트 기능 제거로 사용 중지. 재사용하지 않습니다.

    _JOIN_KARAOKE = 2**18
    JOIN_KARAOKE = _JOIN_KARAOKE | SEARCH_USER
    """노래방 경매를 참여 할 수 있는 권한"""

    MANAGE_KARAOKE = 2**19
    """노래방 경매를 관리(예약 생성, 삭제 및 확인) 할 수 있는 사람"""

    VIEW_KARAOKE = 2**20
    """노래방 경매를 확인할 수 있는 권한"""

    _GIVE_STICKER = 2**21
    GIVE_STICKER = _GIVE_STICKER | SEARCH_USER
    """학생 · 교사에게 스티커를 지급하고 학급에 직접 지급할 수 있는 권한 (기본: 서비스 계정)"""

    VIEW_STICKER = 2**22
    """자신의 스티커 보유 수와 스티커 랭킹(개인/학급)을 확인할 수 있는 권한"""

    _MANAGE_STICKER = 2**23
    MANAGE_STICKER = _MANAGE_STICKER | SEARCH_USER
    """
    스티커 관리 권한
    - 스티커 지급 / 회수
    - 현재 기간 스티커 기록 조회
    - 스티커 수동 초기화
    """

    GIVE_CLASS_STICKER = 2**24
    """받은 스티커를 원하는 학급에 전달할 수 있는 권한 (기본: 교사)"""

    VIEW_MEAL = 2**25
    """학교 급식(조식 · 중식 · 석식) 식단을 확인할 수 있는 권한 (기본: 학생, 교사)"""

    _SEND_NOTIFICATION = 2**26
    SEND_NOTIFICATION = _SEND_NOTIFICATION | SEARCH_USER
    """관리자가 대상을 골라 앱 알림(웹 푸시)을 보낼 수 있는 권한 (대상 유저 검색 포함)"""

    _MANAGE_EVENT = 2**27
    MANAGE_EVENT = _MANAGE_EVENT | SEARCH_USER
    """
    이벤트 방명록 관리 권한 (기본: 교사, 관리자)
    - 이벤트 생성 · 삭제 · 방명록 초기화
    - 학생의 이벤트 참여 여부 확인 · 참여 기록
    """

    VIEW_AUCTION = 2**28
    """포인트 경매 물품 목록과 경매 화면을 볼 수 있는 권한 (기본: 학생, 교사, 관리자). 중계 화면은 로그인 없이 열립니다."""

    _JOIN_AUCTION = 2**29
    JOIN_AUCTION = _JOIN_AUCTION | VIEW_AUCTION
    """포인트 경매에 입찰할 수 있는 권한 (보기 포함, 기본: 학생, 교사)"""

    MANAGE_AUCTION = 2**30
    """
    포인트 경매 관리 권한 (기본: 관리자)
    - 물품 등록 · 설정 변경 · 삭제
    - 경매 시작 · 종료(낙찰) · 취소
    """

    _GRANT_ONCE_POINT = 2**31
    GRANT_ONCE_POINT = _GRANT_ONCE_POINT | SEARCH_USER
    """
    유저에게 1회 한정 포인트(3,000 · 5,000)를 지급할 권한
    - 유저마다 평생 한 번만 지급되며, 지급 한도 · 지급자 보상 없이 처리됨
    - 기본 부여 없음 (관리자가 admin에서 수동으로 부여)
    """

    STUDENT = (
        VIEW_RANK
        | VIEW_POINT
        | VIEW_POINT_HISTORY
        | VIEW_POST
        | VIEW_KARAOKE
        | JOIN_KARAOKE
        | VIEW_STICKER
        | VIEW_MEAL
        | JOIN_AUCTION
    )
    TEACHER = (
        GRANT_POINT
        | VIEW_RANK
        | VIEW_POINT
        | VIEW_POINT_HISTORY
        | VIEW_USER_POINT
        | VIEW_POST
        | VIEW_STAMP
        | VIEW_KARAOKE
        | JOIN_KARAOKE
        | VIEW_STICKER
        | GIVE_CLASS_STICKER
        | VIEW_MEAL
        | MANAGE_EVENT
        | JOIN_AUCTION
    )
    ADMIN = (
        MANAGE_USER
        | MANAGE_POST
        | CREATE_POST
        | MANAGE_KARAOKE
        | VIEW_KARAOKE
        | MANAGE_STICKER
        | VIEW_STICKER
        | SEND_NOTIFICATION
        | MANAGE_EVENT
        | MANAGE_AUCTION
        | VIEW_AUCTION
    )
    # 클래스 본문의 locals()에는 `__firstlineno__`(클래스 정의 줄 번호, int) 같은 dunder 값도 들어 있어,
    # 그대로 합치면 줄 번호의 비트가 권한으로 섞이므로 제외합니다.
    ALL = reduce(
        or_,
        (value for name, value in locals().items() if isinstance(value, int) and not name.startswith("__")),
        0,
    )

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema_: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> dict[str, Any]:
        json_schema = handler(core_schema_)
        json_schema = handler.resolve_ref_schema(json_schema)

        if "enum" in json_schema:
            varnames = []
            for val in json_schema["enum"]:
                try:
                    member = cls(val)
                    if member.name:
                        varnames.append(member.name)
                    else:
                        varnames.append(f"FLAG_{val}")
                except ValueError:
                    varnames.append(f"FLAG_{val}")

            json_schema["x-enum-varnames"] = varnames
            json_schema["x-enumNames"] = varnames

        return json_schema


class User(SQLModel):
    id: int | None = Field(
        primary_key=True,
        default=None,
        description="고유 ID. 교사, 서비스의 경우 자동생성. 학생의 경우 학번 사용",
        index=True,
    )  # autoincrement

    type: UserType = Field(description="유저 종류 (학생, 교사, 서비스)", index=True)
    name: str = Field(description="이름")
    grade: int | None = Field(description="학년")
    number: int | None = Field(description="반")
    point: int = Field(0, description="보유 포인트")
    total_point: int = Field(0, description="누적 포인트")

    # 2**31 이상 비트도 저장할 수 있도록 BIGINT를 사용합니다. (MySQL INT는 32비트 부호 있는 정수)
    permissions: int = Field(UserPermission.NONE.value, sa_type=BigInteger, description="사용자 권한")

    history_type: PointHistoryType | None = Field(None, description="해당 유저가 포인트 지급/차감시 포인트 기록 타입")

    @field_serializer("type")
    def serialize_type(self, type_value: Any, _info):
        if isinstance(type_value, UserType):
            return type_value.value
        return type_value

    @field_serializer("history_type")
    def serialize_history_type(self, type_value: Any, _info):
        if isinstance(type_value, PointHistoryType):
            return type_value.value
        return type_value

    def __setattr__(self, name, value):
        if name == "point":
            current_point = getattr(self, "point", 0)
            if value is not None and current_point is not None and value > current_point:
                diff = value - current_point
                self.total_point = getattr(self, "total_point", 0) + diff
        super().__setattr__(name, value)


class UserSummary(SQLModel):
    """다른 응답에 함께 담는 유저 요약 정보"""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    id: int = Field(description="고유 ID")
    type: UserType = Field(description="유저 종류 (학생, 교사, 서비스)")
    name: str = Field(description="이름")
    grade: int | None = Field(None, description="학년")
    number: int | None = Field(None, description="반")


class Users(User, table=True):
    password: str | None = Field(description="비밀번호")
    kiosk_password: str | None = Field(description="키오스크 결제 비밀번호")

    search: list[UserSearch] = Relationship(back_populates="user", passive_deletes=True)
    history: list[PointHistory] = Relationship(back_populates="user", passive_deletes=True)
    stamps: list[Stamps] = Relationship(back_populates="user", passive_deletes=True)

    posts: list[Posts] = Relationship(back_populates="author")


class UserSearch(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)  # autoincrement

    user: Users = Relationship(back_populates="search")
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE", index=True)
    value: str = Field(index=True)


def _generate_search_entries(target: Users) -> list[UserSearch]:
    decomposed = "".join(split_hangul_string(target.name.replace(" ", "")))
    chosung = get_chosung_string(target.name)
    return [
        UserSearch(user_id=target.id, value=decomposed),
        UserSearch(user_id=target.id, value=chosung),
    ]


@event.listens_for(Users, "after_insert")
def user_search_insert(mapper, connection: Connection, target: Users):
    if not target.name or not target.id:
        return

    LoggerCore.service.info(f"Generating search entries for new user: {target.name} (ID: {target.id})")
    search_entries = _generate_search_entries(target)
    # 성능을 위해 대량 삽입을 사용하거나 세션에 추가
    connection.execute(
        insert(UserSearch),
        [entry.model_dump() for entry in search_entries],
    )


@event.listens_for(Users, "after_update")
def user_search_update(mapper, connection: Connection, target: Users):
    # 이름이 변경된 경우에만 실행하도록 검사
    state = getattr(target, "_sa_instance_state", None)
    if state:
        history = state.get_history("name", True)
        if not history.has_changes():
            return

    LoggerCore.service.info(f"Updating search entries for user ID: {target.id} due to name change")
    connection.execute(delete(UserSearch).where(cast(Any, UserSearch.user_id == target.id)))
    if target.name:
        search_entries = _generate_search_entries(target)
        connection.execute(
            insert(UserSearch),
            [entry.model_dump() for entry in search_entries],
        )


# 권한 값은 JSON 숫자로 프런트엔드에 전달되므로 JS가 정확히 표현할 수 있는 범위(2**53 미만)를 넘는 비트는 정의할 수 없습니다.
assert UserPermission.ALL < 2**53, "UserPermission 비트는 2**52까지만 사용할 수 있습니다. (JS Number.MAX_SAFE_INTEGER)"
