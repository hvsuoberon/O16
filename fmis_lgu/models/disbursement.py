# -*- coding: utf-8 -*-
import json
from odoo.osv import expression
# from lxml import etree
import datetime
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, SUPERUSER_ID, _
from odoo.tools import float_is_zero, float_compare, float_round
from odoo.tools.misc import formatLang
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, RedirectWarning, ValidationError
# from odoo.tools import amount_to_text_en
import math

# from common_methods import _check_balance, _check_balance_pr

# import odoo.addons.decimal_precision as dp
import logging

_logger = logging.getLogger(__name__)

class FMISATC(models.Model):
    _name = 'fmis.atc'
    _description = 'AlphaNumeric Tax Code'
    _inherit = [
        'mail.thread',
        'mail.activity.mixin',
        'analytic.mixin',
    ]
    _order = 'id'
    _rec_name = 'complete_name'

    name = fields.Char(
        string='Code',
        index=True,
    )

    complete_name = fields.Char(
        string='Complete Name',
        compute='_compute_complete_name',
        recursive=True,
        store=True,
        index=True,
    )

    description = fields.Char(
        string='Description',
    )

    tax_rate = fields.Float(
        string='Tax Rate %',
    )

    parent_id = fields.Many2one(
        'fmis.atc',
        string='Parent',
        index=True,
        ondelete='restrict',
    )

    child_ids = fields.One2many(
        'fmis.atc',
        'parent_id',
        string='Children',
    )

    category = fields.Selection(
        selection=[
            ('individual', 'Individual'),
            ('corporation', 'Corporation'),
            ('view', 'View'),
        ],
        string='Category',
    )

    @api.depends(
        'name',
        'description',
        'parent_id.complete_name',
    )
    def _compute_complete_name(self):
        for rec in self:
            name = rec.description or rec.name or ''

            if rec.parent_id:
                rec.complete_name = ' / '.join(
                    filter(None, [
                        rec.parent_id.complete_name,
                        name,
                    ])
                )
            else:
                rec.complete_name = name

    def name_get(self):
        result = []

        for rec in self:
            if self.env.context.get('show_atc_code'):
                name = rec.name or rec.complete_name or ''
            else:
                name = rec.complete_name or ''

            result.append((rec.id, name))

        return result

    @api.model
    def _name_search(
        self,
        name='',
        args=None,
        operator='ilike',
        limit=100,
        name_get_uid=None,
    ):
        args = args or []

        if name:
            domains = [
                [('name', operator, name)],
                [('complete_name', operator, name)],
            ]

            if operator in expression.NEGATIVE_TERM_OPERATORS:
                domain = expression.AND(domains)
            else:
                domain = expression.OR(domains)

            args = expression.AND([args, domain])

        return self._search(
            args,
            limit=limit,
            access_rights_uid=name_get_uid,
        )

    @api.constrains('parent_id')
    def _check_parent_id(self):
        if not self._check_recursion():
            raise ValidationError(
                _('Recursive ATC hierarchy is not allowed.')
            )

