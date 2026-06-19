/** @odoo-module **/

import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { useImportButton } from "@ics_stock_lot_sn_import/views/import_hook";
import { ListController } from "@web/views/list/list_controller";
import { listView } from "@web/views/list/list_view";

export class ImportLotListController extends ListController {
    setup() {
        super.setup();
        useImportButton();
    }
}

registry.category("views").add("import_lot_sn_list", {
    ...listView,
    Controller: ImportLotListController,
    buttonTemplate: "ImportLotListView.buttons",
});

