from rest_framework import serializers, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    class Meta:
        model = Message
        fields = ['id', 'sender', 'sender_name', 'content', 'created_at']
        read_only_fields = ['sender']


class ConversationSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    messages = MessageSerializer(many=True, read_only=True)
    participant_ids = serializers.PrimaryKeyRelatedField(source='participants', many=True, read_only=True)
    class Meta:
        model = Conversation
        fields = ['id', 'product', 'product_title', 'participant_ids', 'messages', 'created_at', 'updated_at']

    def validate_product(self, product):
        user = self.context['request'].user
        if product.seller_id == user.id:
            raise serializers.ValidationError('You cannot start a conversation with yourself.')
        return product


class SendMessageSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=5000, trim_whitespace=True)


class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False) or not self.request.user.is_authenticated:
            return Conversation.objects.none()
        return Conversation.objects.filter(participants=self.request.user).prefetch_related('messages', 'participants')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data['product']
        existing = self.get_queryset().filter(product=product, participants=product.seller).first()
        if existing:
            return Response(self.get_serializer(existing).data)
        conversation = serializer.save()
        conversation.participants.add(request.user, product.seller)
        return Response(self.get_serializer(conversation).data, status=201)

    def retrieve(self, request, *args, **kwargs):
        obj = self.get_object()
        if not obj.participants.filter(id=request.user.id).exists():
            raise PermissionDenied()
        return super().retrieve(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        conversation = self.get_object()
        if not conversation.participants.filter(id=request.user.id).exists():
            raise PermissionDenied()
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        Message.objects.create(conversation=conversation, sender=request.user, **serializer.validated_data)
        conversation.save()
        conversation.refresh_from_db()
        return Response(ConversationSerializer(conversation).data)
