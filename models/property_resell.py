from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class RealEstatePropertyResell(models.Model):
    _name = 'real.estate.property.resell'
    _description = 'Real Estate Property Resell / History'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    # Main linkage
    property_id = fields.Many2one(
        'real.estate.property',
        string='Property',
        required=True,
        ondelete='cascade'
    )

    # For easy reference / naming
    name = fields.Char(string='Reference', default=lambda self: _('Property Resell'))

    # Values
    current_value = fields.Float(string='Previous Property Value', readonly=True)
    new_value = fields.Float(string='New Property Value', required=True)

    commission_percent = fields.Float(string='Commission %', required=True)
    commission_amount = fields.Float(
        string='Commission Amount',
        compute='_compute_commission_amount',
        store=True
    )

    # Ownership
    old_owner_id = fields.Many2one('res.partner', string='Old Owner', readonly=True)
    new_owner_id = fields.Many2one('res.partner', string='New Owner', required=True)

    # Contract dates
    f_contract_date = fields.Date(string='Contract F Date')
    i_contract_date = fields.Date(string='Contract A Date')

    # Agent commission lines (history)
    agent_line_ids = fields.One2many(
        'real.estate.property.resell.agent',
        'resell_id',
        string='Agent Commission Lines'
    )

    # Linked sale order
    sale_order_id = fields.Many2one('sale.order', string='Sale Order', readonly=True)
    previous_commission_amount = fields.Float(
        string="Previous Commission Amount",
        store=True,
        readonly=True,
        currency_field='currency_id',
        help="Historical commission amount from the previous sale"
    )

    @api.depends('new_value', 'commission_percent')
    def _compute_commission_amount(self):
        for rec in self:
            if rec.new_value and rec.commission_percent:
                rec.commission_amount = (rec.new_value * rec.commission_percent) / 100.0
            else:
                rec.commission_amount = 0.0

    @api.model
    def default_get(self, fields_list):
        """Prefill data when opening from property button."""
        res = super().default_get(fields_list)
        prop_id = self.env.context.get('default_property_id')
        if prop_id:
            prop = self.env['real.estate.property'].browse(prop_id)
            if prop:
                res.setdefault('current_value', prop.price or 0.0)
                res.setdefault('new_value', prop.price or 0.0)
                res.setdefault('commission_percent', prop.commission_percent or 0.0)
                if prop.owner_id:
                    res.setdefault('old_owner_id', prop.owner_id.id)
                # New owner default could be same as old or empty – your choice
        return res

    def action_create_sale_order(self):
        self.ensure_one()
        prop = self.property_id

        if not prop.product_id:
            raise UserError(_("This property does not have a related product. Please configure a product first."))

        # ---- Get Real Estate company ----
        company = self.env['res.company'].search([('is_real_estate_company', '=', True)], limit=1)
        if not company:
            raise UserError(_("No company with 'Is Real Estate Company' enabled was found."))

        if not self.commission_amount:
            raise ValidationError(_("Commission amount is zero. Please check new value and commission percentage."))

        # =========================================================
        # 1) SNAPSHOT OLD PROPERTY COMMISSION (HISTORY SOURCE)
        # =========================================================
        # 1.a) snapshot agent commission lines
        old_agent_history_cmds = []
        for line in prop.agent_commission_ids:
            old_agent_history_cmds.append((0, 0, {
                'agents_id': line.agents_id.id,
                'payment_type': line.payment_type,
                'fixed_amount': line.fixed_amount,
                'commission_percent': line.commission_percent,
            }))

        # 1.b) snapshot property-level commission values BEFORE any updates
        old_commission_percent = prop.commission_percent or 0.0
        old_property_price = prop.price or 0.0  # Snapshot the old price
        # Calculate the actual OLD commission amount from OLD price × OLD percentage
        old_commission_amount = (old_property_price * old_commission_percent) / 100.0

        # =========================================================
        # 2) CREATE SALE ORDER + LINE
        # =========================================================
        order_vals = {
            'partner_id': self.new_owner_id.id,
            'company_id': company.id,
            'origin': prop.name,
        }
        order = self.env['sale.order'].create(order_vals)

        sol_vals = {
            'order_id': order.id,
            'product_id': prop.product_id.id,
            'name': prop.name or prop.product_id.display_name,
            'product_uom_qty': 1.0,
            'price_unit': self.commission_amount,
            'property_selling_price': self.new_value,
            'property_commission_percent': self.commission_percent,
        }
        self.env['sale.order.line'].create(sol_vals)
        self.sale_order_id = order.id

        # =========================================================
        # 3) UPDATE PROPERTY WITH NEW VALUES + NEW COMMISSION LINES
        # =========================================================
        new_agent_commission_cmds = [(5, 0, 0)]  # clear existing
        for line in self.agent_line_ids:
            new_agent_commission_cmds.append((0, 0, {
                'agents_id': line.agents_id.id,
                'payment_type': line.payment_type,
                'fixed_amount': line.fixed_amount,
                'commission_percent': line.commission_percent,
                'property_id': prop.id,
            }))

        prop_vals = {
            'price': self.new_value,
            'commission_percent': self.commission_percent,
            'commission_amount': self.commission_amount,
            'owner_id': self.new_owner_id.id,
            'expiry_date': self.f_contract_date,
            'a_contract_date': self.i_contract_date,
        }
        if len(new_agent_commission_cmds) > 1:
            prop_vals['agent_commission_ids'] = new_agent_commission_cmds

        prop.write(prop_vals)

        # =========================================================
        # 4) SAVE OLD COMMISSION INTO RESELL HISTORY
        # =========================================================
        update_vals = {}
        if old_agent_history_cmds:
            update_vals['agent_line_ids'] = [(5, 0, 0)] + old_agent_history_cmds

        # Store the snapshotted OLD commission values in separate field
        # that won't be overwritten by compute
        update_vals.update({
            'commission_percent': old_commission_percent,
            'previous_commission_amount': old_commission_amount,  # Use separate field
        })

        if update_vals:
            self.write(update_vals)

        # Optional flag
        if hasattr(order, 'property_created'):
            order.property_created = True

        action = self.env.ref('sale.action_quotations').read()[0]
        action['views'] = [(self.env.ref('sale.view_order_form').id, 'form')]
        action['res_id'] = order.id
        return action

class RealEstatePropertyResellAgent(models.Model):
    _name = 'real.estate.property.resell.agent'
    _description = 'Resell Agent Commission Line'

    resell_id = fields.Many2one(
        'real.estate.property.resell',
        string='Resell Record',
        required=True,
        ondelete='cascade'
    )

    agents_id = fields.Many2one('res.partner', string='Agent Name')
    payment_type = fields.Selection(
        [('percentage', 'Percentage'), ('fixed', 'Fixed')],
        string='Payment Type'
    )
    fixed_amount = fields.Float(string='Fixed Amount')
    commission_percent = fields.Float(string='Percentage')

    @api.constrains('fixed_amount', 'commission_percent')
    def _check_non_negative(self):
        for rec in self:
            if rec.fixed_amount and rec.fixed_amount < 0:
                raise ValidationError(_("Fixed amount cannot be negative."))
            if rec.commission_percent and rec.commission_percent < 0:
                raise ValidationError(_("Percentage cannot be negative."))
