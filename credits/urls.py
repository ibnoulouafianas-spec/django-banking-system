from django.urls import path
from . import views

app_name = 'credits'

urlpatterns = [
    path('', views.CreditApplicationListView.as_view(), name='list'),
    path('apply/', views.CreditApplicationCreateView.as_view(), name='apply'),
    path('products/', views.CreditProductListView.as_view(), name='products'),
    path('risk-dashboard/', views.RiskDashboardView.as_view(), name='risk_dashboard'),
    path('<int:pk>/', views.CreditApplicationDetailView.as_view(), name='detail'),
    path('<int:pk>/review/', views.StartReviewView.as_view(), name='start_review'),
    path('<int:pk>/analyze/', views.AnalyzeCreditView.as_view(), name='analyze'),
    path('<int:pk>/risk/', views.RiskAssessmentView.as_view(), name='risk'),
    path('<int:pk>/disburse/', views.DisburseCreditView.as_view(), name='disburse'),
]
