from odoo import fields, models


class PadelCustomer(models.Model):
    _name = 'padel.customer'
    _description = 'Pelanggan Padel'

    name = fields.Char('Nama Pelanggan', required=True)
    phone = fields.Char('No. HP')
    points = fields.Integer('Total Poin', readonly=True)
