# -*- coding: utf-8 -*-
{
    'name': 'Supermarket App',
    'version': '17.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Core Product and Inventory Management for SMS (Phase 1)',
    'description': """
        This module inherits Odoo's standard products to:
        - Add min_stock and max_stock safety thresholds.
        - Enforce unique and required barcodes for quick scanning.
        - Depend on the stock module for multi-location & multi-warehouse support.
    """,
    'author': 'Supermarket Management System',
    'depends': [
        'base',
        'mail',
        'product',
        'mail',
        'stock',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/product_template_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
