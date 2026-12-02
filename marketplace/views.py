from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, mixins, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.response import Response

from .models import Category, Service, Proposal, Order
from .serializers import (CategorySerializer, ServiceSerializer,
                          ProposalSerializer, OrderSerializer)
from .permissions import IsAdminRole, IsClient, IsFreelancer, is_admin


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
        qs = (Service.objects.select_related('category', 'client')
              .order_by('-created_at'))
        if is_admin(user):
            return qs
        if user.role == 'freelancer':
            return qs.filter(status='open')
        return qs.filter(client=user)

    def perform_create(self, serializer):
        serializer.save(client=self.request.user)

    @action(detail=True, methods=['post'], url_path='select-proposal')
    def select_proposal(self, request, pk=None):
        service = self.get_object()
        if service.status != 'open':
            raise ValidationError("Bu e'lon allaqachon jarayonda yoki yopilgan.")
        proposal = get_object_or_404(
            Proposal, pk=request.data.get('proposal_id'), service=service)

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
        qs = (Proposal.objects.select_related('service', 'freelancer')
              .order_by('-created_at'))
        if is_admin(user):
            pass
        elif user.role == 'freelancer':
            qs = qs.filter(freelancer=user)
        else:
            qs = qs.filter(service__client=user)

        service_id = self.request.query_params.get('service')
        if service_id:
            qs = qs.filter(service_id=service_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(freelancer=self.request.user)


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                   viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    # Ruxsat etilgan o'tishlar: (rol, hozirgi holat) -> mumkin bo'lgan yangi holatlar
    #
    #   new --(ijrochi)--> in_progress --(ijrochi)--> review
    #   review --(buyurtmachi)--> completed  yoki  in_progress (izoh bilan qaytarish)
    #   new / in_progress --(buyurtmachi)--> cancelled
    TRANSITIONS = {
        ('freelancer', 'new'): ['in_progress'],
        ('freelancer', 'in_progress'): ['review'],
        ('client', 'review'): ['completed', 'in_progress'],
        ('client', 'new'): ['cancelled'],
        ('client', 'in_progress'): ['cancelled'],
    }

    def get_queryset(self):
        user = self.request.user
        qs = (Order.objects.select_related('service', 'proposal', 'client', 'freelancer')
              .order_by('-created_at'))
        if is_admin(user):
            return qs
        if user.role == 'freelancer':
            return qs.filter(freelancer=user)
        return qs.filter(client=user)

    @action(detail=True, methods=['patch'], url_path='status')
    def set_status(self, request, pk=None):
        order = self.get_object()  # faqat o'z buyurtmasini ko'ra oladi
        new_status = request.data.get('status')
        note = (request.data.get('note') or '').strip()
        user = request.user

        if is_admin(user):
            valid = [s for s, _ in Order.STATUS_CHOICES]
        else:
            valid = self.TRANSITIONS.get((user.role, order.status), [])

        if new_status not in valid:
            raise PermissionDenied("Bu holatga o'tkazishga ruxsatingiz yo'q.")

        # Buyurtmachi ishni qaytarsa, nimani tuzatish kerakligini yozishi shart
        returning = order.status == 'review' and new_status == 'in_progress'
        if returning and not note:
            raise ValidationError({'note': "Qaytarish sababini yozing."})

        with transaction.atomic():
            order.status = new_status
            if returning:
                order.revision_note = note
            elif new_status == 'review':
                order.revision_note = ''  # yangi topshirishda eski izoh tozalanadi
            order.save()

            if new_status in ('completed', 'cancelled'):
                order.service.status = 'closed'
                order.service.save()

        return Response(OrderSerializer(order).data)
