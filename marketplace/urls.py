from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, ServiceViewSet, ProposalViewSet, OrderViewSet

router = DefaultRouter()
router.register('categories', CategoryViewSet, basename='category')
router.register('services', ServiceViewSet, basename='service')
router.register('proposals', ProposalViewSet, basename='proposal')
router.register('orders', OrderViewSet, basename='order')

urlpatterns = router.urls