class Disbursement(models.Model):
    _name = "fmis.disbursement"
    _description = "Disbursement"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _order = 'id desc'

    name = fields.Char('Name')
    bank_id = fields.Many2one('res.partner.bank', string="Bank")
    payee = fields.Char('Payee')
    obr_id = fields.Many2one('budgeting.obr', string="Obligation Request")
    date = fields.Date('Transaction Date', default=lambda self: fields.Date.today())
    particulars = fields.Text('Particulars')
    amount = fields.Float('OBR Amount')
    base_amount = fields.Float('Base Amount')
    vat_amount = fields.Float('VAT Amount (12%)')
    vat_registered = fields.Boolean('VAT Registered')
    atc_1_amt = fields.Float('ATC 1', compute="_get_amount_due", store=True)
    atc_1 = fields.Many2one('fmis.atc', 'ATC1')
    atc_1_rate = fields.Float(related='atc_1.tax_rate')
    atc_2_amt = fields.Float('ATC 2', compute="_get_amount_due", store=True)
    atc_2 = fields.Many2one('fmis.atc', 'ATC2')
    atc_2_rate = fields.Float(related='atc_2.tax_rate')
    amount_due = fields.Float('Amount Due', compute="_get_amount_due", store=True)
    certified_a = fields.Char('Certified (1)', default=lambda self: self._get_default_values('c1'))
    certified_b = fields.Char('Certified (2)', default=lambda self: self._get_default_values('c2'))
    certified_c = fields.Char('Certified (3)', default=lambda self: self._get_default_values('c3'))
    approved = fields.Char('Approved By', default=lambda self: self._get_default_values('approved'))
    prepared_by = fields.Char('Prepared By', default=lambda self: self._get_default_values('prepared_by'))
    certified_by = fields.Char('Certified Correct', default=lambda self: self._get_default_values('certified_by'))
    cheque_date = fields.Date('Cheque Date', required=True)
    cheque_number = fields.Many2one('fmis.accounting.form.stub.leaves', string="Cheque Number", domain=[('state','=','available'),('form_name','=','Cheque')], required=True)
    bank_name = fields.Char('Bank')
    state = fields.Selection(selection=[('draft', 'Draft'),
                                        ('obr', 'For OBR'),
                                        ('check_print', 'For Cheque Printing'),
                                        ('bir_forms', 'For Printing of BIR Forms'),
                                        ('cheque_release', 'For Releasing'),
                                        ('released', 'Cheque Released'),
                                        ], string='Status', tracking=True, default="draft")
    advice_id = fields.Many2one('fmis.disbursement.advice', string="Advice on Local Cheque Disbursement")


    r_name = fields.Char('Name')
    r_payee = fields.Char('Payee')
    r_date = fields.Date('Request Date', default=lambda self: fields.Date.today())
    r_particulars = fields.Text('Particulars')
    r_amount = fields.Float('Amount')
    r_base_amount = fields.Float('Base Amount')
    r_vat_amount = fields.Float('VAT Amount (12%)')
    r_vat_registered = fields.Boolean('VAT Registered')
    r_atc_1_amt = fields.Float('ATC 1', compute="r_get_amount_due", store=True)
    r_atc_1 = fields.Many2one('fmis.atc', 'ATC1')
    r_atc_1_rate = fields.Float(related='r_atc_1.tax_rate')
    r_atc_2_amt = fields.Float('ATC 2', compute="r__get_amount_due", store=True)
    r_atc_2 = fields.Many2one('fmis.atc', 'ATC2')
    r_atc_2_rate = fields.Float(related='r_atc_2.tax_rate')
    r_amount_due = fields.Float('Amount Due', compute="r_get_amount_due", store=True)


    def _get_default_values(self, fld):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)

        certified_a = None
        certified_b = None
        certified_c = None
        approved = None
        prepared_by = None
        certified_by = None
        if def_val:
            certified_a = def_val.cd_certified_1
            certified_b = def_val.cd_certified_2
            certified_c = def_val.cd_certified_3
            approved = def_val.cd_approved_by
            prepared_by = def_val.cd_prepared_by
            certified_by = def_val.cd_certified_correct

        if fld == 'c1':
            return certified_a
        if fld == 'c2':
            return certified_b
        if fld == 'c3':
            return certified_c
        if fld == 'approved':
            return approved
        if fld == 'prepared_by':
            return prepared_by
        if fld == 'certified_by':
            return certified_by


    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('fmis.disbursement')

        res = super(Disbursement, self).create(vals)

        return res

    @api.depends('obr_id')
    @api.onchange('obr_id')
    def onchange_obr_id(self):
        if self.obr_id:
            self.payee = self.obr_id.payee
            self.particulars = self.obr_id.purpose
            self.amount = self.obr_id.amount_total
        else:
            self.payee = None
            self.particulars = None
            self.amount = None

    @api.depends('amount', 'atc_1', 'atc_2', 'vat_registered')
    @api.onchange('amount')
    def _get_amount_due(self):
        for rec in self:
            if rec.vat_registered:
                rec.base_amount = rec.amount / 1.12
            else:
                rec.base_amount = rec.amount

            rec.vat_amount = rec.amount - rec.base_amount

            if rec.atc_1:
                rec.atc_1_amt = rec.base_amount * rec.atc_1.tax_rate / 100
            else:
                rec.atc_1_amt = 0

            if rec.atc_2:
                rec.atc_2_amt = rec.base_amount * rec.atc_2.tax_rate / 100
            else:
                rec.atc_2_amt = 0

            rec.amount_due = rec.amount - rec.atc_2_amt - rec.atc_1_amt - rec.vat_amount

    def confirm(self):
        if self.cheque_number.state != 'available':
            raise UserError(_('Cheque is not available'))
        self.cheque_number.write({'state': 'used'})
        self.state = 'check_print'

    def bir_forms(self):
        self.state = 'bir_forms'

    def cheque_release(self):

        self.state = 'cheque_release'

    def released(self):

        self.state = 'released'

    def action_form_2307(self):
        self.ensure_one()
        action = self.env.ref('fmis_lgu.form_2307_form_view_action').read()[0]
        wizard = self.env['fmis.form.2307'].new({'disbursement_id': self.id})
        wizard._onchange_disbursement()
        action['context'] = dict(self.env.context, **{
            'default_' + name: wizard[name] for name in (
                'date_from', 'date_to', 'payee_name', 'payee_tin', 'payee_address',
                'payee_zip', 'foreign_address', 'payor_name', 'payor_tin',
                'payor_address', 'payor_zip')
        })
        action['context']['default_disbursement_id'] = self.id
        return action

    def add_to_aa(self):
        grps = set(self.mapped('bank_id'))

        for grp in grps:
            vals = {
                'bank_id': grp.id,
                'date': fields.Date.today(),
            }
            rec_id = self.env['fmis.disbursement.advice'].create(vals)

            for rec in self.filtered(lambda rec: rec.bank_id.id == grp.id):
                rec.write({'advice_id': rec_id.id})

