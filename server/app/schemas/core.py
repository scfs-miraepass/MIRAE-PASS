from datetime import datetime

from sqlalchemy import DateTime, Dialect
from sqlalchemy.types import TypeDecorator

from app.core.timezone import TIMEZONE


class ClassProperty:
    def __init__(self, method):
        self.method = method

    def __get__(self, instance, owner):
        return self.method(owner)


class SchemaCore:
    instance = None

    timezone = TIMEZONE

    def __new__(cls, *args, **kwargs):
        if cls.instance is None:
            cls.instance = super().__new__(cls)
        return cls.instance

    @classmethod
    def now(cls) -> datetime:
        """
        서비스 시간대(KST)를 기준으로 한 현재 시각(timezone-aware)을 반환합니다.

        DB에 저장된 naive datetime(`sync_timezone`으로 시간대를 붙인 값)과 비교할 때는
        반드시 이 함수를 사용해야 합니다. 백엔드 프로세스의 로컬 시간대는 실행 환경마다
        다를 수 있어, `datetime.now()`와 직접 비교하면 시차만큼 어긋납니다.
        """
        return datetime.now(cls.timezone)

    @classmethod
    def sync_timezone(cls, _: datetime):
        """
        datetime을 서비스 시간대(KST)의 timezone-aware 값으로 맞춥니다.

        DB에서 읽은 값을 비교 · 응답할 때와, 요청으로 받은 값을 DB에 저장하기 전에 사용합니다.
        DB의 `DATETIME`에는 시간대가 저장되지 않아 시각만 남으므로, 저장 전에 KST로 바꾸지 않으면
        다른 시간대로 보낸 값이 그 시차만큼 어긋나게 저장됩니다.
        """
        if _.tzinfo is None:
            # DB에서 읽은 값이나 시간대 없이 받은 값은 KST 시각으로 간주합니다.
            return _.replace(tzinfo=cls.timezone)
        elif _.utcoffset() != cls.timezone.utcoffset(_.replace(tzinfo=None)):
            # 시간대가 있지만 KST가 아닌 경우 (예: 클라이언트가 UTC로 보낸 값)
            return _.astimezone(tz=cls.timezone)
        return _

    @classmethod
    def remaining_seconds(cls, target: datetime) -> int:
        """
        현재 시각부터 `target`까지 남은 시간을 초 단위로 계산합니다.

        `target`이 이미 지난 시각이면 0을 반환합니다. (클라이언트에 음수 남은시간이
        노출되는 것을 막기 위해 항상 이 함수로 클램핑해서 사용해야 합니다)
        """
        remaining = int((cls.sync_timezone(target) - cls.now()).total_seconds())
        return max(0, remaining)


class KSTDateTime(TypeDecorator[datetime]):
    """
    값을 항상 KST 기준으로 저장하고, 읽을 때 KST 시간대를 붙여 돌려주는 DATETIME 컬럼 타입.

    MySQL `DATETIME`에는 시간대가 저장되지 않아 시각만 남습니다. 이 타입을 쓰면
    - 저장(INSERT · UPDATE · WHERE 비교) 시: 다른 시간대의 값(예: UTC)은 KST로 바꾸고, 시간대 없는 값은 KST로 간주합니다.
    - 조회 시: KST timezone-aware 값이 되어, 응답에 항상 `+09:00`이 붙고 `SchemaCore.now()`와 바로 비교할 수 있습니다.

    DB에 만들어지는 컬럼은 `DateTime`과 같습니다. (마이그레이션에는 `sa.DateTime`으로 렌더링됩니다. `alembic/env.py` 참고)
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | str | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        return SchemaCore.sync_timezone(value).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return SchemaCore.sync_timezone(value)
