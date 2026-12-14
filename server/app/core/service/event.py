from typing import TYPE_CHECKING

from sqlalchemy.exc import IntegrityError
from sqlmodel import col, delete, func, select

from app.schemas import (
    EventParticipant,
    EventParticipations,
    EventParticipationStatus,
    EventResponse,
    Events,
    Users,
    UserType,
    UserSummary,
)

from ..core import DatabaseCore, ServiceCore
from ..error import Conflict

if TYPE_CHECKING:
    from .user import User

    _Type = Events
else:
    _Type = object


class Event(ServiceCore[Events], _Type):
    """
    이벤트 방명록 서비스.

    이벤트는 권한을 가진 담당자 전원에게 공유되며, 캐시는 사용하지 않는다.
    (조회 빈도가 낮고 참여 여부는 항상 최신 값이어야 하므로 매번 DB에서 읽는다.)
    """

    def _to_status(self, user: User, row: EventParticipations | None) -> EventParticipationStatus:
        """참여 기록 행을 응답 모델로 바꿉니다. 기록이 없으면 미참여로 표시합니다."""
        return EventParticipationStatus(
            event_id=self.id,
            user_id=user.id,
            participated=row is not None,
            participated_at=row.created_at if row is not None else None,
            memo=row.memo if row is not None else None,
        )

    @classmethod
    async def get_by_id(cls, event_id: int) -> Event | None:
        """
        ID로 이벤트를 가져옵니다. 캐시를 거치지 않습니다.

        Args:
            event_id: 이벤트 ID

        Returns:
            Event | None
        """
        async with DatabaseCore.session() as session:
            payload = await session.get(Events, event_id)
        return cls(payload=payload)

    @staticmethod
    async def list_all() -> list[EventResponse]:
        """
        모든 이벤트를 참여자 수와 함께 최신순으로 가져옵니다.

        Returns:
            list[EventResponse]
        """
        async with DatabaseCore.session() as session:
            query = (
                select(Events, func.count(col(EventParticipations.user_id)))
                .outerjoin(
                    EventParticipations,
                    col(EventParticipations.event_id) == col(Events.id),
                )
                .group_by(col(Events.id))
                .order_by(col(Events.created_at).desc(), col(Events.id).desc())
            )
            rows = (await session.execute(query)).all()

        return [EventResponse.model_validate(event, update={"participant_count": count}) for event, count in rows]

    async def delete(self):
        """
        이벤트를 삭제합니다. 방명록(참여 기록)은 외래 키 CASCADE로 함께 지워집니다.
        """
        async with self.session as session:
            await session.execute(delete(Events).where(col(Events.id) == self.id))

        self.logs.service_event.info(f"이벤트 삭제 - ID {self.id}({self.name})")

    async def reset(self) -> int:
        """
        방명록을 비웁니다. 이벤트 자체는 남깁니다.

        Returns:
            int: 지운 참여 기록 수
        """
        async with self.session as session:
            result = await session.execute(
                delete(EventParticipations).where(col(EventParticipations.event_id) == self.id)
            )
            count = result.rowcount or 0

        self.logs.service_event.info(f"방명록 초기화 - 이벤트 {self.id}({self.name}) {count}건 삭제")
        return count

    async def get_participation(self, user: User) -> EventParticipations | None:
        """
        학생의 참여 기록을 가져옵니다.

        Args:
            user: 학생

        Returns:
            EventParticipations | None: 기록이 없으면 None
        """
        async with self.session as session:
            return await session.get(EventParticipations, (self.id, user.id))

    async def list_participants(self) -> list[EventParticipant]:
        """
        방명록에 기록된 참여자를 최근 기록 순으로 가져옵니다.

        Returns:
            list[EventParticipant]
        """
        async with self.session as session:
            query = (
                select(EventParticipations, Users)
                .outerjoin(Users, col(Users.id) == col(EventParticipations.user_id))
                .where(col(EventParticipations.event_id) == self.id)
                .order_by(col(EventParticipations.created_at).desc(), col(EventParticipations.user_id).desc())
            )
            rows = (await session.execute(query)).all()

        return [
            EventParticipant(
                user=UserSummary.model_validate(user) if user is not None else None,
                user_id=row.user_id,
                participated_at=row.created_at,
                memo=row.memo,
            )
            for row, user in rows
        ]

    async def get_participation_status(self, user: User) -> EventParticipationStatus:
        """
        학생의 참여 여부를 응답 모델로 가져옵니다.

        Args:
            user: 학생

        Raises:
            ValueError: 대상 유저가 학생이 아닌 경우 발생합니다.

        Returns:
            EventParticipationStatus
        """
        if user.type != UserType.student:
            raise ValueError("학생만 방명록에 기록할 수 있습니다.")
        return self._to_status(user, await self.get_participation(user))

    async def record_participation(self, user: User, actor: User, memo: str | None = None) -> EventParticipationStatus:
        """
        학생의 참여를 방명록에 기록합니다. 한 학생은 이벤트마다 한 번만 기록할 수 있습니다.

        Args:
            user: 참여한 학생
            actor: 기록하는 담당자
            memo: 기록에 남길 메모 (선택)

        Raises:
            ServiceError.Conflict: 이미 방명록에 기록된 학생일 경우 발생합니다.

        Returns:
            EventParticipationStatus
        """
        async with self.session as session:
            if await self.get_participation(user) is not None:
                raise Conflict("이미 방명록에 기록된 학생입니다.")

            row = EventParticipations(event_id=self.id, user_id=user.id, actor_id=actor.id, memo=memo)
            session.add(row)
            try:
                await session.flush()
            except IntegrityError:
                # 두 담당자가 동시에 같은 학생을 기록하면 위의 조회를 둘 다 통과할 수 있다.
                # 복합 기본 키가 두 번째 INSERT를 막으므로 같은 충돌로 돌려준다.
                raise Conflict("이미 방명록에 기록된 학생입니다.")

        self.logs.service_event.info(
            f"방명록 기록 - 이벤트 {self.id}({self.name}) 학생 {user.id}({user.name}) By. {actor.id}({actor.name})"
        )
        return self._to_status(user, row)
