from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from fastapi_babel import _

from app.api.deps.current_user import get_current_user
from app.api.deps.database import get_db
from app.models.conversations import Conversations
from app.models.users import Users
from app.core.pagination import PaginatedResponse, PaginationParams, get_pagination, paginate
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.conversation import ConversationDetailsResponse, ConversationResponse
from app.schemas.message import GenerateMessageResponse
from app.services.chat import ChatService


router = APIRouter(dependencies=[Depends(get_current_user)])


def get_chat_service() -> ChatService:
    return ChatService()


@router.post("/", response_model=ChatResponse)
def chat(request: ChatRequest):
    reply = _("Received your message: %(message)s") % {
        "message": request.message
    }
    return ChatResponse(
        reply=reply,
        conversation_id=request.conversation_id,
        model="gpt-3.5-turbo"
    )


@router.post("/generate-message-with-timestamp-and-time-ago")
def generate_message_with_timestamp_and_time_ago(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> GenerateMessageResponse:
    return service.generate_message_with_timestamp_and_time_ago(request.message)


@router.get("/conversations", response_model=PaginatedResponse[ConversationResponse])
def get_all_conversations(
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
    pagination: PaginationParams = Depends(get_pagination),
):
    stmt = (
        select(Conversations)
        .where(Conversations.user_id == current_user.id)
        .order_by(Conversations.created_at.desc(), Conversations.id.desc())
    )
    return paginate(db, stmt, pagination)


@router.get(
    "/conversations_details/{conversation_id}",
    response_model=ConversationDetailsResponse | None,
)
def get_conversation_details_by_id(
    conversation_id: int,
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = db.scalars(
        select(Conversations)
        .where(
            Conversations.id == conversation_id,
            Conversations.user_id == current_user.id,
        )
        .options(joinedload(Conversations.user))
    ).first()

    if conversation is None:
        return None

    return ConversationDetailsResponse(
        id=conversation.id,
        user_id=conversation.user_id,
        title=conversation.title,
        created_at=conversation.created_at,
        settings=conversation.settings,
        email=conversation.user.email,
        name=conversation.user.name,
    )