class DisbursementAdvice(models.Model):
    _name = "fmis.disbursement.advice"
    _description = "Advice on Local Cheque Disbursement"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _order = 'id desc'

    name = fields.Char('Name')
    bank_id = fields.Many2one('res.partner.bank', string="Bank")
    date = fields.Date('Date')
    disbursement_ids = fields.One2many('fmis.disbursement', 'advice_id')
    state = fields.Selection(selection=[('draft', 'Draft'),
                                        ('confirm', 'Confirmed'),
                                        ], string='Status', tracking=True, default="draft")
    total = fields.Float('Total', compute='_compute_total')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    municipal_accountant = fields.Char('Municipal Accountant', tracking=True, default=lambda self: self._get_default_values1())
    officer_in_charge = fields.Char('Officer in Charge', tracking=True, default=lambda self: self._get_default_values2())
    prepared_by = fields.Char('Prepared By', tracking=True, default=lambda self: self._get_default_values3())
    prepared_by_pos = fields.Char('Prepared By Position', tracking=True, default=lambda self: self._get_default_values4())
    delivered_by = fields.Char('Delivered By', tracking=True, default=lambda self: self._get_default_values5())
    delivered_by_pos = fields.Char('Delivered By Position', tracking=True, default=lambda self: self._get_default_values6())

    def _get_default_values1(self):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)
        if def_val:
            return def_val.municipal_accountant
        else:
            return False

    def _get_default_values2(self):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)
        if def_val:
            return def_val.officer_in_charge
        else:
            return False

    def _get_default_values3(self):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)
        if def_val:
            return def_val.prepared_by
        else:
            return False

    def _get_default_values4(self):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)
        if def_val:
            return def_val.prepared_by_pos
        else:
            return False

    def _get_default_values5(self):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)
        if def_val:
            return def_val.delivered_by
        else:
            return False

    def _get_default_values6(self):
        def_val = self.env['fmis.accounting.default.value'].search([('municipal_accountant','!=',False)], limit=1)
        if def_val:
            return def_val.delivered_by_pos
        else:
            return False


    def _compute_total(self):
        for rec in self:
            rec.total = sum(rec.disbursement_ids.mapped('amount_due'))

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('fmis.disbursement.advice')

        res = super(DisbursementAdvice, self).create(vals)

        return res

    def confirm(self):

        self.state = 'confirm'
