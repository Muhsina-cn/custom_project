# models/account_move_line_inherit.py
from odoo import fields, models,api,_
from collections import defaultdict
from odoo.exceptions import ValidationError


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    property_selling_price = fields.Monetary(
        string='Property Selling Price',
        currency_field='currency_id'
    )
    property_commission_percent = fields.Float(
        string='Commission %'
    )
    property_id = fields.Many2one('real.estate.property', string='Property', index=True)



class SaleOrder(models.Model):
    _inherit = 'account.move'

    property_id = fields.Many2one('real.estate.property', string='Property')

    hide_property_fields = fields.Boolean(
        string="Hide Property Fields",
        compute="_compute_hide_property_fields",
        store=False
    )

    # Marker on commission bills (vendor bills we create for agents)
    is_agent_commission_bill = fields.Boolean(
        string='Agent Commission Bill',
        default=False,
        help='Created automatically from Customer Invoice posting for property agent commissions.',
    )

    # Marker on the customer invoice to avoid generating twice
    commission_bills_generated = fields.Boolean(
        string='Commission Bills Generated',
        default=False,
        copy=False,
        help='Prevents duplicate creation of agent commission bills.',
    )
    is_resell_order = fields.Boolean(string="Resell Order", default=False, copy=False)

    @api.depends('move_type', 'company_id.is_mc_company')

    def _compute_hide_property_fields(self):
        for move in self:
            only_customer_invoice = (move.move_type == 'out_invoice')
            company_allows = bool(getattr(move.company_id, 'is_real_estate_company', False))
            # visible only when both are true; hidden otherwise
            move.hide_property_fields = not (only_customer_invoice and company_allows)

    def _get_commission_product(self, company):
        """Find or create a generic service product to use in commission bills."""
        Product = self.env['product.product'].with_company(company)
        prod = Product.search([('is_commission_product', '=', True),
                               ('company_id', '=', company.id)], limit=1)
        if not prod:
            prod = Product.create({
                'name': _('Agent Commission'),
                'type': 'service',
                'is_commission_product': True,  # your custom boolean
                'lst_price': 0.0,
            })
        return prod

    def _properties_from_invoice(self):
        """Return a set of real estate properties referenced by invoice lines' products."""
        props = self.env['real.estate.property']
        for line in self.invoice_line_ids:
            product = line.product_id
            if not product:
                continue
            prop = getattr(product, 'property_id', False) or getattr(product.product_tmpl_id, 'property_id', False)
            if prop:
                props |= prop
        return props

    def _compute_agent_commission_amount(self, prop, plan, currency):
        """
        Percentage:  base * percent / 100
        Fixed:       base - fixed_amount   (never below 0)
        base = property.price
        """
        base = float(getattr(prop, 'commission_amount', 0.0) or 0.0)
        if base <= 0.0:
            return 0.0

        pay_type = getattr(plan, 'payment_type', 'percentage') or 'percentage'
        if pay_type == 'fixed':
            amt = float(getattr(plan, 'fixed_amount', 0.0) or 0.0)
        else:
            percent = float(getattr(plan, 'commission_percent', 0.0) or 0.0)
            amt = base * percent / 100.0

        if amt < 0:
            amt = 0.0
        decimals = (currency.decimal_places or 2) if currency else 2
        return round(amt, decimals)

    def action_post(self):
        res = super().action_post()

        for move in self:
            company = move.company_id

            # Only for Real Estate companies
            if not getattr(company, 'is_real_estate_company', False):
                continue

            # Only for customer invoices, not already processed, and not for the commission bills themselves
            if (move.move_type != 'out_invoice'
                    or move.commission_bills_generated
                    or move.is_agent_commission_bill):
                continue

            properties = move._properties_from_invoice()
            print(properties,'properties')
            if not properties:
                continue

            currency = move.currency_id or company.currency_id

            # Fetch Agent Commission Journal (must be Purchase)
            Journal = self.env['account.journal'].with_company(company)
            commission_journal = Journal.search([
                ('company_id', '=', company.id),
                ('is_agent_commission', '=', True),
                ('type', '=', 'purchase'),

            ], limit=1)
            # If no journal marked, skip quietly
            if not commission_journal:
                continue

            commission_product = move._get_commission_product(company)

            per_agent_lines = defaultdict(list)

            for prop in properties:
                plans = getattr(prop, 'agent_commission_ids', False)
                if not plans:
                    continue

                # base is property's selling price/value
                base = float(getattr(prop, 'commission_amount', 0.0) or 0.0)
                if base <= 0.0:
                    continue

                for plan in plans:
                    agent = getattr(plan, 'agents_id', False)  # res.partner
                    if not agent:
                        continue

                    amount = self._compute_agent_commission_amount(prop, plan, currency)
                    if amount <= 0.0:
                        continue

                    # Ensure partner is vendor-capable
                    if agent.supplier_rank == 0:
                        agent.supplier_rank = 1

                    # Nice label depending on payment type
                    if (getattr(plan, 'payment_type', 'percentage') or 'percentage') == 'fixed':
                        label = _("Commission (Fixed): %(prop)s — Base %(base).2f − %(fix).2f = %(amt).2f",
                                  prop=prop.name, base=base,
                                  fix=(getattr(plan, 'fixed_amount', 0.0) or 0.0),
                                  amt=amount)
                    else:
                        pct = float(getattr(plan, 'commission_percent', 0.0) or 0.0)
                        label = _("Commission (%(pct).2f%%): %(prop)s — of %(base).2f = %(amt).2f",
                                  pct=pct, prop=prop.name, base=base, amt=amount)

                    line_vals = {
                        'product_id': commission_product.id,
                        'name': label,
                        'quantity': 1.0,
                        'price_unit': amount,
                        'property_id': prop.id,  # link line to property (smart button/count)
                        # Optional taxes: inherit from commission product, or set explicitly:
                        # 'tax_ids': [(6, 0, commission_product.supplier_taxes_id.ids)],
                    }
                    per_agent_lines[agent.id].append((0, 0, line_vals))

            # Create one Vendor Bill per agent (draft) in the Agent Commission journal
            bills = self.env['account.move']
            today = fields.Date.context_today(self)
            for agent_id, inv_lines in per_agent_lines.items():
                if not inv_lines:
                    continue

                bill = self.env['account.move'].with_company(company).with_context(
                    default_move_type='in_invoice'
                ).create({
                    'move_type': 'in_invoice',
                    'journal_id': commission_journal.id,
                    'partner_id': agent_id,
                    'invoice_origin': move.name,
                    'invoice_date': today,
                    'currency_id': currency.id,
                    'is_agent_commission_bill': True,
                    'invoice_line_ids': inv_lines,
                    'ref': move.name,
                })
                print(bill,'kkkkkkkkkkkkkkkkkkk')
                bills |= bill

            if bills:
                move.commission_bills_generated = True

        return res

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    is_agent_commission = fields.Boolean(
        string='Agent Commission Journal',
        help='If enabled, this journal will be used for auto-created agent commission vendor bills.'
    )
    hide_property_fields = fields.Boolean(
        string="Hide Property Fields",
        compute="_compute_hide_property_fields",
        store=False
    )

    @api.depends('company_id.is_mc_company')
    def _compute_hide_property_fields(self):
        for line in self:
            line.hide_property_fields = bool(line.company_id.is_mc_company)

    @api.constrains('is_agent_commission', 'company_id')
    def _check_unique_commission_journal(self):
        for j in self:
            if j.is_agent_commission:
                other = self.search([
                    ('id', '!=', j.id),
                    ('company_id', '=', j.company_id.id),
                    ('is_agent_commission', '=', True),
                ], limit=1)
                if other:
                    raise ValidationError(_("Only one Agent Commission Journal may be enabled per company."))
