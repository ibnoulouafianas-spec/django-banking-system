from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    path('', views.EmployeeListView.as_view(), name='list'),
    path('add/', views.EmployeeCreateView.as_view(), name='add'),
    path('<int:pk>/', views.EmployeeDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', views.EmployeeUpdateView.as_view(), name='edit'),
    path('<int:pk>/deactivate/', views.EmployeeDeactivateView.as_view(), name='deactivate'),
    path('<int:pk>/activate/', views.EmployeeActivateView.as_view(), name='activate'),
    path('<int:pk>/delete/', views.EmployeeDeleteView.as_view(), name='delete'),
]
