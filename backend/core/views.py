from django.shortcuts import render

# Create your views here.
# core/views.py
from rest_framework import views, permissions, status
from rest_framework.response import Response
from django.core.exceptions import ValidationError
from .models import Wallet, Transaction
from .serializers import WalletSerializer, TransactionSerializer, TransferSerializer, FXTransferSerializer
from .services import wallet_transfer, fx_transfer, check_kyc_limits
from django.http import HttpResponse

def home(request):
    return HttpResponse("Welcome to CrossBorder Wallet API")
# -----------------------------
# WALLET LIST API
# -----------------------------
class WalletListView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        wallets = Wallet.objects.filter(user=request.user)
        serializer = WalletSerializer(wallets, many=True)
        return Response(serializer.data)

# -----------------------------
# TRANSACTION HISTORY API
# -----------------------------
class TransactionListView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        transactions = Transaction.objects.filter(
            from_wallet__user=request.user
        ).order_by('-created_at')
        serializer = TransactionSerializer(transactions, many=True)
        return Response(serializer.data)

# -----------------------------
# P2P TRANSFER API
# -----------------------------
class TransferView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = TransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data['amount']

        # KYC limit check
        check_kyc_limits(request.user, amount)

        from_wallet = Wallet.objects.get(
            user=request.user,
            currency=request.data.get('currency')  # Currency must be sent in payload
        )
        to_wallet = Wallet.objects.get(id=serializer.validated_data['to_wallet_id'])

        try:
            txn = wallet_transfer(
                from_wallet=from_wallet,
                to_wallet=to_wallet,
                amount=amount,
                narration=serializer.validated_data.get('narration', '')
            )
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(TransactionSerializer(txn).data, status=status.HTTP_201_CREATED)

# -----------------------------
# FX TRANSFER API
# -----------------------------
class FXTransferView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = FXTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data['amount']

        # KYC limit check
        check_kyc_limits(request.user, amount)

        try:
            txn, converted_amount = fx_transfer(
                user=request.user,
                from_currency=serializer.validated_data['from_currency'],
                to_currency=serializer.validated_data['to_currency'],
                amount=amount
            )
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'transaction': TransactionSerializer(txn).data,
            'converted_amount': converted_amount
        }, status=status.HTTP_201_CREATED)
