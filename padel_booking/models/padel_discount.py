from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PadelDiscount(models.Model):
    _name = 'padel.discount'
    _description = 'Pengaturan Diskon'

    name = fields.Char('Nama Diskon', required=True)
    percent = fields.Float('Persentase (%)')

    @api.constrains('percent')
    def _check_percent(self):
        for rec in self:
            if not 0 <= rec.percent <= 100:
                raise ValidationError('Persentase diskon harus 0 - 100.')
