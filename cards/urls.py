from django.urls import path
from . import views

app_name = 'cards'

urlpatterns = [
    path('', views.CardListView.as_view(), name='list'),
    path('issue/', views.IssueCardView.as_view(), name='issue'),
    path('block-requests/', views.BlockRequestListView.as_view(), name='block_requests'),
    path('block-requests/<int:pk>/process/', views.ProcessBlockRequestView.as_view(), name='process_block'),
    path('<int:pk>/', views.CardDetailView.as_view(), name='detail'),
    path('<int:pk>/activate/', views.ActivateCardView.as_view(), name='activate'),
    path('<int:pk>/block/', views.BlockCardView.as_view(), name='block'),
    path('<int:pk>/unblock/', views.UnblockCardView.as_view(), name='unblock'),
]
