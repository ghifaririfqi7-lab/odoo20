from odoo import api, fields, models


class PadelCustomer(models.Model):
    _inherit = 'padel.customer'

    member_level = fields.Selection(
        [('regular', 'Regular'), ('silver', 'Silver'), ('gold', 'Gold')],
        string='Level Member', compute='_compute_member_level', store=True)

    @api.depends('points')
    def _compute_member_level(self):
        for rec in self:
            if rec.points >= 300:
                rec.member_level = 'gold'
            elif rec.points >= 100:
                rec.member_level = 'silver'
            else:
                rec.member_level = 'regular'
