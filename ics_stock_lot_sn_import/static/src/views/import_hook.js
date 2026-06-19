/** @odoo-module **/

import { useService } from "@web/core/utils/hooks";

const { onWillStart, useComponent } = owl;

export function useImportButton() {
    const component = useComponent();
    const user = useService("user");
    const action = useService("action");
    

    component.onClickImport = () => {
        action.doAction({
            name: "Import",
            type: "ir.actions.act_window",
            res_model: "operations.import.wizard",
            target: "new",
            views: [[false, "form"]],
        });
    };
}
