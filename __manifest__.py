{
    'name': 'Real Estate Management',
    'version': '1.0',
    'icon': '/quicksol_estate/static/description/property.png',
    'category': 'Real Estate',
    'summary': 'Manage properties, sales, invoice',
    'description': """
Real Estate Management Module
This module allows real estate agencies, property managers, and landlords to manage their properties, agents, tenants, and leases easily.

Key Features:
- Property Management**: Add and manage properties with detailed information like size, number of rooms, amenities, and condition.
- Image Gallery**: Upload multiple images for each property.
- Agent and Tenant Management**: Assign agents and tenants to properties and track their information.
- Lease Management**: Handle leasing contracts and track rental properties.
- Property Status**: Set the status of a property (available, sold, rented, etc.).

""",
    'author': 'Dev Innovations',
    'website': 'devinnovasion.in',
    'depends': ['web','base','product', 'sale_management', 'sale_project','sale','account','sh_project_document','crm'],
    'data': [
        'security/real_estate_security.xml',
        'security/readonly_user_security.xml',
        'security/ir.model.access.csv',
        'data/property_type_data.xml',
        'data/scheduler.xml',
        'views/property_views.xml',

        # 'views/agent_views.xml',
        # 'views/lease_views.xml',
        'views/sale_views.xml',
        'views/real_estate_reporting_wizard_views.xml',

        # 'views/tenant_views.xml',
        'views/real_estate_menus.xml',
        'views/commission_invoice.xml',
        'views/crm_custom_view.xml',
        'views/res_partner.xml',
        'views/res_users_readonly_views.xml',
        'report/proforma_invoice.xml',
        # 'report/wizard.xml',
        # 'report/property_commission_report.xml',
        'report/real_estate_property_pdf.xml',
        'views/property_resell.xml',

    ],
    'assets': {
        'web.assets_backend': [
            # Your JS for XLSX report handler
            'quicksol_estate/static/src/js/report.js',
        ],
    },
    'license': 'LGPL-3',
    'images': ['static/description/banner.png'],
    'icon_image': 'property.png',
    'installable': True,
    'auto_install' : False,
    'application': True,

}