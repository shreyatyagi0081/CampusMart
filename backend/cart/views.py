from rest_framework import serializers, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_field
from decimal import Decimal
from .models import Cart, CartItem
from products.models import Product


class CartItemSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    product_quantity = serializers.IntegerField(source='product.quantity', read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_title', 'product_price', 'product_quantity', 'quantity']

    def validate(self, attrs):
        product = attrs.get('product')
        if product and not product.is_available:
            raise serializers.ValidationError('This product is unavailable.')
        return attrs


class CartAddSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.IntegerField(min_value=1, default=1)

    def validate_product(self, product):
        if not product.is_available:
            raise serializers.ValidationError('This product is unavailable.')
        if product.seller_id == self.context['request'].user.id:
            raise serializers.ValidationError('You cannot add your own listing to the cart.')
        return product

    def validate(self, attrs):
        if attrs['quantity'] > attrs['product'].quantity:
            raise serializers.ValidationError({'quantity': 'Requested quantity exceeds available stock.'})
        return attrs


class CartQuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id', 'items', 'total', 'updated_at']

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_total(self, obj) -> Decimal:
        return sum((item.product.price * item.quantity for item in obj.items.all()), Decimal('0.00'))


class CartViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CartSerializer

    def list(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return Response(CartSerializer(cart).data)

    @action(detail=False, methods=['post'])
    @extend_schema(request=CartAddSerializer, responses=CartSerializer)
    def add(self, request):
        input_serializer = CartAddSerializer(data=request.data, context={'request': request})
        input_serializer.is_valid(raise_exception=True)
        product = input_serializer.validated_data['product']
        cart, _ = Cart.objects.get_or_create(user=request.user)
        quantity = input_serializer.validated_data['quantity']
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity},
        )
        if not created:
            if item.quantity + quantity > product.quantity:
                raise serializers.ValidationError({'quantity': 'Requested quantity exceeds available stock.'})
            item.quantity += quantity
            item.save()
        return Response(CartSerializer(cart).data)

    @action(detail=False, methods=['patch', 'delete'], url_path=r'item/(?P<item_id>[0-9]+)')
    @extend_schema(
        parameters=[OpenApiParameter('item_id', OpenApiTypes.INT, OpenApiParameter.PATH)],
        request=CartQuantitySerializer,
        responses=CartSerializer,
    )
    def item(self, request, item_id: int):
        cart = Cart.objects.get(user=request.user)
        item = CartItem.objects.filter(cart=cart, id=item_id).first()
        if not item:
            return Response({'detail': 'Cart item not found.'}, status=404)
        if request.method == 'DELETE':
            item.delete()
        else:
            input_serializer = CartQuantitySerializer(data=request.data)
            input_serializer.is_valid(raise_exception=True)
            quantity = input_serializer.validated_data['quantity']
            if not item.product.is_available or quantity > item.product.quantity:
                raise serializers.ValidationError({'quantity': 'Requested quantity exceeds available stock.'})
            item.quantity = quantity
            item.save()
        return Response(CartSerializer(cart).data)
