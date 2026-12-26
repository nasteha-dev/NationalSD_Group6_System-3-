from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from accounts.rbac import HasPerm
from audit.utils import log

from . import engine
from .models import ChatMessage, ChatSession

HISTORY_TURNS = 8


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["id", "role", "content", "data", "tools_used", "engine", "created_at"]


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatSession
        fields = ["id", "title", "created_at", "updated_at"]


class ChatSessionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin,
                         viewsets.GenericViewSet):
    serializer_class = SessionSerializer
    permission_classes = [HasPerm.of("chatbot.use")]
    pagination_class = None
    throttle_scope = "chatbot"  # used by ScopedRateThrottle on the ask action

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)[:30]

    def get_object(self):
        return ChatSession.objects.get(user=self.request.user, pk=self.kwargs["pk"])

    @action(detail=True, methods=["get"])
    def messages(self, request, pk=None):
        return Response(MessageSerializer(self.get_object().messages.all(), many=True).data)

    @action(detail=False, methods=["post"], throttle_classes=[ScopedRateThrottle])
    def ask(self, request):
        question = (request.data.get("message") or "").strip()
        if not question:
            return Response({"detail": "Please type a question."}, status=400)
        if len(question) > 1000:
            return Response({"detail": "Question is too long (max 1000 characters)."}, status=400)
        sid = request.data.get("session_id")
        session = ChatSession.objects.filter(user=request.user, pk=sid).first() if sid else None
        if session is None:
            session = ChatSession.objects.create(user=request.user, title=question[:80])
        history = []
        for m in list(session.messages.order_by("-created_at")[:HISTORY_TURNS])[::-1]:
            history.append({"role": m.role, "content": m.content})
        ChatMessage.objects.create(session=session, role="user", content=question)
        text, displays, used, engine_name, ctx = engine.answer(request.user, question, history, session.context or {})
        msg = ChatMessage.objects.create(session=session, role="assistant", content=text,
                                         data={"displays": displays}, tools_used=used, engine=engine_name)
        session.context = ctx
        session.save(update_fields=["context", "updated_at"])
        log("CHAT_QUERY", f"AI assistant question: {question[:120]}", request=request, entity_type="ChatSession",
            entity_id=str(session.pk), tools=[u["tool"] for u in used], engine=engine_name)
        return Response({"session_id": session.pk, "message": MessageSerializer(msg).data})

