# core/services.py
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction as db_transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Wallet, Transaction, FXRate, User

import uuid

# -----------------------------
# UTILITY: Generate Unique Reference
# -----------------------------
def generate_reference():
    return uuid.uuid4().hex.upper()

# -----------------------------
# WALLET TRANSFER (P2P)
# -----------------------------
@db_transaction.atomic
def wallet_transfer(*, from_wallet, to_wallet, amount, transaction_type='P2P', narration=''):
    if amount <= 0:
        raise ValidationError("Amount must be greater than zero")

    # Lock wallets
    from_wallet = Wallet.objects.select_for_update().get(id=from_wallet.id)
    to_wallet = Wallet.objects.select_for_update().get(id=to_wallet.id)

    if from_wallet.currency != to_wallet.currency:
        raise ValidationError("Currency mismatch")

    if from_wallet.balance < Decimal(amount):
        raise ValidationError("Insufficient funds")

    reference = generate_reference()

    # Debit
    from_wallet.balance -= Decimal(amount)
    from_wallet.save(update_fields=['balance'])

    # Credit
    to_wallet.balance += Decimal(amount)
    to_wallet.save(update_fields=['balance'])

    # Ledger entry
    txn = Transaction.objects.create(
        reference=reference,
        from_wallet=from_wallet,
        to_wallet=to_wallet,
        amount=amount,
        currency=from_wallet.currency,
        transaction_type=transaction_type,
        status='SUCCESS',
        narration=narration,
    )
    return txn

# -----------------------------
# KYC LIMIT CHECK
# -----------------------------
KYC_LIMITS = {
    0: {  # Unverified
        'daily_limit': Decimal('50.00'),
        'monthly_limit': Decimal('200.00'),
    },
    1: {  # ID Verified
        'daily_limit': Decimal('1000.00'),
        'monthly_limit': Decimal('5000.00'),
    },
    2: {  # Full KYC
        'daily_limit': Decimal('10000.00'),
        'monthly_limit': Decimal('50000.00'),
    }
}

def check_kyc_limits(user, amount):
    limits = KYC_LIMITS.get(user.kyc_level)
    if not limits:
        raise ValidationError("Invalid KYC level")

    today = timezone.now().date()
    month_start = today.replace(day=1)

    daily_total = Transaction.objects.filter(
        from_wallet__user=user,
        status='SUCCESS',
        created_at__date=today
    ).aggregate(models.Sum('amount'))['amount__sum'] or Decimal('0')

    monthly_total = Transaction.objects.filter(
        from_wallet__user=user,
        status='SUCCESS',
        created_at__date__gte=month_start
    ).aggregate(models.Sum('amount'))['amount__sum'] or Decimal('0')

    if daily_total + amount > limits['daily_limit']:
        raise ValidationError("Daily transaction limit exceeded")

    if monthly_total + amount > limits['monthly_limit']:
        raise ValidationError("Monthly transaction limit exceeded")

    return True

# -----------------------------
# FX CALCULATION
# -----------------------------
def calculate_fx(amount, rate, spread):
    """
    Apply FX rate + platform spread
    """
    spread_multiplier = Decimal('1') - (spread / Decimal('100'))
    converted = (Decimal(amount) * rate * spread_multiplier).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    return converted

# -----------------------------
# FX TRANSFER
# -----------------------------
@db_transaction.atomic
def fx_transfer(*, user, from_currency, to_currency, amount):
    if from_currency == to_currency:
        raise ValidationError("Currencies must differ for FX")

    # Lock wallets
    from_wallet = Wallet.objects.select_for_update().get(
        user=user, currency=from_currency
    )
    to_wallet = Wallet.objects.select_for_update().get(
        user=user, currency=to_currency
    )

    if from_wallet.balance < Decimal(amount):
        raise ValidationError("Insufficient funds")

    # Get FX rate
    fx = FXRate.objects.get(
        base_currency=from_currency,
        quote_currency=to_currency
    )

    converted_amount = calculate_fx(amount, fx.rate, fx.spread)
    reference = generate_reference()

    # Debit source wallet
    from_wallet.balance -= Decimal(amount)
    from_wallet.save(update_fields=['balance'])

    # Credit destination wallet
    to_wallet.balance += converted_amount
    to_wallet.save(update_fields=['balance'])

    # Ledger entry
    txn = Transaction.objects.create(
        reference=reference,
        from_wallet=from_wallet,
        to_wallet=to_wallet,
        amount=amount,
        currency=from_currency,
        transaction_type='FX',
        status='SUCCESS',
        narration=f"FX {from_currency}→{to_currency}"
    )

    return txn, converted_amount
