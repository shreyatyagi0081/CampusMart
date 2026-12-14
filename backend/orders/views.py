from rest_framework import serializers, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db.models import Q
from django.db import transaction
from drf_spectacular.utils import extend_schema_field
from .models import Order, OrderItem
from cart.models import Cart
from products.models import Product


class OrderItemSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_title', 'quantity', 'price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    seller_ids = serializers.SerializerMethodField()
    review_id = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ['id', 'buyer', 'status', 'total', 'items', 'seller_ids', 'review_id', 'created_at', 'updated_at']
        read_only_fields = ['buyer', 'total', 'items', 'created_at', 'updated_at']

    @extend_schema_field(serializers.ListField(child=serializers.IntegerField()))
    def get_seller_ids(self, obj):
        return list(obj.items.values_list('product__seller_id', flat=True).distinct())

    @extend_schema_field(serializers.IntegerField(allow_null=True))
    def get_review_id(self, obj):
        return getattr(getattr(obj, 'review', None), 'id', None)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False) or not self.request.user.is_authenticated:
            return Order.objects.none()
        return Order.objects.filter(
            Q(buyer=self.request.user) | Q(items__product__seller=self.request.user)
        ).distinct().prefetch_related('items')

    @transaction.atomic
    def create(self, request):
        cart = Cart.objects.select_for_update().filter(user=request.user).first()
        if not cart:
            return Response({'detail': 'Cart is empty.'}, status=400)
        cart_items = list(cart.items.select_related('product', 'product__seller'))
        if not cart_items:
            return Response({'detail': 'Cart is empty.'}, status=400)
        products = {
            product.id: product
            for product in Product.objects.select_for_update().filter(
                id__in=[item.product_id for item in cart_items]
            ).select_related('seller')
        }
        unavailable = [
            products[item.product_id].title
            for item in cart_items
            if not products[item.product_id].is_available
            or item.quantity > products[item.product_id].quantity
        ]
        if unavailable:
            return Response({'detail': f'Unavailable product: {unavailable[0]}.'}, status=400)
        if any(products[item.product_id].seller_id == request.user.id for item in cart_items):
            return Response({'detail': 'You cannot purchase your own listing.'}, status=400)

        grouped_items = {}
        for item in cart_items:
            product = products[item.product_id]
            grouped_items.setdefault(product.seller_id, []).append(item)

        orders = []
        for seller_items in grouped_items.values():
            order = Order.objects.create(buyer=request.user)
            order_total = 0
            for cart_item in seller_items:
                product = products[cart_item.product_id]
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=cart_item.quantity,
                    price=product.price,
                )
                order_total += product.price * cart_item.quantity
                product.quantity -= cart_item.quantity
                product.is_available = product.quantity > 0
                product.save(update_fields=['quantity', 'is_available', 'updated_at'])
            order.total = order_total
            order.save(update_fields=['total', 'updated_at'])
            orders.append(order)
        cart.items.all().delete()
        return Response({'orders': OrderSerializer(orders, many=True).data}, status=201)

    def partial_update(self, request, *args, **kwargs):
        order = self.get_object()
        serializer = OrderSerializer(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data.get('status')
        if new_status is None:
            raise PermissionDenied('Only order status can be changed.')

        is_seller = order.items.filter(product__seller=request.user).exists()
        is_buyer = order.buyer_id == request.user.id
        allowed_transitions = {
            'pending': {'confirmed', 'cancelled'},
            'confirmed': {'completed', 'cancelled'},
            'completed': set(),
            'cancelled': set(),
        }
        if request.user.is_staff:
            pass
        elif is_seller:
            if new_status not in allowed_transitions[order.status]:
                raise PermissionDenied('This order status transition is not allowed.')
        elif is_buyer and order.status == 'pending' and new_status == 'cancelled':
            pass
        else:
            raise PermissionDenied('Only the buyer, seller, or an administrator can update this order.')
        serializer.save()
        if new_status == 'cancelled':
            for item in order.items.select_related('product'):
                item.product.quantity += item.quantity
                item.product.is_available = True
                item.product.save(update_fields=['quantity', 'is_available', 'updated_at'])
        return Response(serializer.data)
