from django.urls import path
from . import views

app_name = 'bank_accounts'

urlpatterns = [
    path('', views.AccountListView.as_view(), name='list'),
    path('add/', views.AccountCreateView.as_view(), name='add'),
    path('<int:pk>/', views.AccountDetailView.as_view(), name='detail'),
    path('<int:pk>/suspend/', views.AccountSuspendView.as_view(), name='suspend'),
    path('<int:pk>/activate/', views.AccountActivateView.as_view(), name='activate'),
    path('<int:pk>/close/', views.AccountCloseView.as_view(), name='close'),
    path('<int:pk>/delete/', views.AccountDeleteView.as_view(), name='delete'),
    path('account-types/', views.AccountTypeListView.as_view(), name='account_types'),
    path('account-types/add/', views.AccountTypeCreateView.as_view(), name='account_type_add'),
    path('account-types/<int:pk>/edit/', views.AccountTypeUpdateView.as_view(), name='account_type_edit'),
]
