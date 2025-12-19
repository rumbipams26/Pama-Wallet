
# core/models.py
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone
import uuid
from decimal import Decimal, ROUND_HALF_UP

# -----------------------------
# USER MANAGER
# -----------------------------
class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('Phone number is required')
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(phone, password, **extra_fields)

# -----------------------------
# USER MODEL
# -----------------------------
class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone = models.CharField(max_length=20, unique=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    country = models.CharField(max_length=2, choices=[('ZW', 'Zimbabwe'), ('ZA', 'South Africa')])
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    kyc_level = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.phone

# -----------------------------
# WALLET MODEL
# -----------------------------
class Wallet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, related_name='wallets', on_delete=models.CASCADE)
    currency = models.CharField(max_length=3, choices=[('USD', 'USD'), ('ZWL', 'ZWL'), ('ZAR', 'ZAR')])
    balance = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'currency')

    def __str__(self):
        return f"{self.user.phone} - {self.currency}"

# -----------------------------
# TRANSACTION MODEL (LEDGER)
# -----------------------------
class Transaction(models.Model):
    TRANSACTION_TYPE = (
        ('P2P', 'Peer to Peer'),
        ('TOPUP', 'Top Up'),
        ('WITHDRAW', 'Withdraw'),
        ('FX', 'Forex'),
        ('MERCHANT', 'Merchant Payment'),
    )
    STATUS = (
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=64, unique=True)
    from_wallet = models.ForeignKey(Wallet, related_name='debits', null=True, blank=True, on_delete=models.SET_NULL)
    to_wallet = models.ForeignKey(Wallet, related_name='credits', null=True, blank=True, on_delete=models.SET_NULL)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE)
    status = models.CharField(max_length=20, choices=STATUS, default='PENDING')
    narration = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.reference} - {self.status}"

# -----------------------------
# KYC MODEL
# -----------------------------
class KYC(models.Model):
    DOCUMENT_TYPE = (
        ('NID', 'National ID'),
        ('PASSPORT', 'Passport'),
        ('DL', 'Drivers License'),
    )
    STATUS = (
        ('SUBMITTED', 'Submitted'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE)
    document_number = models.CharField(max_length=50)
    document_image = models.ImageField(upload_to='kyc/')
    selfie_image = models.ImageField(upload_to='kyc/selfies/')
    status = models.CharField(max_length=20, choices=STATUS, default='SUBMITTED')
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"KYC {self.user.phone} - {self.status}"

# -----------------------------
# FX RATE MODEL
# -----------------------------
class FXRate(models.Model):
    base_currency = models.CharField(max_length=3)   # e.g. USD
    quote_currency = models.CharField(max_length=3)  # e.g. ZAR
    rate = models.DecimalField(max_digits=18, decimal_places=6)
    spread = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.50'))  # %
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('base_currency', 'quote_currency')

    def __str__(self):
        return f"{self.base_currency}/{self.quote_currency}"

# -----------------------------
# RISK / FRAUD FLAG MODEL
# -----------------------------
class RiskFlag(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reason = models.CharField(max_length=255)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"RiskFlag {self.user.phone} - {self.reason}"
