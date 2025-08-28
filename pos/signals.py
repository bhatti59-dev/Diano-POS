from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.db import transaction
from .models import Sale, Product

@receiver(post_save, sender=Sale)
def sale_post_save_create(sender, instance: Sale, created, **kwargs):
    # On CREATE: subtract stock
    if created:
        product = instance.product
        product.stock = (product.stock or 0) - instance.quantity
        product.save(update_fields=["stock"])

@receiver(pre_save, sender=Sale)
def sale_pre_save_update(sender, instance: Sale, **kwargs):
    # On UPDATE: adjust stock delta or handle product change
    if not instance.pk:
        return  # handled by post_save for creates
    try:
        prev = Sale.objects.get(pk=instance.pk)
    except Sale.DoesNotExist:
        return

    # If product changed: return prev qty to old product and subtract full qty from new product
    if prev.product_id != instance.product_id:
        old_prod = prev.product
        new_prod = instance.product
        with transaction.atomic():
            old_prod.stock = (old_prod.stock or 0) + prev.quantity
            old_prod.save(update_fields=["stock"])
            new_prod.stock = (new_prod.stock or 0) - instance.quantity
            new_prod.save(update_fields=["stock"])
    else:
        # Same product: adjust by delta
        delta = instance.quantity - prev.quantity
        if delta != 0:
            prod = instance.product
            prod.stock = (prod.stock or 0) - delta
            prod.save(update_fields=["stock"])

@receiver(post_delete, sender=Sale)
def sale_post_delete(sender, instance: Sale, **kwargs):
    # On DELETE: put stock back
    product = instance.product
    product.stock = (product.stock or 0) + instance.quantity
    product.save(update_fields=["stock"])
