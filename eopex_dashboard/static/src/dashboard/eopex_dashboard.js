/** @odoo-module **/

import { Component, onMounted, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";
import { WebClient } from "@web/webclient/webclient";

export class EopexDashboard extends Component {
    static template = "eopex_dashboard.Main";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            data: null,
        });

        onWillStart(async () => {
            this.state.data = await this.orm.call("hr.employee", "get_eopex_dashboard_data", []);
        });
    }

    openMyRequests() {
        this.action.doAction("aventis_e_opex.action_aventis_opex_field_request");
    }

    openSettlement() {
        this.action.doAction("aventis_e_opex.action_aventis_opex_field_settlement");
    }

    openNotifications() {
        this.action.doAction("aventis_e_opex.action_aventis_opex_field_notification");
    }

    openAllRequests() {
        this.action.doAction("aventis_e_opex.action_aventis_opex_request_history_admin");
    }

    openAdminQueue() {
        this.action.doAction("aventis_e_opex.action_aventis_opex_request_admin");
    }

    openL2Queue() {
        this.action.doAction("aventis_e_opex.action_aventis_opex_request_l2");
    }
}

registry.category("actions").add("eopex_dashboard.main", EopexDashboard);

patch(WebClient.prototype, {
    setup() {
        super.setup();
        this.action = useService("action");
        onMounted(async () => {
            const redirected = sessionStorage.getItem("eopex_dashboard_opened");
            const hash = window.location.hash || "";
            const hasExplicitNavigation = hash.includes("action=") || hash.includes("menu_id=");
            const isEopexUser = await user.hasGroup("aventis_e_opex.group_aventis_e_opex_field_team")
                || await user.hasGroup("aventis_e_opex.group_aventis_e_opex_admin")
                || await user.hasGroup("aventis_e_opex.group_aventis_e_opex_l2");

            if (!isEopexUser || redirected || hasExplicitNavigation) {
                return;
            }

            sessionStorage.setItem("eopex_dashboard_opened", "1");
            await this.action.doAction("eopex_dashboard.action_eopex_dashboard");
        });
    },
});
