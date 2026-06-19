# -*- coding: utf-8 -*-
{
    "name": "GreatDayHR Letter Template Registry",
    "version": "1.0",
    "summary": "Store and manage GreatDayHR Document Template Codes",
    "description": "Addon to store GD letter template codes to be used when pushing transactions to GreatDayHR",
    "author": "Your Name",
    "license": "LGPL-3",
    "depends": ["base"],
    "data": [
        "security/ir.model.access.csv",
        "views/gd_letter_template_views.xml",
    ],
    "installable": True,
    "application": False,
}