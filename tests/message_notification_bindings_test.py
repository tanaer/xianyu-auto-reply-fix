import os
from pathlib import Path
import sys

import pytest


# 使用临时数据库路径导入模块，避免测试时污染项目默认数据目录。
os.environ.setdefault("DB_PATH", str(Path("/tmp") / "xianyu_test_bootstrap.db"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db_manager import DBManager, normalize_message_notification_channel_ids


@pytest.fixture
def temp_db(tmp_path):
    db = DBManager(str(tmp_path / "message_notifications.db"))
    try:
        yield db
    finally:
        db.close()


def create_user_cookie_and_channels(db: DBManager):
    assert db.create_user("tester", "tester@example.com", "secret123")
    user = db.get_user_by_username("tester")
    assert user is not None
    user_id = user["id"]

    assert db.save_cookie("cookie-1", "cookie-value", user_id=user_id)

    channel_a = db.create_notification_channel("渠道A", "telegram", '{"chat_id":"1"}', user_id=user_id)
    channel_b = db.create_notification_channel("渠道B", "webhook", '{"url":"https://example.com/a"}', user_id=user_id)
    channel_c = db.create_notification_channel("渠道C", "email", '{"smtp_host":"smtp.example.com"}', user_id=user_id)
    return user_id, [channel_a, channel_b, channel_c]


def test_normalize_message_notification_channel_ids_merges_and_deduplicates():
    assert normalize_message_notification_channel_ids(channel_ids=[2, 3, 2, 4], channel_id=3) == [3, 2, 4]


def test_replace_account_notifications_replaces_bound_channels(temp_db: DBManager):
    _, channel_ids = create_user_cookie_and_channels(temp_db)

    assert temp_db.replace_account_notifications("cookie-1", channel_ids[:2], enabled=True)

    first_bindings = temp_db.get_account_notifications("cookie-1")
    assert [item["channel_id"] for item in first_bindings] == channel_ids[:2]
    assert all(item["enabled"] is True for item in first_bindings)

    assert temp_db.replace_account_notifications("cookie-1", [channel_ids[2]], enabled=False)

    replaced_bindings = temp_db.get_account_notifications("cookie-1")
    assert [item["channel_id"] for item in replaced_bindings] == [channel_ids[2]]
    assert [item["enabled"] for item in replaced_bindings] == [False]
