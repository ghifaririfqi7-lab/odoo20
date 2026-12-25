from odoo import api, fields, models
from odoo.exceptions import UserError


class PadelBooking(models.Model):
    _name = 'padel.booking'
    _description = 'Transaksi Booking'
    _order = 'date desc, id desc'

    name = fields.Char('No. Booking', required=True)
    customer_id = fields.Many2one(
        'padel.customer', string='Pelanggan', required=True)
    date = fields.Date(
        'Tanggal Main', required=True, default=fields.Date.context_today)
    line_ids = fields.One2many(
        'padel.booking.line', 'booking_id', string='Jadwal')
    total = fields.Float('Total Bayar', compute='_compute_total', store=True)
    points_earned = fields.Integer(
        'Poin Didapat', compute='_compute_total', store=True)
    state = fields.Selection(
        [('new', 'Baru'), ('confirmed', 'Dikonfirmasi'),
         ('done', 'Selesai'), ('cancel', 'Batal')],
        string='Status', default='new', required=True, readonly=True)

    @api.depends('line_ids.subtotal')
    def _compute_total(self):
        for rec in self:
            rec.total = sum(rec.line_ids.mapped('subtotal'))
            # Setiap Rp10.000 = 1 poin
            rec.points_earned = int(rec.total // 10000)

    # Jadwal dicek ulang saat tanggal atau status booking berubah
    @api.constrains('date', 'state')
    def _check_schedule(self):
        self.line_ids._check_overlap()

    def action_confirm(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError('Isi jadwal lapangan terlebih dahulu.')
            rec.state = 'confirmed'

    def action_done(self):
        for rec in self:
            if rec.state == 'confirmed':
                rec.state = 'done'
                rec.customer_id.points += rec.points_earned

    def action_cancel(self):
        self.filtered(lambda r: r.state != 'done').state = 'cancel'

    def action_reset(self):
        self.filtered(lambda r: r.state == 'cancel').state = 'new'
