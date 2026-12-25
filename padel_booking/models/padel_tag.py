from odoo import fields, models


class PadelTag(models.Model):
    _name = 'padel.tag'
    _description = 'Fasilitas Lapangan'

    name = fields.Char('Nama Fasilitas', required=True)
