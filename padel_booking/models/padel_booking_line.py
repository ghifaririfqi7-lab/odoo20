from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PadelBookingLine(models.Model):
    _name = 'padel.booking.line'
    _description = 'Jadwal Booking'

    booking_id = fields.Many2one(
        'padel.booking', string='Booking', required=True, ondelete='cascade')
    court_id = fields.Many2one('padel.court', string='Lapangan', required=True)
    start_hour = fields.Float('Jam Mulai', required=True)
    end_hour = fields.Float('Jam Selesai', required=True)
    price_unit = fields.Float('Tarif per Jam')
    duration = fields.Float('Durasi (Jam)', compute='_compute_subtotal', store=True)
    subtotal = fields.Float('Subtotal', compute='_compute_subtotal', store=True)

    @api.onchange('court_id')
    def _onchange_court_id(self):
        self.price_unit = self.court_id.price_hour

    @api.depends('start_hour', 'end_hour', 'price_unit')
    def _compute_subtotal(self):
        for rec in self:
            rec.duration = max(rec.end_hour - rec.start_hour, 0)
            rec.subtotal = rec.duration * rec.price_unit

    @api.constrains('court_id', 'start_hour', 'end_hour', 'booking_id')
    def _check_overlap(self):
        for rec in self:
            if not 0 <= rec.start_hour < rec.end_hour <= 24:
                raise ValidationError(
                    'Jam selesai harus setelah jam mulai (00:00 - 24:00).')
            if rec.booking_id.state == 'cancel':
                continue
            clash = self.search_count([
                ('id', '!=', rec.id),
                ('court_id', '=', rec.court_id.id),
                ('booking_id.date', '=', rec.booking_id.date),
                ('booking_id.state', '!=', 'cancel'),
                ('start_hour', '<', rec.end_hour),
                ('end_hour', '>', rec.start_hour),
            ], limit=1)
            if clash:
                raise ValidationError(
                    'Jadwal bentrok di %s pada tanggal tersebut.' % rec.court_id.name)
