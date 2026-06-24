from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    path('', views.CustomerListView.as_view(), name='list'),
    path('add/', views.CustomerCreateView.as_view(), name='add'),
    path('<int:pk>/', views.CustomerDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', views.CustomerUpdateView.as_view(), name='edit'),
    path('<int:pk>/delete/', views.CustomerDeleteView.as_view(), name='delete'),
    path('<int:pk>/deactivate/', views.CustomerDeactivateView.as_view(), name='deactivate'),
    path('<int:pk>/activate/', views.CustomerActivateView.as_view(), name='activate'),
    path('<int:pk>/vip-update/', views.CustomerVipUpdateView.as_view(), name='vip_update'),
    
    # Demands URLs
    path('demands/', views.DemandListView.as_view(), name='demand_list'),
    path('demands/add/', views.DemandCreateView.as_view(), name='demand_add'),
    path('demands/<int:pk>/', views.DemandDetailView.as_view(), name='demand_detail'),
    path('demands/<int:pk>/update-status/', views.DemandStatusUpdateView.as_view(), name='demand_status_update'),
]
