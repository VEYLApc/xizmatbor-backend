from rest_framework import serializers
from .models import Category, Service, Proposal, Order


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class ServiceSerializer(serializers.ModelSerializer):
    client = serializers.StringRelatedField(read_only=True)
    proposals_count = serializers.IntegerField(source='proposals.count', read_only=True)

    class Meta:
        model = Service
        fields = ['id', 'client', 'category', 'title', 'description',
                  'budget', 'status', 'created_at', 'proposals_count']
        read_only_fields = ['status', 'created_at']


class ProposalSerializer(serializers.ModelSerializer):
    freelancer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Proposal
        fields = ['id', 'service', 'freelancer', 'price', 'message', 'status', 'created_at']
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

    class Meta:
        model = Order
        fields = ['id', 'service', 'service_title', 'proposal', 'client',
                  'freelancer', 'status', 'created_at', 'updated_at']
        read_only_fields = fields



from django.contrib.auth import get_user_model

User = get_user_model()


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