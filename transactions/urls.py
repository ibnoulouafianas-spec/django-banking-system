from django.urls import path
from . import views

app_name = 'transactions'

urlpatterns = [
    path('', views.TransactionListView.as_view(), name='list'),
    path('deposit/', views.DepositView.as_view(), name='deposit'),
    path('withdrawal/', views.WithdrawalView.as_view(), name='withdrawal'),
    path('transfer/', views.TransferView.as_view(), name='transfer'),
    path('virement/', views.CustomerTransferView.as_view(), name='customer_transfer'),
    path('approvals/', views.ApprovalQueueView.as_view(), name='approval_queue'),
    path('approvals/<int:pk>/process/', views.ProcessApprovalView.as_view(), name='process_approval'),
    path('<int:pk>/', views.TransactionDetailView.as_view(), name='detail'),
    path('<int:pk>/reverse/', views.ReversalView.as_view(), name='reverse'),
]
