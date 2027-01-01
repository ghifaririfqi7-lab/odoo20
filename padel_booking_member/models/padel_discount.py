from odoo import fields, models


class PadelDiscount(models.Model):
    _inherit = 'padel.discount'

    min_points = fields.Integer(
        'Minimal Poin', help='0 berarti diskon berlaku untuk semua pelanggan.')
