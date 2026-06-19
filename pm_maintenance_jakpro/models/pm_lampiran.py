# -*- coding: utf-8 -*-
from odoo import models, fields

LAMPIRAN_GROUPS_DEFAULT = [
    ("mobilisasi", "Mobilisasi Peralatan Kerja dan Tenaga Kerja"),
    ("toolbox_meeting", "Toolbox Meeting"),
    ("pemasangan_pagar", "Pemasangan Pagar Sementara (Hoarding) dan Traffic Cone"),
    ("pembukaan_tutup_mh", "Pekerjaan Pembukaan Tutup MH"),
    ("penarikan_kabel", "Pekerjaan Penarikan Kabel Operator SJUT pada MH"),
    ("pembersihan_area", "Pekerjaan Pembersihan Area Kerja di Dalam MH"),
    ("kondisi_ruas_jalan", "Kondisi Ruas Jalan Sebelum/Setelah Pekerjaan"),
]

# (Optional) suggested sub-descriptions per group for UI hints
LAMPIRAN_SUGGESTIONS = {
    "mobilisasi": [
        "Pengangkutan Alat Kerja",
        "Mobilisasi"
    ],
    "toolbox_meeting": [
        "Toolbox meeting PT. HUP",
        "Toolbox meeting Operator"
    ],
    "pemasangan_pagar": [
        "Pemasangan Hoarding , Traffic Cone , katrol, pengaitan kunci tutup",
        "Pemasangan Hoarding , Traffic Cone , katrol, pengaitan kunci tutup"
    ],
    "pembukaan_tutup_mh": [
        "Peletakan Tutup (tim, tools lengkap, APD dipakai dan lengkap)",
        "Peletakan Tutup"
    ],
    "penarikan_kabel": [
        "Kondisi existing di dalam MH",
        "Jalur Pipa & Warna Slot Pipa Sebelum Penarikan",
        "Jalur Pipa & Warna Slot Pipa Sesudah Penarikan",
        "Pengupasan outer pipa Macroduct (jika ada)",
        "Gulungan kabel slack fiber optic 10 meter (jika ada)",
        "Peletakan Joint closure di hanger (jika ada)"
    ],
    "pembersihan_area": [
        "Pembersihan Area Kerja Sebelum Penarikan",
        "Pembersihan Area Kerja Sebelum Penarikan",
        "Pembersihan Area Kerja Sesudah Penarikan"
    ],
    "kondisi_ruas_jalan": [
        "Pemantauan Kondisi Jalan Sebelum Pekerjaan (ada posisi MH) – sisi Barat",
        "Pemantauan Kondisi Jalan Setelah Pekerjaan (ada posisi MH) – sisi Barat"
    ]
}

class PMLampiranGroup(models.Model):
    _name = "pm.lampiran.group"
    _description = "PM Lampiran - Group"
    _order = "sequence, id"

    task_id = fields.Many2one("pm.task", required=True, ondelete="cascade")
    key = fields.Selection(LAMPIRAN_GROUPS_DEFAULT, string="Key", required=True)
    name = fields.Char(string="Title", required=True)
    sequence = fields.Integer(default=10)
    line_ids = fields.One2many("pm.lampiran.image", "group_id", string="Images")

class PMLampiranImage(models.Model):
    _name = "pm.lampiran.image"
    _description = "PM Lampiran - Image Item"
    _order = "group_id, id"

    group_id = fields.Many2one("pm.lampiran.group", required=True, ondelete="cascade")
    description = fields.Char(string="Description", required=True, help="Short remark to identify this item.")
    image = fields.Image(required=True, max_width=1920, max_height=1920)
    remark = fields.Text(string="Remark", required=True)
