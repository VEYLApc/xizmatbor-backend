from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Service(models.Model):
    STATUS_CHOICES = (
        ('open', 'Ochiq'),
        ('in_progress', 'Jarayonda'),
        ('closed', 'Yopilgan'),
    )
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='services')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='services')
    title = models.CharField(max_length=200)
    description = models.TextField()
    budget = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Proposal(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Kutilmoqda'),
        ('accepted', 'Qabul qilindi'),
        ('rejected', 'Rad etildi'),
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='proposals')
    freelancer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='proposals')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('service', 'freelancer')  # bitta e'longa bitta taklif

    def __str__(self):
        return f'{self.freelancer} -> {self.service}'


class Order(models.Model):
    # Jarayon: new -> in_progress -> review -> completed
    #                       ^____________|  (buyurtmachi qaytarsa)
    # Bekor qilish: new yoki in_progress holatida mumkin
    STATUS_CHOICES = (
        ('new', 'Yangi'),
        ('in_progress', 'Jarayonda'),
        ('review', 'Tekshiruvda'),
        ('completed', 'Bajarildi'),
        ('cancelled', 'Bekor qilindi'),
    )
    service = models.OneToOneField(Service, on_delete=models.CASCADE, related_name='order')
    proposal = models.OneToOneField(Proposal, on_delete=models.CASCADE, related_name='order')
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='client_orders')
    freelancer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='freelancer_orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    # buyurtmachi ishni qaytarganda yozadigan izoh
    revision_note = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Order #{self.pk} ({self.status})'
