from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, mixins, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Service, Proposal, Order
from .serializers import (CategorySerializer, ServiceSerializer,
                          ProposalSerializer, OrderSerializer,
                          AdminUserSerializer)
from .permissions import (IsAdminRole, IsClient, IsClientOrAdmin,
                          IsFreelancer, is_admin)

User = get_user_model()
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        return [IsAdminRole()]


class ServiceViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticated()]
        return [IsClient()]

    def get_queryset(self):
        user = self.request.user
        qs = Service.objects.all().order_by('-created_at')
        if is_admin(user):
            return qs
        if user.role == 'freelancer':
            return qs.filter(status='open')
        return qs.filter(client=user)  # buyurtmachi faqat o'z e'lonlarini ko'radi

    def perform_create(self, serializer):
        serializer.save(client=self.request.user)

    @action(detail=True, methods=['post'], url_path='select-proposal')
    def select_proposal(self, request, pk=None):
        service = self.get_object()
        if service.status != 'open':
            raise ValidationError("Bu e'lon allaqachon jarayonda yoki yopilgan.")
        proposal = get_object_or_404(Proposal, pk=request.data.get('proposal_id'), service=service)

        with transaction.atomic():
            proposal.status = 'accepted'
            proposal.save()
            service.proposals.exclude(pk=proposal.pk).update(status='rejected')
            service.status = 'in_progress'
            service.save()
            order = Order.objects.create(
                service=service, proposal=proposal,
                client=service.client, freelancer=proposal.freelancer,
            )
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class ProposalViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                      mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ProposalSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsFreelancer()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = Proposal.objects.all().order_by('-created_at')
        if is_admin(user):
            return qs
        if user.role == 'freelancer':
            return qs.filter(freelancer=user)
        return qs.filter(service__client=user)

    def perform_create(self, serializer):
        serializer.save(freelancer=self.request.user)


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Order.objects.all().order_by('-created_at')
        if is_admin(user):
            return qs
        if user.role == 'freelancer':
            return qs.filter(freelancer=user)
        return qs.filter(client=user)

    @action(detail=True, methods=['patch'], url_path='status')
    def set_status(self, request, pk=None):
        order = self.get_object()
        new_status = request.data.get('status')
        user = request.user

        # kim, qaysi holatdan, qaysi holatga o'tkaza oladi
        allowed = {
            ('freelancer', 'new'): ['in_progress'],
            ('client', 'in_progress'): ['completed', 'cancelled'],
            ('client', 'new'): ['cancelled'],
        }
        if is_admin(user):
            valid = [s for s, _ in Order.STATUS_CHOICES]
        else:
            valid = allowed.get((user.role, order.status), [])

        if new_status not in valid:
            raise PermissionDenied("Bu holatga o'tkazishga ruxsatingiz yo'q.")

        order.status = new_status
        order.save()
        if new_status in ('completed', 'cancelled'):
            order.service.status = 'closed'
            order.service.save()
        return Response(OrderSerializer(order).data)