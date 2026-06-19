/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { onWillStart, useState } from "@odoo/owl";
import { HomeMenu } from "@ica_web_responsive/webclient/home_menu/home_menu";

patch(HomeMenu.prototype, {
    setup() {
        super.setup(...arguments);
        this.orm = useService("orm");
        this.aventisMenuBadges = useState({});
        onWillStart(async () => {
            const counts = await this.orm.call("aventis.opex.request", "get_menu_badges", [], {});
            Object.assign(this.aventisMenuBadges, counts || {});
        });
    },

    getAventisMenuBadge(app) {
        return this.aventisMenuBadges[app.xmlid] || 0;
    },
});
