# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.tools import html_escape

SITE_MAINTENANCE_CATEGORIES = [
    ("menara", "Menara"),
    ("panel_kwh", "Panel KWH"),
    ("km_kwh_error", "Kilo Meter KWH (Error)"),
    ("open_panel_kwh", "Open Pannel KWH"),
    ("acpdb", "ACPDB"),
    ("open_acpdb", "Open ACPDB"),
    ("r_n", "R N"),
    ("s_n", "S N"),
    ("t_n", "T N"),
    ("r_s", "R S"),
    ("r_t", "R T"),
    ("s_t", "S T"),
    ("g_n", "G N"),
    ("diagram_wiring", "Diagram Wirring"),
    ("busbar_ground", "Busbar Ground"),
    ("pengukuran_busbar_ground", "Pengukuran Busbar Ground"),
    ("rack_rectifier", "Rack Rectifier"),
    ("view_rack_outdoor", "View Rack Outdor"),
    ("mcb", "MCB"),
    ("arrester_na", "Arester NA"),
    ("kabel_tray_1", "Kabel Tray 1"),
    ("kabel_tray_2", "Kabel Tray 2"),
    ("pondasi_tower", "Pondasi Tower"),
    ("lampu_penerangan", "Lampu Penerangan"),
    ("akses_jalan_1", "Akses Jalan 1"),
    ("akses_jalan_2", "Akses Jalan 2"),
    ("view_area_site", "View Area Site"),
    ("view_depan_site", "View Depan Site"),
    ("hse_1", "HSE 1"),
    ("hse_2", "HSE 2"),
    ("penangkal_petir", "Penangkal Petir"),
    ("panoramic_0", "Panoramic 0°"),
    ("panoramic_30", "Panoramic 30°"),
    ("panoramic_60", "Panoramic 60°"),
    ("panoramic_90", "Panoramic 90°"),
    ("panoramic_120", "Panoramic 120°"),
    ("panoramic_150", "Panoramic 150°"),
    ("panoramic_180", "Panoramic 180°"),
    ("panoramic_210", "Panoramic 210°"),
    ("panoramic_240", "Panoramic 240°"),
    ("panoramic_270", "Panoramic 270°"),
    ("panoramic_300", "Panoramic 300°"),
    ("panoramic_330", "Panoramic 330°"),
    ("panoramic_360", "Panoramic 360°"),
    ("busbar_box_control", "Busbar Box Control"),
    ("pengukuran_busbar_box_control", "Pengukuran Busbar Box Control"),
]

class PMTaskImage(models.Model):
    _name = "pm.task.image"
    _description = "PM Task Image (Site Maintenance)"
    _order = "create_date desc, id desc"

    task_id = fields.Many2one("pm.task", required=True, ondelete="cascade")
    category = fields.Selection(SITE_MAINTENANCE_CATEGORIES, string="Category", required=True)
    image = fields.Image(required=True, max_width=1920, max_height=1920)
    remark = fields.Text(string="Remark")
    geo_lat = fields.Float(string="Latitude")
    geo_long = fields.Float(string="Longitude")
    capture_time = fields.Datetime(string="Capture Time", default=lambda self: fields.Datetime.now())
