"""v1.20.0 (퀘스트 기능 제거)

Revision ID: f88e04304723
Revises: 8176ed6f3a07
Create Date: 2026-12-02 22:54:42.409714

"""

from collections.abc import Sequence
from enum import IntFlag
from logging import getLogger

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f88e04304723"
down_revision: str | Sequence[str] | None = "8176ed6f3a07"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

log = getLogger("alembic.runtime.migration")


# feat/remove-quest
# 마이그레이션 시점의 권한 비트를 고정하기 위해 app.schemas를 import하지 않고 필요한 값만 복사해 둔다.
class UserPermission(IntFlag):
    CREATE_QUEST = 2**3
    MANAGE_QUEST = 2**4
    JOIN_QUEST = 2**12
    VIEW_QUEST = 2**16


QUEST_PERMISSIONS = (
    UserPermission.CREATE_QUEST | UserPermission.MANAGE_QUEST | UserPermission.JOIN_QUEST | UserPermission.VIEW_QUEST
)
"""제거되는 퀘스트 권한 비트 전체"""

users = sa.table(
    "users",
    sa.column("id", sa.Integer),
    sa.column("permissions", sa.Integer),
)


def _revoke_quest_permissions():
    """
    모든 유저의 권한 값에서 퀘스트 권한 비트를 끈다.
    비트를 남겨 두면 나중에 같은 비트 번호를 다른 권한에 쓸 때 의도하지 않은 권한이 생기므로 함께 정리한다.
    """
    conn = op.get_bind()
    mask = int(QUEST_PERMISSIONS)
    rows = conn.execute(sa.select(users.c.id, users.c.permissions).where(users.c.permissions.op("&")(mask) != 0)).all()
    for user_id, permissions in rows:
        conn.execute(users.update().where(users.c.id == user_id).values(permissions=permissions & ~mask))
    log.info(f"Quest permission migration - revoked from {len(rows)} users")


def upgrade() -> None:
    """Upgrade schema."""

    # feat/remove-quest
    log.info("Proceeding with the quest removal migration")
    # MySQL의 DROP TABLE은 자동 커밋되므로, 다시 실행해도 안전한 권한 정리를 먼저 한다.
    # (테이블 삭제 중 실패해도 재실행 시 권한 정리부터 다시 진행됨)
    _revoke_quest_permissions()
    # 외래 키로 quests를 참조하므로 questcompletion을 먼저 지운다. (인덱스는 테이블과 함께 지워짐)
    op.drop_table("questcompletion")
    op.drop_table("quests")
    log.info("Quest removal migration completed")


def downgrade() -> None:
    """Downgrade schema."""

    # feat/remove-quest
    # 지운 데이터와 유저별 퀘스트 권한은 되돌릴 수 없으므로 빈 테이블만 다시 만든다. (필요하면 백업으로 복구)
    log.info("Proceeding with the quest removal migration (recreate empty tables)")
    op.create_table(
        "quests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("reward", sa.Integer(), nullable=False),
        sa.Column("end_date", sa.DateTime(), nullable=False),
        sa.Column("max_repeat", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_quests_id"), "quests", ["id"], unique=False)
    op.create_index(op.f("ix_quests_end_date"), "quests", ["end_date"], unique=False)
    op.create_index(op.f("ix_quests_author_id"), "quests", ["author_id"], unique=False)
    op.create_table(
        "questcompletion",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("quest_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["quest_id"], ["quests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_questcompletion_user_id_quest_id", "questcompletion", ["user_id", "quest_id"], unique=False)
    op.create_index(op.f("ix_questcompletion_user_id"), "questcompletion", ["user_id"], unique=False)
    op.create_index(op.f("ix_questcompletion_quest_id"), "questcompletion", ["quest_id"], unique=False)
    op.create_index(op.f("ix_questcompletion_id"), "questcompletion", ["id"], unique=False)
    log.info("Quest removal migration completed")
