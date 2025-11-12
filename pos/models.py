from decimal import Decimal
from django.db import models
from django.utils import timezone


# -------------------------
# Core / Catalog
# -------------------------
class Category(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="products"
    )
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=64, blank=True, null=True)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    stock = models.IntegerField(default=0)
    reorder_level = models.IntegerField(default=0)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


# -------------------------
# People / Partners
# -------------------------
class Customer(models.Model):
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=64, blank=True, null=True)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=255)
    contact_person = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=64, blank=True, null=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


# -------------------------
# Inventory & Logs
# -------------------------
class InventoryLog(models.Model):
    class Reason(models.TextChoices):
        ADJUSTMENT = "ADJ", "Adjustment"
        PURCHASE = "PUR", "Purchase"
        SALE_CREATE = "SAL", "Sale (Create)"
        SALE_RETURN = "RET", "Sale Return"
        SALE_DELETE = "SALE_DELETE", "Sale Delete" 
        EXCHANGE = "EXC", "Exchange"

    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    change = models.IntegerField()  # positive = stock in, negative = stock out
    reason = models.CharField(max_length=100, choices=Reason.choices)
    timestamp = models.DateTimeField(default=timezone.now)
    # Optional references
    ref_model = models.CharField(max_length=64, blank=True, null=True)
    ref_id = models.IntegerField(blank=True, null=True)
    note = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        sign = "+" if self.change >= 0 else ""
        return f"{self.product.name}: {sign}{self.change} ({self.get_reason_display()})"


class StockAdjustment(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity_change = models.IntegerField()
    reason = models.CharField(max_length=255, blank=True, null=True)
    created_by = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Adj {self.id} - {self.product.name} ({self.quantity_change})"

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        # Only apply stock delta on create to avoid double-counting on updates
        if creating:
            p = self.product
            p.stock = (p.stock or 0) + self.quantity_change
            p.save(update_fields=["stock"])
            InventoryLog.objects.create(
                product=p,
                change=self.quantity_change,
                reason=InventoryLog.Reason.ADJUSTMENT,
                note=self.reason or "Manual adjustment",
                ref_model="StockAdjustment",
                ref_id=self.id,
            )


# -------------------------
# Misc / UI
# -------------------------
class Slide(models.Model):
    title = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


# -------------------------
# Sales
# -------------------------
from decimal import Decimal
from django.db import models
from django.utils import timezone
class SaleOrder(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        CARD = "CARD", "Card"
        BANK = "BANK", "Bank Transfer"
        OTHER = "OTHER", "Other"
        CREDIT = "CREDIT", "Credit"


    customer = models.ForeignKey("Customer", on_delete=models.PROTECT, related_name="sale_orders")
    sale_date = models.DateTimeField(default=timezone.now)

    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    note = models.TextField(blank=True, null=True)

    # Editable previous (carry-forward) balance fetched from customer and can be overridden
    previous_balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    # Totals snapshot (updated via recalc_totals / payments)
    subtotal     = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    grand_total  = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))  # == bill_total
    amount_paid  = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    amount_due   = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))  # == remaining_balance

    class Meta:
        ordering = ["-sale_date"]

    def __str__(self) -> str:
        return f"SO #{self.id}"

    # --- Convenience computed properties for UI ---
    @property
    def bill_total(self) -> Decimal:
        """Subtotal - discount (never negative)."""
        return self.grand_total

    @property
    def total_bill(self) -> Decimal:
        """Previous balance + bill_total (never negative in practice)."""
        prev = self.previous_balance or Decimal("0.00")
        return prev + (self.grand_total or Decimal("0.00"))

    @property
    def remaining_balance(self) -> Decimal:
        """What will be saved back to the customer’s balance after this order."""
        return self.amount_due

    # --- Core totals calculation (now includes previous_balance) ---
    def recalc_totals(self, save: bool = False):
        items = self.items.all()
        subtotal = sum((it.line_total for it in items), Decimal("0.00"))

        discount = self.discount_amount or Decimal("0.00")
        if discount < 0:
            discount = Decimal("0.00")

        grand_total = subtotal - discount
        if grand_total < 0:
            grand_total = Decimal("0.00")

        # sum of applied payments for this order
        paid = sum((p.amount for p in self.payments.all()), Decimal("0.00"))
        if paid < 0:
            paid = Decimal("0.00")

        prev = self.previous_balance or Decimal("0.00")
        if prev < 0:
            prev = Decimal("0.00")

        # NEW: remaining = previous_balance + bill_total - paid (clamped at 0)
        due = (prev + grand_total) - paid
        if due < 0:
            due = Decimal("0.00")

        # snapshot the values
        self.subtotal = subtotal
        self.grand_total = grand_total
        self.amount_paid = paid
        self.amount_due = due

        if save:
            self.save(update_fields=["subtotal", "grand_total", "amount_paid", "amount_due"])


