from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.exceptions import ValidationError

from .models import Product, Category
from .serializers import ProductSerializer, CategorySerializer


class ProductListView(ListAPIView):
    queryset = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("variants", "images")
    )

    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    filter_backends = [SearchFilter, OrderingFilter]

    search_fields = ["name", "description"]

    ordering_fields = ["price", "created_at", "name"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()

        category_id = self.request.query_params.get("category")

        if category_id:
            if not category_id.isdecimal():
                raise ValidationError({
                    "category": "Category ID must be a number."
                })

            queryset = queryset.filter(
                category_id=int(category_id)
            )

        return queryset
class ProductDetailView(RetrieveAPIView):
    queryset = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("variants", "images")
    )

    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
class CategoryListView(ListAPIView):
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]