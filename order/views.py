from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import transaction
from .models import Product, Inventory, Order
from .serializers import ProductSerializer, InventorySerializer, OrderSerializer

# --- PRODUCT VIEWS ---
class ProductListCreateView(generics.ListCreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

class ProductRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

# --- INVENTORY VIEWS ---
class InventoryListCreateView(generics.ListCreateAPIView):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer

# --- ORDER VIEWS ---
class OrderListCreateView(generics.ListCreateAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

class OrderRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

# --- CUSTOM FULFILLMENT LOGIC ---
class OrderFulfillView(APIView):
    def post(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

        if order.status != 'PENDING':
            return Response({'error': 'Order already processed'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            for item in order.items.all():
                inventory = Inventory.objects.select_for_update().get(product=item.product)
                if inventory.quantity_available < item.quantity:
                    return Response({'error': f'Low stock for {item.product.name}'}, status=status.HTTP_400_BAD_REQUEST)
                
                inventory.quantity_available -= item.quantity
                inventory.save()

            order.status = 'ALLOCATED'
            order.save()
            
        return Response({'status': 'Stock deducted and order allocated.'})