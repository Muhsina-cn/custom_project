from odoo import models, api
from odoo.tools.misc import formatLang


class RealEstatePropertyReport(models.AbstractModel):
    _name = 'report.quicksol_estate.report_real_estate_property_pdf'
    _description = 'Real Estate Property Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        data = data or {}
        wizard = self.env['real.estate.property.report.wizard'].browse(data.get('wizard_id'))

        report_data = wizard._prepare_report_data()

        def _formatLang(value, **kwargs):
            return formatLang(self.env, value, **kwargs)

        # pick your real-estate company (or fallback to current)
        company = self.env['res.company'].search([('is_real_estate_company', '=', True)], limit=1) or self.env.company

        return {
            'doc_ids': wizard.ids,
            'doc_model': 'real.estate.property.report.wizard',
            'docs': wizard,
            'rows': report_data.get('properties', []),
            'filters': report_data.get('filters', {}),
            'total_income': report_data.get('total_income', 0.0),
            'total_settlement': report_data.get('total_settlement', 0.0),
            'formatLang': _formatLang,
            # 🔹 let external_layout know which company to use
            'company': company,
            'res_company': company,
        }

