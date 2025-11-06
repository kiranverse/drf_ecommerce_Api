from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from api.serializers import ProductSerializer,OrderSerializer,ProductInfoSerializer,OrderCreateSerializer,UserSerializer
from api.models import Product,Order
from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.contrib.auth.models import User
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated,IsAdminUser,AllowAny
from rest_framework.views import APIView
from api.filters import ProductFilter, InStockFilterBackend,OrderFilter
from rest_framework import filters,viewsets
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.pagination import PageNumberPagination,LimitOffsetPagination
from rest_framework.decorators import action
from django.contrib.auth import get_user_model
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from rest_framework.throttling import ScopedRateThrottle
from api.tasks import send_order_confrimation_email


User = get_user_model()




# Create your views here.

class ProductListCreateAPIView(generics.ListCreateAPIView):
    throttle_scope='products'
    throttle_classes = [ScopedRateThrottle]
    queryset = Product.objects.order_by('pk')
    serializer_class = ProductSerializer
    filterset_class = ProductFilter
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
        InStockFilterBackend,
        ]
    search_fields = ('name','description')
    ordering_fields = ('price','name', 'stock')
    pagination_class = LimitOffsetPagination
    # pagination_class.page_size = 2
    # pagination_class.page_query_param='pagenum'
    # pagination_class.page_size_query_param='size'
    # pagination_class.max_page_size=6
    
    def get_permissions(self):
        self.permission_classes = [AllowAny]
        if self.request.method == 'POST':
            self.permission_classes = [IsAdminUser]
        return super().get_permissions()
    
class ProductDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """THI IS"""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    lookup_url_kwarg = 'product_id'
    
    @method_decorator(cache_page(60 * 15,key_prefix='product_list'))
    def list(self,request,*args,**kwargs):
        return super().list(request,*args,**kwargs)
    
    def get_queryset(self):
        import time
        time.sleep(2)
        return super().get_queryset()
    
    def get_permissions(self):
        self.permission_classes = [AllowAny]
        if self.request.method in ['PUT','PATCH','DELETE']:
            self.permission_classes = [IsAdminUser]
        return super().get_permissions()

class OrderViewSet(viewsets.ModelViewSet):
    throttle_scope='orders'
    throttle_classes = [ScopedRateThrottle]
    queryset = Order.objects.prefetch_related('items', 'items__product').all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    filterset_class = OrderFilter
    filter_backends = [DjangoFilterBackend]
    
    @method_decorator(cache_page(60 * 15,key_prefix='order_list'))
    @method_decorator(vary_on_headers("Authorization"))
    def list(self,request,*args,**kwargs):
        return super().list(request,*args,**kwargs)
    
    def perform_create(self, serializer):
        order = serializer.save(user=self.request.user)
        send_order_confrimation_email.delay(order.order_id, self.request.user.email)
    
    def get_serializer_class(self):
        if self.action=='create' or self.action=='update':
            return OrderCreateSerializer
        return super().get_serializer_class()
    
    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_staff:
            qs=qs.filter(user=self.request.user)
        return qs

    
class ProductInfoAPIView(APIView):
    def get(self, request):
        products = Product.objects.all()
        serializer = ProductInfoSerializer({
            'Products': products,
            'count': len(products),
            'max_price': products.aggregate(max_price=Max('price'))['max_price']
            
        })
        return Response(
            serializer.data
        )
    

# User

class UserListView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class=UserSerializer
    pagination_class=None