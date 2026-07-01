from django.urls import path
from . import views

app_name = 'properties'

urlpatterns = [
    path('', views.property_list, name='property_list'),
    path('property/<int:pk>/', views.property_detail, name='property_detail'),
    path('property/create/', views.create_property, name='property_create'),
    path('agent/<int:pk>/', views.agent_detail, name='agent_detail'),
    path('favorites/', views.favorite_list, name='favorite_list'),   # <-- name is now 'favorite_list'
    path('toggle-favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('property/create/', views.create_property, name='create_property'),
]
