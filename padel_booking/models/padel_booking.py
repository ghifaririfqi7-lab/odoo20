from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class PadelBooking(models.Model):
    _name = 'padel.booking'
    _description = 'Transaksi Booking'
    _order = 'date desc, id desc'

    name = fields.Char(
        'No. Booking', required=True, readonly=True, copy=False, default='Baru')
    customer_id = fields.Many2one(
        'padel.customer', string='Pelanggan', required=True)
    date = fields.Date(
        'Tanggal Main', required=True, default=fields.Date.context_today)
    line_ids = fields.One2many(
        'padel.booking.line', 'booking_id', string='Jadwal')
    discount_id = fields.Many2one('padel.discount', string='Diskon')
    discount_percent = fields.Float(
        'Diskon (%)', compute='_compute_discount_percent', store=True)
    amount_subtotal = fields.Float(
        'Subtotal', compute='_compute_total', store=True)
    amount_discount = fields.Float(
        'Potongan Diskon', compute='_compute_total', store=True)
    total = fields.Float('Total Bayar', compute='_compute_total', store=True)
    points_earned = fields.Integer(
        'Poin Didapat', compute='_compute_total', store=True)
    state = fields.Selection(
        [('new', 'Baru'), ('confirmed', 'Dikonfirmasi'),
         ('done', 'Selesai'), ('cancel', 'Batal')],
        string='Status', default='new', required=True, readonly=True)

    # Persen disalin saat diskon dipilih, agar booking lama tidak berubah
    amount_paid = fields.Float('Sudah Dibayar', copy=False)
    payment_method = fields.Selection(
        [('cash', 'Tunai'), ('transfer', 'Transfer'), ('qris', 'QRIS')],
        string='Metode Bayar')
    payment_status = fields.Selection(
        [('unpaid', 'Belum Bayar'), ('dp', 'DP'), ('paid', 'Lunas')],
        string='Pembayaran', compute='_compute_payment_status', store=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Baru') == 'Baru':
                vals['name'] = self.env['ir.sequence'].next_by_code('padel.booking')
        return super().create(vals_list)

    @api.depends('amount_paid', 'total')
    def _compute_payment_status(self):
        for rec in self:
            if rec.amount_paid <= 0:
                rec.payment_status = 'unpaid'
            elif rec.amount_paid < rec.total:
                rec.payment_status = 'dp'
            else:
                rec.payment_status = 'paid'

    @api.constrains('amount_paid', 'line_ids', 'discount_id')
    def _check_amount_paid(self):
        for rec in self:
            if rec.amount_paid < 0 or rec.amount_paid > rec.total:
                raise ValidationError(
                    'Jumlah dibayar harus antara 0 dan total bayar.')

    @api.depends('discount_id')
    def _compute_discount_percent(self):
        for rec in self:
            rec.discount_percent = rec.discount_id.percent

    @api.depends('line_ids.subtotal', 'discount_percent')
    def _compute_total(self):
        for rec in self:
            rec.amount_subtotal = sum(rec.line_ids.mapped('subtotal'))
            rec.amount_discount = (
                rec.amount_subtotal * rec.discount_percent / 100)
            rec.total = rec.amount_subtotal - rec.amount_discount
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
                if rec.payment_status != 'paid':
                    raise UserError('Booking belum lunas.')
                rec.state = 'done'
                rec.customer_id.points += rec.points_earned

    def action_cancel(self):
        self.filtered(lambda r: r.state != 'done').state = 'cancel'

    def action_reset(self):
        self.filtered(lambda r: r.state == 'cancel').state = 'new'
