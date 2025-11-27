from datetime import timedelta

from odoo import models, fields, _, api
from odoo.exceptions import UserError


class RealEstatePropertyReportWizard(models.TransientModel):
    _name = 'real.estate.property.report.wizard'
    _description = 'Real Estate Property Report Wizard'

    date_from = fields.Date(string='From Date', required=True, default=fields.Date.today)
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.today)
    property_type_id = fields.Many2one('real.estate.property.type', string='Property Type')
    status = fields.Selection([
        ('available', 'Available'),
        ('sold', 'Sold'),
        ('rented', 'Rented')
    ], string='Status')
    property_ids = fields.Many2many('real.estate.property', string='Specific Properties')

    # -------------------------------------------------------------------------
    # DOMAIN
    # -------------------------------------------------------------------------
    def _build_domain(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_("From Date must be before To Date."))

        start = fields.Datetime.to_datetime(self.date_from)
        end = fields.Datetime.to_datetime(self.date_to) + timedelta(days=1) - timedelta(seconds=1)

        domain = [
            ('create_date', '>=', start),
            ('create_date', '<=', end),
        ]
        if self.property_type_id:
            domain.append(('property_type_id', '=', self.property_type_id.id))
        if self.status:
            domain.append(('status', '=', self.status))
        if self.property_ids:
            domain.append(('id', 'in', self.property_ids.ids))
        return domain

    # -------------------------------------------------------------------------
    # REPORT DATA
    # -------------------------------------------------------------------------
    def _prepare_report_data(self):
        self.ensure_one()
        domain = self._build_domain()
        properties = self.env['real.estate.property'].search(domain, order='create_date asc')

        rows = []
        total_income = 0.0
        total_settlement = 0.0

        lang = self.env['res.lang']._lang_get(self.env.user.lang)

        def _format_date(d):
            return d.strftime(lang.date_format) if d else ''

        Resell = self.env['real.estate.property.resell']

        for prop in properties:
            # ------------------------------------------------------------------
            # RESELL RECORDS FOR THIS PROPERTY
            # ------------------------------------------------------------------
            resell_records = Resell.search([('property_id', '=', prop.id)])
            has_resell = bool(resell_records)

            # ================= MAIN PROPERTY ROW =================
            property_current_value = prop.price or 0.0
            income = property_current_value * (prop.commission_percent or 0.0) / 100.0
            total_income += income

            # Agent lines for main property
            agent_lines = []
            settlement_sum = 0.0
            for line in prop.agent_commission_ids:
                if line.payment_type == 'percentage':
                    # use this property's own income, not total_income
                    settlement_amount = income * (line.commission_percent or 0.0) / 100.0
                else:
                    settlement_amount = line.fixed_amount or 0.0

                settlement_sum += settlement_amount
                agent_lines.append({
                    'agent': line.agents_id.name or '',
                    'commission_percent': line.commission_percent,
                    'commission_fixed': line.fixed_amount,
                    'settlement_amount': settlement_amount,
                })
            total_settlement += settlement_sum

            # Main property row (badge shown here if there is any resell)
            rows.append({
                'is_resell': has_resell,  # <- RESELL TAG ONLY ON FIRST ROW
                'name': prop.name,
                'property_type': prop.property_type_id.name,
                'owner': prop.owner_id.name or prop.owner_name or '',
                'property_value': property_current_value,
                'commission_percent': prop.commission_percent,
                'income': income,
                'agents': agent_lines,
                'total_agent_settlement': settlement_sum,
                # no resell info on main row (or keep if you want)
                'resell_old_value': 0.0,
                'resell_new_value': 0.0,
            })

            # ================= RESELL ROWS FOR THIS PROPERTY =================
            for resell in resell_records:
                # Former value from resell record if it exists
                former_value = (
                        getattr(resell, 'old_value', False)
                        or getattr(resell, 'previous_value', False)
                        or property_current_value
                )

                # New/current value from resell
                resell_value = resell.current_value or 0.0

                # Income from this resell
                resell_income = resell_value * (resell.commission_percent or 0.0) / 100.0
                total_income += resell_income

                # Agent lines for resell
                resell_agent_lines = []
                resell_settlement_sum = 0.0
                for a_line in resell.agent_line_ids:
                    if a_line.payment_type == 'percentage':
                        a_settle = resell_income * (a_line.commission_percent or 0.0) / 100.0
                    else:
                        a_settle = a_line.fixed_amount or 0.0

                    resell_settlement_sum += a_settle
                    resell_agent_lines.append({
                        'agent': a_line.agents_id.name or '',
                        'commission_percent': a_line.commission_percent,
                        'commission_fixed': a_line.fixed_amount,
                        'settlement_amount': a_settle,
                    })
                total_settlement += resell_settlement_sum

                # Resell date (optional)
                contract_date = resell.f_contract_date or resell.i_contract_date
                resell_date_str = _format_date(contract_date) if contract_date else ''

                # Resell detail row (NO badge here)
                rows.append({
                    'is_resell': False,  # <- NO TAG ON DETAIL ROWS
                    'name': prop.name,
                    'property_type': prop.property_type_id.name,
                    'owner': resell.old_owner_id.name or '',
                    'property_value': resell_value,
                    'commission_percent': resell.commission_percent,
                    'income': resell_income,
                    'agents': resell_agent_lines,
                    'total_agent_settlement': resell_settlement_sum,
                    'resell_date': resell_date_str,
                    'resell_status': resell.sale_order_id.state or '',
                    'resell_old_value': former_value,
                    'resell_new_value': resell_value,
                })

        date_from_formatted = self.date_from.strftime(lang.date_format) if self.date_from else ''
        date_to_formatted = self.date_to.strftime(lang.date_format) if self.date_to else ''

        return {
            'properties': rows,
            'total_income': total_income,
            'total_settlement': total_settlement,
            'filters': {
                'date_from': date_from_formatted,
                'date_to': date_to_formatted,
                'property_type': self.property_type_id.name if self.property_type_id else '',
                'status': dict(self._fields['status'].selection).get(self.status) if self.status else '',
            }
        }

    # -------------------------------------------------------------------------
    # ACTION
    # -------------------------------------------------------------------------
    def action_generate_report(self):
        self.ensure_one()
        report_payload = self._prepare_report_data()
        payload_with_ref = dict(report_payload, wizard_id=self.id)
        return self.env.ref('quicksol_estate.action_real_estate_property_pdf').report_action(
            self,
            data=payload_with_ref,
        )
