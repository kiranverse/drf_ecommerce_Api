from django.db.models.signals import post_save,post_delete
from django.dispatch import receiver
from api.models import Product
from django.core.cache import cache

@receiver([post_save, post_delete], sender=Product)
def invalidate_product_cache(sender, instance, **kwargs):
    """_summary_

    Args:
        sender (_type_): _description_
        instance (_type_): _description_
    """
    print("Clearing product cache")
    
    # TODO
    # clear product list caches
    cache.delete_pattern('*product_list*')
    
    