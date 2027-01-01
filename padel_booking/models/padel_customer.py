from odoo import api, fields, models
from odoo.exceptions import AccessError


class PadelCustomer(models.Model):
    _name = 'padel.customer'
    _description = 'Pelanggan Padel'

    name = fields.Char('Nama Pelanggan', required=True)
    phone = fields.Char('No. HP')
    points = fields.Integer('Total Poin', readonly=True)

    # readonly di view tidak mengunci server, jadi dicek juga di sini
    def _check_points_access(self, vals):
        if ('points' in vals and not self.env.su
                and not self.env.user.has_group('padel_booking.group_padel_manager')):
            raise AccessError('Poin hanya bisa diubah oleh Manager.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._check_points_access(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._check_points_access(vals)
        return super().write(vals)
