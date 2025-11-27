from odoo import models, fields, api, _
import datetime


class RealEstatePropertyXlsx(models.AbstractModel):
    _name = 'report.quicksol_estate.real_estate_property_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Real Estate XLSX Report'

    def generate_xlsx_report(self, workbook, data, wizard):
        """Main XLS creation"""
        sheet = workbook.add_worksheet("Property Report")

        # Formats
        header = workbook.add_format({
            'bold': True,
            'align': 'center',
            'bg_color': '#CCCCCC',
            'border': 1
        })
        bold = workbook.add_format({'bold': True})
        normal = workbook.add_format({'border': 1})

        row = 0

        # ======================================================
        # 1) Fetch Records Based on Wizard Filters
        # ======================================================
        domain = []
        if data.get('property_id'):
            domain.append(('id', '=', data['property_id']))
        if data.get('date_from'):
            domain.append(('create_date', '>=', data['date_from']))
        if data.get('date_to'):
            domain.append(('create_date', '<=', data['date_to']))

        properties = self.env['real.estate.property'].search(domain)

        # ======================================================
        # 2) Header Titles
        # ======================================================
        columns = [
            "Property Name", "Property Type", "Owner Name", "Property Value",
            "Commission %", "Commission Income", "Agents",
            "Agent Commission %", "Agent Fixed Amount", "Settlement Amount"
        ]

        for col, title in enumerate(columns):
            sheet.write(row, col, title, header)
        row += 1

        # ======================================================
        # 3) Fill Data
        # ======================================================
        for prop in properties:

            # Main details
            property_name = prop.name
            property_type = prop.property_type_id.name if prop.property_type_id else ''
            owner = prop.owner_id.name if prop.owner_id else ''
            value = prop.price
            commission_percent = prop.commission_percent
            commission_income = prop.commission_amount

            # If no agents, still print one row
            if not prop.agent_commission_ids:
                sheet.write_row(row, 0, [
                    property_name, property_type, owner, value,
                    commission_percent, commission_income,
                    '', '', '', ''
                ], normal)
                row += 1

            # If agents exist, print multiple rows
            for agent in prop.agent_commission_ids:
                settlement_amount = (
                    agent.fixed_amount if agent.payment_type == 'fixed'
                    else (value * agent.commission_percent / 100)
                )

                sheet.write_row(row, 0, [
                    property_name,
                    property_type,
                    owner,
                    value,
                    commission_percent,
                    commission_income,
                    agent.agents_id.name,
                    agent.commission_percent,
                    agent.fixed_amount,
                    settlement_amount
                ], normal)
                row += 1

            # Add an empty line after each property
            row += 1
