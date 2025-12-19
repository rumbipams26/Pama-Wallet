# core/urls.py
from django.urls import path
from .views import WalletListView, TransferView, TransactionListView, FXTransferView
from django.http import HttpResponse

# Simple home page / API landing
def home(request):
    return HttpResponse("Welcome to CrossBorder Wallet API")

urlpatterns = [
    path('', home, name='home'),                   # GET /api/ -> Welcome message
    path('wallets/', WalletListView.as_view(), name='wallet-list'),
    path('wallets/transfer/', TransferView.as_view(), name='wallet-transfer'),
    path('transactions/', TransactionListView.as_view(), name='transaction-list'),
    path('wallets/fx/', FXTransferView.as_view(), name='fx-transfer'),
]


