"""
WSGI config for Multi_vendor_Inventory_and_Order_Management_System project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Multi_vendor_Inventory_and_Order_Management_System.settings')

application = get_wsgi_application()
