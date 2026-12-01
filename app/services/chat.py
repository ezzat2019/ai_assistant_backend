from datetime import datetime, timezone

from fastapi_babel import _

from app.schemas.message import GenerateMessageResponse


class ChatService:
    def generate_message(self, message: str) -> str:
        return _("Generated message for: %(message)s") % {"message": message}

    def generate_message_with_timestamp_and_time_ago(
        self,
        message: str,
    ) -> GenerateMessageResponse:
        created_at = datetime.now(timezone.utc)
        time_ago = get_time_ago(created_at)
        timestamp = created_at.isoformat()

        return GenerateMessageResponse(
            message=_("Generated message for: %(message)s") % {"message": message},
            timestamp=timestamp,
            time_ago=time_ago,
        )


def get_time_ago(previous_time: datetime) -> str:
    now = datetime.now(timezone.utc)
    difference = now - previous_time
    seconds = int(difference.total_seconds())

    if seconds < 60:
        return _("%(n)s seconds ago") % {"n": seconds}

    minutes = seconds // 60
    if minutes < 60:
        return _("%(n)s minutes ago") % {"n": minutes}

    hours = minutes // 60
    if hours < 24:
        return _("%(n)s hours ago") % {"n": hours}

    days = hours // 24
    return _("%(n)s days ago") % {"n": days}
