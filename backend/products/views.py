from rest_framework import serializers, viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from django_filters import rest_framework as filters
from .models import Product, ProductImage


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'is_primary']

    def validate_image(self, image):
        if image.size > 5 * 1024 * 1024:
            raise serializers.ValidationError('Images must be 5 MB or smaller.')
        return image


class ProductSerializer(serializers.ModelSerializer):
    seller_name = serializers.SerializerMethodField()
    category_name = serializers.CharField(source='category.name', read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'title', 'description', 'price', 'condition', 'quantity', 'is_available', 'location', 'category', 'category_name', 'seller', 'seller_name', 'images', 'created_at', 'updated_at']
        read_only_fields = ['seller']

    def get_seller_name(self, obj) -> str:
        return obj.seller.get_full_name().strip() or obj.seller.username

    def validate(self, attrs):
        quantity = attrs.get('quantity', getattr(self.instance, 'quantity', 1))
        is_available = attrs.get('is_available', getattr(self.instance, 'is_available', True))
        if quantity == 0 and (self.instance is None or is_available):
            raise serializers.ValidationError({'quantity': 'Available listings must have at least one item in stock.'})
        return attrs

    def create(self, validated_data):
        validated_data['seller'] = self.context['request'].user
        return super().create(validated_data)


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.seller == request.user or request.user.is_staff


class ProductFilter(filters.FilterSet):
    class Meta:
        model = Product
        fields = {
            'category': ['exact'],
            'condition': ['exact'],
            'is_available': ['exact'],
            'price': ['gte', 'lte'],
        }


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsOwnerOrReadOnly]
    filterset_class = ProductFilter
    search_fields = ['title', 'description', 'location']
    ordering_fields = ['created_at', 'price']

    def get_queryset(self):
        products = Product.objects.select_related('seller', 'category').prefetch_related('images')
        if self.action == 'list':
            return products.filter(is_available=True)
        return products

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def mine(self, request):
        products = Product.objects.filter(seller=request.user).select_related('category').prefetch_related('images')
        page = self.paginate_queryset(products)
        serializer = self.get_serializer(page if page is not None else products, many=True)
        return self.get_paginated_response(serializer.data) if page is not None else Response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        parser_classes=[MultiPartParser, FormParser],
        url_path='images',
    )
    def images(self, request, pk=None):
        product = self.get_object()
        serializer = ProductImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        image = serializer.save(product=product)
        return Response(
            ProductImageSerializer(image, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )
