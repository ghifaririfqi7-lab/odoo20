from odoo import api, models
from odoo.exceptions import ValidationError


class PadelBooking(models.Model):
    _inherit = 'padel.booking'

    # Pilih otomatis diskon member terbesar yang sesuai poin pelanggan
    @api.onchange('customer_id')
    def _onchange_customer_member(self):
        points = self.customer_id.points
        if self.discount_id.min_points > points:
            self.discount_id = False
        if self.customer_id and not self.discount_id:
            self.discount_id = self.env['padel.discount'].search([
                ('min_points', '>', 0), ('min_points', '<=', points),
            ], order='percent desc', limit=1)

    @api.constrains('discount_id', 'customer_id')
    def _check_member_discount(self):
        for rec in self:
            if rec.customer_id.points < rec.discount_id.min_points:
                raise ValidationError(
                    'Diskon %s butuh minimal %s poin. Poin %s baru %s.' % (
                        rec.discount_id.name, rec.discount_id.min_points,
                        rec.customer_id.name, rec.customer_id.points))
