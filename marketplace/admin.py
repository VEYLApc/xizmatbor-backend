from django.contrib import admin
from .models import Category, Service, Proposal, Order

admin.site.register(Category)
admin.site.register(Service)
admin.site.register(Proposal)
admin.site.register(Order)