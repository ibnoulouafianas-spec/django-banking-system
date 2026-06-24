from django.urls import path
from . import views

app_name = 'branches'

urlpatterns = [
    path('', views.BranchListView.as_view(), name='list'),
    path('add/', views.BranchCreateView.as_view(), name='add'),
    path('kpi/', views.BranchKPIView.as_view(), name='kpi'),
    path('team/', views.TeamSupervisionView.as_view(), name='team'),
    path('vip-customers/', views.VipCustomersView.as_view(), name='vip_customers'),
    path('<int:pk>/', views.BranchDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', views.BranchUpdateView.as_view(), name='edit'),
    path('<int:pk>/assign-employee/', views.AssignEmployeeView.as_view(), name='assign_employee'),
]
