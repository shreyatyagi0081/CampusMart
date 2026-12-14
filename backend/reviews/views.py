from rest_framework import serializers, viewsets, permissions
from rest_framework.exceptions import ValidationError
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.CharField(source='reviewer.username', read_only=True)
    class Meta:
        model = Review
        fields = ['id', 'order', 'reviewer', 'reviewer_name', 'seller', 'rating', 'comment', 'created_at']
        read_only_fields = ['reviewer', 'seller']

    def validate(self, attrs):
        order = attrs.get('order', getattr(self.instance, 'order', None))
        if order is None:
            raise ValidationError({'order': 'An order is required.'})
        if order.buyer != self.context['request'].user:
            raise ValidationError('Only the buyer can review this transaction.')
        if order.status != 'completed':
            raise ValidationError('Reviews require a completed order.')
        if not order.items.exists():
            raise ValidationError('The order has no reviewable items.')
        if hasattr(order, 'review') and (self.instance is None or self.instance.order_id != order.id):
            raise ValidationError('This order has already been reviewed.')
        return attrs

    def create(self, validated_data):
        order = validated_data['order']
        seller = order.items.first().product.seller
        return Review.objects.create(reviewer=self.context['request'].user, seller=seller, **validated_data)


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.select_related('reviewer', 'seller', 'order')
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    http_method_names = ['get', 'post', 'head', 'options']
