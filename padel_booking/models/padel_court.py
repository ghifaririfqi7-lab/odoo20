from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PadelCourt(models.Model):
    _name = 'padel.court'
    _description = 'Lapangan Padel'

    name = fields.Char('Nama Lapangan', required=True)
    code = fields.Char('Kode')
    image = fields.Image('Foto', max_width=1024, max_height=1024)
    court_type = fields.Selection(
        [('indoor', 'Indoor'), ('outdoor', 'Outdoor')],
        string='Tipe', default='indoor', required=True)
    price_hour = fields.Float('Tarif per Jam')
    cost_hour = fields.Float(
        'Biaya Operasional per Jam',
        groups='padel_booking.group_padel_manager')
    tag_ids = fields.Many2many('padel.tag', string='Fasilitas')

    @api.constrains('price_hour')
    def _check_price_hour(self):
        for rec in self:
            if rec.price_hour < 0:
                raise ValidationError('Tarif per jam tidak boleh negatif.')
