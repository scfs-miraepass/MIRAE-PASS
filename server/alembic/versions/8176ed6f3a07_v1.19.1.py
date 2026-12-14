"""v1.19.1 (DB 시각을 KST 기준으로 통일)

Revision ID: 8176ed6f3a07
Revises: 0c9493ae7c8c
Create Date: 2026-12-02 14:52:52.526873

"""

from collections.abc import Sequence
from datetime import datetime
from logging import getLogger
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "8176ed6f3a07"
down_revision: str | Sequence[str] | None = "0c9493ae7c8c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

log = getLogger("alembic.runtime.migration")


# fix/unify-timezone (#13)
# 마이그레이션 시점의 값을 고정하기 위해 app 코드를 import하지 않고 필요한 값만 복사해 둔다.
TARGET_TIMEZONE = ZoneInfo("Asia/Seoul")
"""새 서버가 DB 시각을 해석하는 시간대 (app/core/timezone.py의 TIMEZONE)"""

FALLBACK_TIMEZONE = ZoneInfo("UTC")
"""이전 서버가 DB 시간대를 해석하지 못했을 때 쓰던 시간대 (이전 SchemaCore.timezone 기본값)"""

DATETIME_COLUMNS: dict[str, tuple[str, ...]] = {
    "karaoke": ("start_time", "end_time"),
    "karaoke_bid": ("created_at",),
    "karaoke_member": ("accepted_at",),
    "pointhistory": ("created_at",),
    "postpolls": ("closes_at", "created_at"),
    "postpollvotes": ("created_at",),
    "posts": ("created_at", "updated_at"),
    "questcompletion": ("completed_at",),
    "quests": ("end_date", "created_at"),
    "stamps": ("created_at",),
    "sticker_history": ("created_at",),
    "sticker_reset": ("reset_at",),
}
"""시각을 담는 모든 DATETIME 컬럼 (테이블: 컬럼)"""


def _legacy_timezone(conn) -> ZoneInfo:
    """
    이전 서버가 DB 시각을 해석하던 시간대를 이전 서버와 같은 방법으로 구한다.

    이전 서버는 시작할 때 DB의 `@@time_zone`(SYSTEM이면 `@@system_time_zone`)을 ZoneInfo로 읽어
    저장 · 비교 · 응답의 기준으로 썼고, 읽지 못하면 UTC를 썼다. (예: system_time_zone이 "KST"이면 UTC)
    서버가 만든 시각과 요청으로 받은 시각 모두 이 시간대의 시각으로 해석되었으므로, 같은 시간대로 보고 바꾼다.
    """
    tz_name = conn.execute(sa.text("SELECT @@GLOBAL.time_zone")).scalar()
    if tz_name.lower() == "system":
        tz_name = conn.execute(sa.text("SELECT @@GLOBAL.system_time_zone")).scalar()

    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError, ValueError:
        return FALLBACK_TIMEZONE


def _fixed_offset_seconds(tz: ZoneInfo) -> int:
    """
    시간대의 UTC 오프셋(초)을 반환한다.

    서머타임처럼 시기에 따라 오프셋이 바뀌는 시간대는 행마다 다른 값을 더해야 하므로 지원하지 않는다.
    이 경우 데이터를 바꾸지 않고 실패시켜, 사람이 직접 확인하게 한다.
    """
    year = datetime.now(tz).year
    winter = datetime(year, 1, 1, tzinfo=tz).utcoffset()
    summer = datetime(year, 7, 1, tzinfo=tz).utcoffset()
    if winter is None or winter != summer:
        raise RuntimeError(
            f"DB 시간대({tz})는 시기에 따라 UTC 오프셋이 바뀌어 자동으로 변환할 수 없습니다. "
            "DB 백업 후 기존 시각을 KST로 직접 변환해야 합니다."
        )
    return int(winter.total_seconds())


def _shift_datetimes(*, reverse: bool):
    """
    모든 DATETIME 컬럼의 값을 이전 서버의 시간대 기준 시각에서 KST 기준 시각으로 바꾼다. (reverse=True면 반대로)

    DB 시간대가 이미 KST와 같은 오프셋이면(처음 구성하는 DB 포함) 아무것도 바꾸지 않는다.
    """
    conn = op.get_bind()
    legacy = _legacy_timezone(conn)
    delta = int(datetime.now(TARGET_TIMEZONE).utcoffset().total_seconds()) - _fixed_offset_seconds(legacy)
    if reverse:
        delta = -delta

    log.info(f"Timezone migration - legacy timezone: {legacy}, shift: {delta:+d} seconds")
    if delta == 0:
        log.info("Timezone migration - already KST, skipped")
        return

    for table, columns in DATETIME_COLUMNS.items():
        # posts.updated_at처럼 수정 시각이 함께 바뀌는 컬럼이 있어, 한 테이블의 컬럼은 한 번의 UPDATE로 함께 바꾼다.
        # NULL은 INTERVAL을 더해도 NULL이므로 그대로 남는다.
        assignments = ", ".join(f"`{column}` = `{column}` + INTERVAL {delta} SECOND" for column in columns)
        result = conn.execute(sa.text(f"UPDATE `{table}` SET {assignments}"))
        log.info(f"Timezone migration - {table}: {result.rowcount} rows")


def upgrade() -> None:
    """Upgrade schema."""

    # fix/unify-timezone (#13)
    log.info("Proceeding with the datetime timezone migration (-> KST)")
    _shift_datetimes(reverse=False)
    log.info("Datetime timezone migration completed")


def downgrade() -> None:
    """Downgrade schema."""

    # fix/unify-timezone (#13)
    log.info("Proceeding with the datetime timezone migration (KST ->)")
    _shift_datetimes(reverse=True)
    log.info("Datetime timezone migration completed")