class SaleOrderItem(models.Model):
    order = models.ForeignKey(SaleOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        ordering = ["order_id", "id"]

    def __str__(self) -> str:
        return f"SO#{self.order_id} - {self.product.name}"

    @property
    def line_total(self) -> Decimal:
        total = (Decimal(self.quantity) * (self.unit_price or Decimal("0.00"))) - (self.discount or Decimal("0.00"))
        return total if total > 0 else Decimal("0.00")


class SaleOrderReturn(models.Model):
    order = models.ForeignKey(SaleOrder, on_delete=models.CASCADE, related_name="returns")
    item = models.ForeignKey(SaleOrderItem, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    reason = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Return SO#{self.order_id} - {self.item.product.name} x{self.quantity}"

from decimal import Decimal
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ValidationError

# import your SaleOrder model appropriately
# from .models import SaleOrder  # if Payment is in same models file, not needed

class Payment(models.Model):
    class Method(models.TextChoices):
        CASH   = "CASH", "Cash"
        CARD   = "CARD", "Card"
        BANK   = "BANK", "Bank Transfer"
        OTHER  = "OTHER", "Other"
        CREDIT = "CREDIT", "Credit"

    sale_order     = models.ForeignKey("SaleOrder", on_delete=models.CASCADE, related_name="payments")
    amount         = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    method         = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    transaction_id = models.CharField(max_length=128, blank=True, null=True)
    date           = models.DateTimeField(default=timezone.now)  # editable manual timestamp

    class Meta:
        ordering = ["-date"]
        constraints = [
            # Prevent negative payments at DB level
            models.CheckConstraint(check=Q(amount__gte=0), name="payment_amount_nonneg"),
        ]

    def __str__(self) -> str:
        return f"Payment {self.id} for SO#{self.sale_order_id}"

    # ---- Validation aligns with your business rules ----
    def clean(self):
        # normalize None to 0.00
        if self.amount is None:
            self.amount = Decimal("0.00")

        # CREDIT must never carry money — the bill goes to balance
        if self.method == self.Method.CREDIT:
            self.amount = Decimal("0.00")

        # No negatives, ever
        if self.amount < 0:
            raise ValidationError({"amount": "Payment amount cannot be negative."})

    # Keep order totals in sync; guarantee rules server-side
    def save(self, *args, **kwargs):
        self.full_clean()  # enforce method rules & non-negative before saving
        creating = self.pk is None
        super().save(*args, **kwargs)

        # Recompute order totals and sync customer's running balance
        order = self.sale_order
        # Expect your SaleOrder to implement recalc_totals(save=True) and expose .amount_due
        order.recalc_totals(save=True)

        cust = order.customer
        # amount_due is the post-payment due (i.e., customer's new balance for this order)
        # If your global customer balance should equal cumulative due,
        # setting it here achieves that.
        cust.balance = order.amount_due
        cust.save(update_fields=["balance"])

    def delete(self, *args, **kwargs):
        order = self.sale_order
        super().delete(*args, **kwargs)
        order.recalc_totals(save=True)
        cust = order.customer
        cust.balance = order.amount_due
        cust.save(update_fields=["balance"])

# -------------------------
# Expenses
# -------------------------
class Expense(models.Model):
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.now)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-date", "title"]

    def __str__(self) -> str:
        return f"{self.title} - {self.amount}"


# -------------------------
# Purchases (Multi-Item)
# -------------------------
class PurchaseOrder(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    purchase_date = models.DateTimeField(default=timezone.now)  # editable/manual date
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    note = models.TextField(blank=True, null=True)

    # Totals snapshot
    subtotal     = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    grand_total  = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    # NEW: Payments snapshot
    amount_paid  = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    amount_due   = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        ordering = ["-purchase_date"]

    def __str__(self) -> str:
        return f"PO #{self.id}"

    def recalc_totals(self, save: bool = False):
        """Recompute subtotal/grand_total and payment snapshots."""
        items = self.items.all()
        subtotal = sum((it.line_total for it in items), Decimal("0.00"))

        discount = self.discount_amount or Decimal("0.00")
        if discount < 0:
            discount = Decimal("0.00")

        grand_total = subtotal - discount
        if grand_total < 0:
            grand_total = Decimal("0.00")

        # NEW: sum purchase payments
        paid = sum((p.amount for p in self.payments.all()), Decimal("0.00"))
        due = grand_total - paid
        if due < 0:
            due = Decimal("0.00")

        self.subtotal = subtotal
        self.grand_total = grand_total
        self.amount_paid = paid
        self.amount_due = due

        if save:
            self.save(update_fields=["subtotal", "grand_total", "amount_paid", "amount_due"])
class PurchasePayment(models.Model):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        CARD = "CARD", "Card"
        BANK = "BANK", "Bank Transfer"
        OTHER = "OTHER", "Other"

    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    transaction_id = models.CharField(max_length=128, blank=True, null=True)
    date = models.DateTimeField(default=timezone.now)  # manual/back-date supported

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"Purchase Payment {self.id} for PO#{self.order_id}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.order.recalc_totals(save=True)

    def delete(self, *args, **kwargs):
        order = self.order
        super().delete(*args, **kwargs)
        order.recalc_totals(save=True)

class PurchaseItem(models.Model):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["order_id", "id"]

    def __str__(self) -> str:
        return f"PO#{self.order_id} - {self.product.name}"

    @property
    def line_total(self) -> Decimal:
        return (Decimal(self.quantity) * (self.unit_price or Decimal("0.00"))).quantize(Decimal("0.00"))

    # Stock in & logs on create/update/delete.
    def save(self, *args, **kwargs):
        # Detect delta to keep stock accurate on updates
        if self.pk:
            old = PurchaseItem.objects.get(pk=self.pk)
            old_qty = old.quantity
        else:
            old_qty = 0

        super().save(*args, **kwargs)

        delta = self.quantity - old_qty
        if delta != 0:
            p = self.product
            p.stock = (p.stock or 0) + delta
            p.save(update_fields=["stock"])
            InventoryLog.objects.create(
                product=p,
                change=delta,
                reason=InventoryLog.Reason.PURCHASE if delta > 0 else InventoryLog.Reason.ADJUSTMENT,
                ref_model="PurchaseOrder",
                ref_id=self.order_id,
                note=f"PO {self.order_id} (item update)" if self.pk else f"PO {self.order_id} (item create)",
            )

        # Keep order totals current
        self.order.recalc_totals(save=True)

    def delete(self, *args, **kwargs):
        # On delete, remove stock and log
        p = self.product
        qty = self.quantity
        super().delete(*args, **kwargs)
        p.stock = (p.stock or 0) - qty
        p.save(update_fields=["stock"])
        InventoryLog.objects.create(
            product=p,
            change=-qty,
            reason=InventoryLog.Reason.ADJUSTMENT,
            ref_model="PurchaseOrder",
            ref_id=self.order_id,
            note=f"PO {self.order_id} (item delete)",
        )
        self.order.recalc_totals(save=True)
# === Auto stock adjustment & inventory logs for Sales ===
from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from django.db.models import F
from django.utils import timezone

# Guards: only run if these models exist in your file
# SaleOrderItem: fields -> order(FK), product(FK), quantity, unit_price, discount
# Product: field -> stock (int)
# InventoryLog: fields -> product(FK), change(int), reason(choices), note, ref_model, ref_id, timestamp

def _log_inventory(product, qty_change, reason, order, note):
    """Helper to write a log w/ order date (manual date) as timestamp."""
    ts = getattr(order, "sale_date", None) or timezone.now()
    InventoryLog.objects.create(
        product=product,
        change=qty_change,
        reason=reason,
        note=note,
        ref_model="SaleOrder",
        ref_id=order.id if getattr(order, "id", None) else None,
        timestamp=ts,
    )

@receiver(pre_save, sender=SaleOrderItem)
def _soi_pre_save_snapshot(sender, instance, **kwargs):
    """
    Snapshot the previous values so post_save can compute the delta.
    """
    if instance.pk:
        try:
            old = SaleOrderItem.objects.select_related("product", "order").get(pk=instance.pk)
            instance._old_qty = old.quantity
            instance._old_product_id = old.product_id
        except SaleOrderItem.DoesNotExist:
            instance._old_qty = 0
            instance._old_product_id = None
    else:
        instance._old_qty = 0
        instance._old_product_id = None

@receiver(post_save, sender=SaleOrderItem)
def _soi_post_save_adjust(sender, instance, created, **kwargs):
    """
    Decrement product stock when items are created.
    If updated:
      - if product changed: restore old product stock, decrement new product stock
      - else: adjust by the delta quantity
    Also write InventoryLog entries with order’s sale_date.
    """
    order = instance.order
    new_prod_id = instance.product_id
    old_prod_id = getattr(instance, "_old_product_id", None)
    old_qty = getattr(instance, "_old_qty", 0)
    new_qty = instance.quantity

    # Product changed
    if not created and old_prod_id and old_prod_id != new_prod_id:
        # Restore old product
        Product.objects.filter(pk=old_prod_id).update(stock=F("stock") + old_qty)
        try:
            old_prod = Product.objects.get(pk=old_prod_id)
            _log_inventory(
                old_prod,
                +old_qty,
                InventoryLog.Reason.SALE_UPDATE,
                order,
                note=f"Sale item moved away from {old_prod.name} (order {order.id})",
            )
        except Product.DoesNotExist:
            pass

        # Consume new product
        Product.objects.filter(pk=new_prod_id).update(stock=F("stock") - new_qty)
        _log_inventory(
            instance.product,
            -new_qty,
            InventoryLog.Reason.SALE_UPDATE,
            order,
            note=f"Sale item moved to {instance.product.name} (order {order.id})",
        )
        return

    # Same product: created or quantity changed
    if created:
        if new_qty:
            Product.objects.filter(pk=new_prod_id).update(stock=F("stock") - new_qty)
            _log_inventory(
                instance.product,
                -new_qty,
                InventoryLog.Reason.SALE_CREATE,
                order,
                note=f"Order {order.id}",
            )
    else:
        delta = (new_qty or 0) - (old_qty or 0)
        if delta != 0:
            # If delta positive -> we sold more -> stock decreases
            # If delta negative -> we reduced qty -> stock increases
            Product.objects.filter(pk=new_prod_id).update(stock=F("stock") - delta)
            _log_inventory(
                instance.product,
                -delta,
                InventoryLog.Reason.SALE_UPDATE,
                order,
                note=f"Order {order.id} qty updated",
            )

@receiver(post_delete, sender=SaleOrderItem)
def _soi_post_delete_restore(sender, instance, **kwargs):
    """
    When a sale item is deleted (including the whole order deleted),
    restore the product stock and write a log.
    """
    if instance.product_id and instance.quantity:
        Product.objects.filter(pk=instance.product_id).update(stock=F("stock") + instance.quantity)
        order = instance.order
        _log_inventory(
            instance.product,
            +instance.quantity,
            InventoryLog.Reason.SALE_DELETE,
            order,
            note=f"Order {order.id} item removed",
        )
