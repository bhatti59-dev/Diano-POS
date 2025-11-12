# pos/signals.py
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import PurchaseItem, InventoryLog

@receiver(post_save, sender=PurchaseItem)
def increase_stock_on_purchase(sender, instance, created, **kwargs):
    if created:
        p = instance.product
        p.stock = (p.stock or 0) + instance.quantity
        p.save(update_fields=["stock"])
        InventoryLog.objects.create(
            product=p,
            change=instance.quantity,
            reason=InventoryLog.Reason.PURCHASE,
            ref_model="PurchaseOrder",
            ref_id=instance.order_id,
            note=f"PO {instance.order_id}",
        )

@receiver(post_delete, sender=PurchaseItem)
def undo_stock_on_purchase_delete(sender, instance, **kwargs):
    p = instance.product
    p.stock = (p.stock or 0) - instance.quantity
    p.save(update_fields=["stock"])
    InventoryLog.objects.create(
        product=p,
        change=-instance.quantity,
        reason=InventoryLog.Reason.ADJUSTMENT,
        ref_model="PurchaseItem",
        ref_id=instance.id,
        note=f"Delete from PO {instance.order_id}",
    )
