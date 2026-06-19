# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)

class AccountJournal(models.Model):
    _inherit = "account.journal"

    sequence_id = fields.Many2one(
        'ir.sequence', string='Entry Sequence', required=True, copy=False,
        help="Numbering of journal entries for this journal.",
    )
    sequence_number_next = fields.Integer(
        string='Next Number',
        help='Next sequence number for the next entry.',
        compute='_compute_seq_number_next',
        inverse='_inverse_seq_number_next'
    )
    refund_sequence_id = fields.Many2one(
        'ir.sequence', string='Credit Note Entry Sequence', copy=False,
        help="Numbering of credit note entries for this journal.",
    )
    refund_sequence_number_next = fields.Integer(
        string='Credit Notes Next Number',
        help='Next number for the next credit note.',
        compute='_compute_refund_seq_number_next',
        inverse='_inverse_refund_seq_number_next'
    )

    @api.depends('sequence_id.use_date_range', 'sequence_id.number_next_actual')
    def _compute_seq_number_next(self):
        for journal in self:
            if journal.sequence_id:
                sequence = journal.sequence_id._get_current_sequence()
                journal.sequence_number_next = sequence.number_next_actual
            else:
                journal.sequence_number_next = 1

    def _inverse_seq_number_next(self):
        for journal in self:
            if journal.sequence_id and journal.sequence_number_next:
                sequence = journal.sequence_id._get_current_sequence()
                sequence.sudo().number_next = journal.sequence_number_next

    @api.depends('refund_sequence_id.use_date_range', 'refund_sequence_id.number_next_actual', 'refund_sequence')
    def _compute_refund_seq_number_next(self):
        for journal in self:
            has_refund_flag = hasattr(journal, 'refund_sequence') and journal.refund_sequence
            if journal.refund_sequence_id and has_refund_flag:
                sequence = journal.refund_sequence_id._get_current_sequence()
                journal.refund_sequence_number_next = sequence.number_next_actual
            else:
                journal.refund_sequence_number_next = 1

    def _inverse_refund_seq_number_next(self):
        for journal in self:
            has_refund_flag = hasattr(journal, 'refund_sequence') and journal.refund_sequence
            if journal.refund_sequence_id and has_refund_flag and journal.refund_sequence_number_next:
                sequence = journal.refund_sequence_id._get_current_sequence()
                sequence.sudo().number_next = journal.refund_sequence_number_next

    @api.constrains("refund_sequence_id", "sequence_id")
    def _check_journal_sequence(self):
        for journal in self:
            if journal.refund_sequence_id and journal.sequence_id and journal.refund_sequence_id == journal.sequence_id:
                raise ValidationError(_("On journal '%s', the same sequence is used as Entry Sequence and Credit Note Entry Sequence.") % journal.display_name)
            if journal.sequence_id and not journal.sequence_id.company_id:
                raise ValidationError(_("The company is not set on sequence '%s' configured on journal '%s'.") % (journal.sequence_id.display_name, journal.display_name))
            if journal.refund_sequence_id and not journal.refund_sequence_id.company_id:
                raise ValidationError(_("The company is not set on sequence '%s' configured as credit note sequence of journal '%s'.") % (journal.refund_sequence_id.display_name, journal.display_name))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("sequence_id"):
                vals["sequence_id"] = self._create_sequence(vals).id

            j_type = vals.get("type") or vals.get("journal_type") or "general"
            refund_flag = vals.get("refund_sequence") if "refund_sequence" in vals else False

            if j_type in ("sale", "purchase") and refund_flag and not vals.get("refund_sequence_id"):
                vals["refund_sequence_id"] = self._create_sequence(vals, refund=True).id

        return super(AccountJournal, self).create(vals_list)

    @api.model
    def _prepare_sequence(self, vals, refund=False):
        code = (vals.get("code") or "JRN").upper()   # NOTE: fallback 'JRN' to avoid empty prefix
        prefix = "%s%s/%%(range_year)s/" % ("R" if refund else "", code)
        return {
            "name": "%s %s" % (vals.get("name", _("Sequence")), ( _("Refund") + " ") if refund else ""),
            "company_id": vals.get("company_id") or self.env.company.id,
            "implementation": "no_gap",
            "prefix": prefix,
            "padding": 4,
            "use_date_range": True,
        }

    @api.model
    def _create_sequence(self, vals, refund=False):
        seq_vals = self._prepare_sequence(vals, refund=refund)
        return self.env["ir.sequence"].sudo().create(seq_vals)
