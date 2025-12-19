# core/serializers.py
from rest_framework import serializers
from .models import Wallet, Transaction

# -----------------------------
# WALLET SERIALIZER
# -----------------------------
class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = ['id', 'currency', 'balance']

# -----------------------------
# TRANSACTION SERIALIZER
# -----------------------------
class TransactionSerializer(serializers.ModelSerializer):
    from_wallet = WalletSerializer(read_only=True)
    to_wallet = WalletSerializer(read_only=True)

    class Meta:
        model = Transaction
        fields = [
            'id', 'reference', 'from_wallet', 'to_wallet',
            'amount', 'currency', 'transaction_type',
            'status', 'narration', 'created_at'
        ]

# -----------------------------
# TRANSFER SERIALIZER (P2P)
# -----------------------------
class TransferSerializer(serializers.Serializer):
    to_wallet_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    narration = serializers.CharField(required=False, allow_blank=True)

# -----------------------------
# FX TRANSFER SERIALIZER
# -----------------------------
class FXTransferSerializer(serializers.Serializer):
    from_currency = serializers.CharField()
    to_currency = serializers.CharField()
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
