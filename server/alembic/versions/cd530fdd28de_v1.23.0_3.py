"""v1.23.0 #3 (포인트 경매 테이블 추가, 경매 보기 · 입찰 · 관리 권한 부여)

Revision ID: cd530fdd28de
Revises: 3a7bb44b1e61
Create Date: 2026-12-27 14:34:06.375495

"""

from collections.abc import Sequence
from enum import IntFlag, StrEnum
from logging import getLogger

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "cd530fdd28de"
down_revision: str | Sequence[str] | None = "3a7bb44b1e61"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

log = getLogger("alembic.runtime.migration")


# feat/point-auction
# 마이그레이션 시점의 권한 비트를 고정하기 위해 app.schemas를 import하지 않고 필요한 값만 복사해 둔다.
class UserPermission(IntFlag):
    NONE = 0

    MANAGE_USER_BIT = 2**13
    """관리자 식별에 쓰는 비트 (관리자 전용 유저 타입이 없어 유저 관리 권한을 가진 계정을 관리자로 본다)"""

    VIEW_AUCTION = 2**28
    _JOIN_AUCTION = 2**29
    JOIN_AUCTION = _JOIN_AUCTION | VIEW_AUCTION
    MANAGE_AUCTION = 2**30


class UserType(StrEnum):
    student = "student"
    teacher = "teacher"
    service = "service"


users = sa.table(
    "users",
    sa.column("id", sa.Integer),
    sa.column("permissions", sa.Integer),
    sa.column("type", sa.String(length=20)),
)

# users.history_type은 MySQL ENUM이라 포인트 기록 종류가 늘어나면 컬럼 정의도 함께 바꿔야 한다.
OLD_HISTORY_TYPES = (
    "teacher",
    "cafe",
    "food",
    "etc",
    "grant",
    "quest",
    "stamp",
    "stamp_bonus",
    "karaoke_bid",
    "karaoke_cancel",
)
NEW_HISTORY_TYPES = (*OLD_HISTORY_TYPES, "auction_win")


def _update_permissions(
    conn,
    where,
    *,
    grant: UserPermission | None = None,
    revoke: UserPermission | None = None,
):
    rows = conn.execute(sa.select(users.c.id, users.c.permissions).where(where)).all()
    for user_id, permissions in rows:
        perm = UserPermission(permissions)
        if grant is not None:
            perm |= grant
        if revoke is not None:
            perm &= ~revoke
        conn.execute(users.update().where(users.c.id == user_id).values(permissions=perm.value))
    return len(rows)


def _migrate_auction_permissions(*, grant: bool):
    """
    포인트 경매 권한을 부여(grant=True)하거나 제거(grant=False)한다.

    - 학생 · 교사: 보기 + 입찰 (`JOIN_AUCTION`)
    - 관리자(`MANAGE_USER` 비트 보유): 보기 + 관리 (`MANAGE_AUCTION | VIEW_AUCTION`)

    2**28 ~ 2**30은 포인트 경매만 쓰는 비트이므로 제거할 때 세 비트를 모두 빼도 다른 권한에 영향이 없다.
    """
    conn = op.get_bind()
    member_where = users.c.type.in_([UserType.student.value, UserType.teacher.value])
    admin_where = users.c.permissions.op("&")(UserPermission.MANAGE_USER_BIT.value) != 0

    if grant:
        n_member = _update_permissions(conn, member_where, grant=UserPermission.JOIN_AUCTION)
        n_admin = _update_permissions(
            conn,
            admin_where,
            grant=UserPermission.MANAGE_AUCTION | UserPermission.VIEW_AUCTION,
        )
    else:
        revoke = UserPermission.JOIN_AUCTION | UserPermission.MANAGE_AUCTION
        n_member = _update_permissions(conn, member_where, revoke=revoke)
        n_admin = _update_permissions(conn, admin_where, revoke=revoke)
    log.info(f"Auction permission migration - student/teacher: {n_member} rows, admin: {n_admin} rows")


def upgrade() -> None:
    """Upgrade schema."""

    # feat/point-auction
    op.create_table(
        "auction",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("start_price", sa.Integer(), nullable=False),
        sa.Column("min_increment", sa.Integer(), nullable=False),
        sa.Column("winner_id", sa.Integer(), nullable=True),
        sa.Column("winning_amount", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["winner_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auction_status"), "auction", ["status"], unique=False)
    op.create_table(
        "auction_bid",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("auction_id", sa.Integer(), nullable=False),
        sa.Column("bidder_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["auction_id"], ["auction.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["bidder_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auction_bid_auction_id"), "auction_bid", ["auction_id"], unique=False)
    op.create_index(
        "ix_auction_bid_auction_id_amount",
        "auction_bid",
        ["auction_id", "amount"],
        unique=False,
    )
    op.create_index(op.f("ix_auction_bid_bidder_id"), "auction_bid", ["bidder_id"], unique=False)

    # 포인트 기록 종류에 낙찰(auction_win) 추가
    op.alter_column(
        "users",
        "history_type",
        existing_type=mysql.ENUM(*OLD_HISTORY_TYPES),
        type_=sa.Enum(*NEW_HISTORY_TYPES, name="pointhistorytype"),
        existing_nullable=True,
    )

    log.info("Proceeding with the Users auction permission migration")
    _migrate_auction_permissions(grant=True)
    log.info("Users auction permission migration completed")


def downgrade() -> None:
    """Downgrade schema."""

    # feat/point-auction
    log.info("Proceeding with the Users auction permission migration (revoke)")
    _migrate_auction_permissions(grant=False)
    log.info("Users auction permission migration completed")

    op.alter_column(
        "users",
        "history_type",
        existing_type=sa.Enum(*NEW_HISTORY_TYPES, name="pointhistorytype"),
        type_=mysql.ENUM(*OLD_HISTORY_TYPES),
        existing_nullable=True,
    )

    # MySQL은 FK 제약이 참조 중인 단일 컬럼 인덱스를 개별 DROP INDEX 하는 것을 허용하지 않으므로(에러 1553)
    # drop_table()로 인덱스/FK를 함께 정리한다.
    op.drop_table("auction_bid")
    op.drop_table("auction")
