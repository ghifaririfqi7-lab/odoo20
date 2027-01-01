from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

# Zona waktu lokasi lapangan
VENUE_TZ = ZoneInfo('Asia/Jakarta')

# Pilihan jam 06:00 - 24:00 per 30 menit: ('8.0', '08:00'), ('8.5', '08:30'), ...
JAM = [(str(i / 2), '%02d:%02d' % (i // 2, i % 2 * 30)) for i in range(12, 49)]


class PadelBookingLine(models.Model):
    _name = 'padel.booking.line'
    _description = 'Jadwal Booking'

    booking_id = fields.Many2one(
        'padel.booking', string='Booking', required=True, ondelete='cascade')
    court_id = fields.Many2one('padel.court', string='Lapangan', required=True)
    start_hour = fields.Float('Jam Mulai', required=True)
    end_hour = fields.Float('Jam Selesai', required=True)
    start_time = fields.Selection(
        JAM, string='Mulai', compute='_compute_time', inverse='_inverse_start_time')
    end_time = fields.Selection(
        JAM, string='Selesai', compute='_compute_time', inverse='_inverse_end_time')
    price_unit = fields.Float('Tarif per Jam')
    duration = fields.Float('Durasi (Jam)', compute='_compute_subtotal', store=True)
    subtotal = fields.Float('Subtotal', compute='_compute_subtotal', store=True)

    # Dipakai calendar view, yang membutuhkan tanggal dan jam (disimpan UTC)
    date = fields.Date(related='booking_id.date', store=True)
    booking_state = fields.Selection(related='booking_id.state', store=True)
    start_datetime = fields.Datetime(compute='_compute_datetime', store=True)
    end_datetime = fields.Datetime(compute='_compute_datetime', store=True)

    # Pendapatan per jadwal setelah diskon, dipakai di laporan
    amount_net = fields.Float('Pendapatan', compute='_compute_amount_net', store=True)

    @api.depends('subtotal', 'booking_id.discount_percent')
    def _compute_amount_net(self):
        for rec in self:
            rec.amount_net = rec.subtotal * (1 - rec.booking_id.discount_percent / 100)

    @api.depends('booking_id.date', 'start_hour', 'end_hour')
    def _compute_datetime(self):
        for rec in self:
            day = rec.booking_id.date
            if not day:
                rec.start_datetime = rec.end_datetime = False
                continue
            local = datetime(day.year, day.month, day.day, tzinfo=VENUE_TZ)
            utc = local.astimezone(timezone.utc).replace(tzinfo=None)
            rec.start_datetime = utc + timedelta(hours=rec.start_hour)
            rec.end_datetime = utc + timedelta(hours=rec.end_hour)

    @api.depends('court_id', 'start_hour', 'end_hour')
    def _compute_display_name(self):
        def jam(value):
            return '%02d:%02d' % divmod(round(value * 60), 60)
        for rec in self:
            rec.display_name = '%s %s-%s' % (
                rec.court_id.name, jam(rec.start_hour), jam(rec.end_hour))

    @api.depends('start_hour', 'end_hour')
    def _compute_time(self):
        pilihan = dict(JAM)
        for rec in self:
            start, end = str(rec.start_hour), str(rec.end_hour)
            rec.start_time = start if start in pilihan else False
            rec.end_time = end if end in pilihan else False

    def _inverse_start_time(self):
        for rec in self:
            if rec.start_time:
                rec.start_hour = float(rec.start_time)

    def _inverse_end_time(self):
        for rec in self:
            if rec.end_time:
                rec.end_hour = float(rec.end_time)

    # Agar durasi dan subtotal langsung terhitung saat jam dipilih
    @api.onchange('start_time')
    def _onchange_start_time(self):
        self._inverse_start_time()

    @api.onchange('end_time')
    def _onchange_end_time(self):
        self._inverse_end_time()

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
            # sudo: pengecekan bentrok tidak boleh bergantung pada
            # hak akses user yang sedang login
            clash = self.sudo().search_count([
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

    # ---- Pengaman di sisi server untuk Kasir ----
    def _check_booking_open(self):
        if (self.booking_id._is_kasir_only()
                and any(state != 'new' for state in self.booking_id.mapped('state'))):
            raise AccessError('Jadwal booking ini sudah tidak bisa diubah.')

    def _check_field_sistem(self, vals):
        terkunci = {'duration', 'subtotal', 'amount_net'}
        if self.env['padel.booking']._is_kasir_only() and terkunci & set(vals):
            raise AccessError('Kasir tidak boleh mengisi durasi atau subtotal.')

    def _check_price_unit(self):
        if not self.env['padel.booking']._is_kasir_only():
            return
        for rec in self:
            if rec.price_unit != rec.court_id.price_hour:
                raise ValidationError(
                    'Tarif harus sesuai tarif lapangan. Hanya Manager yang boleh mengubahnya.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._check_field_sistem(vals)
        lines = super().create(vals_list)
        lines._check_booking_open()
        lines._check_price_unit()
        return lines

    def write(self, vals):
        self._check_field_sistem(vals)
        self._check_booking_open()
        res = super().write(vals)
        self._check_booking_open()
        if {'price_unit', 'court_id'} & set(vals):
            self._check_price_unit()
        return res

    def unlink(self):
        self._check_booking_open()
        return super().unlink()
