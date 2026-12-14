from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import serializers
from drf_spectacular.utils import extend_schema
from products.models import Product
from orders.models import Order
from messaging.models import Conversation
from reviews.models import Review


class DashboardSerializer(serializers.Serializer):
    listed_products = serializers.IntegerField()
    purchases = serializers.IntegerField()
    sales = serializers.IntegerField()
    pending_orders = serializers.IntegerField()
    pending_sales = serializers.IntegerField()
    conversations = serializers.IntegerField()
    reviews_received = serializers.IntegerField()


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=DashboardSerializer)
    def get(self, request):
        return Response({
            'listed_products': Product.objects.filter(seller=request.user).count(),
            'purchases': Order.objects.filter(buyer=request.user).count(),
            'sales': Order.objects.filter(items__product__seller=request.user).distinct().count(),
            'pending_orders': Order.objects.filter(buyer=request.user, status='pending').count(),
            'pending_sales': Order.objects.filter(items__product__seller=request.user, status='pending').distinct().count(),
            'conversations': Conversation.objects.filter(participants=request.user).count(),
            'reviews_received': Review.objects.filter(seller=request.user).count(),
        })
