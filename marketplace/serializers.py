from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Category, Service, Proposal, Order

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class ServiceSerializer(serializers.ModelSerializer):
    client = serializers.StringRelatedField(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True, default='')
    proposals_count = serializers.IntegerField(source='proposals.count', read_only=True)
    my_proposal = serializers.SerializerMethodField()
    order_id = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = ['id', 'client', 'category', 'category_name', 'title',
                  'description', 'budget', 'status', 'created_at',
                  'proposals_count', 'my_proposal', 'order_id']
        read_only_fields = ['status', 'created_at']

    def get_my_proposal(self, obj):
        """Ijrochi shu e'longa taklif yuborgan bo'lsa, uni qaytaradi."""
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        if getattr(request.user, 'role', None) != 'freelancer':
            return None
        p = obj.proposals.filter(freelancer=request.user).first()
        if not p:
            return None
        return {'id': p.id, 'status': p.status, 'price': str(p.price)}

    def get_order_id(self, obj):
        order = getattr(obj, 'order', None)
        return order.id if order else None


class ProposalSerializer(serializers.ModelSerializer):
    freelancer = serializers.StringRelatedField(read_only=True)
    service_title = serializers.CharField(source='service.title', read_only=True)
    service_budget = serializers.DecimalField(
        source='service.budget', max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Proposal
        fields = ['id', 'service', 'service_title', 'service_budget',
                  'freelancer', 'price', 'message', 'status', 'created_at']
        read_only_fields = ['status', 'created_at']

    def validate_service(self, service):
        if service.status != 'open':
            raise serializers.ValidationError("Bu e'lon endi taklif qabul qilmaydi.")
        user = self.context['request'].user
        if Proposal.objects.filter(service=service, freelancer=user).exists():
            raise serializers.ValidationError("Siz bu e'longa allaqachon taklif yuborgansiz.")
        return service


class OrderSerializer(serializers.ModelSerializer):
    client = serializers.StringRelatedField(read_only=True)
    freelancer = serializers.StringRelatedField(read_only=True)
    service_title = serializers.CharField(source='service.title', read_only=True)
    service_description = serializers.CharField(source='service.description', read_only=True)
    category_name = serializers.CharField(
        source='service.category.name', read_only=True, default='')
    price = serializers.DecimalField(
        source='proposal.price', max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'service', 'service_title', 'service_description',
                  'category_name', 'proposal', 'price', 'client', 'freelancer',
                  'status', 'revision_note', 'created_at', 'updated_at']
        read_only_fields = fields


class AdminUserSerializer(serializers.ModelSerializer):
    services_count = serializers.SerializerMethodField()
    proposals_count = serializers.SerializerMethodField()
    orders_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'is_active', 'date_joined',
                  'services_count', 'proposals_count', 'orders_count']

    def get_services_count(self, obj):
        return obj.services.count()

    def get_proposals_count(self, obj):
        return obj.proposals.count()

    def get_orders_count(self, obj):
        return obj.client_orders.count() if obj.role == 'client' else obj.freelancer_orders.count()
