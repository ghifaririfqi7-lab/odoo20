{
    'name': 'Padel Booking',
    'version': '20.0.1.0.0',
    'summary': 'Booking lapangan padel',
    'category': 'Services',
    'author': 'M. Rifqi Ghifari',
    'license': 'LGPL-3',
    'depends': ['base'],
    'data': [
        'security/ir.access.csv',
        'views/padel_court_views.xml',
        'views/padel_customer_views.xml',
        'views/padel_booking_views.xml',
        'views/padel_menus.xml',
    ],
    'application': True,
    'installable': True,
}
