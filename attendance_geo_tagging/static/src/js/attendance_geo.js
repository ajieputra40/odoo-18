import { jsonrpc } from "@web/core/network/rpc";
import { showError } from "@web/core/errors/error_dialogs";
import { patch } from "@web/core/utils/patch";
import { CheckInOut } from "@hr_attendance/components/check_in_out/check_in_out";
import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

// const _origSignInOut = CheckInOut.prototype.signInOut;

// async function getPosition() {
//     return new Promise((resolve, reject) => {
//         if (!navigator.geolocation) return reject(new Error("No geolocation API"));
//         navigator.geolocation.getCurrentPosition(resolve, reject, {
//             enableHighAccuracy: true,
//             timeout: 10000,
//             maximumAge: 0,
//         });
//     });
// }

// patch(CheckInOut.prototype, {
//     setup() {
//         super.setup();
//         console.log('234234')
//     },

//     async signInOut(...args) {
//         console.log('234234234234')
//         try {
//             const pos = await getPosition();
//             const res = await jsonrpc("/attendance/geo/validate", {
//                 latitude: pos.coords.latitude,
//                 longitude: pos.coords.longitude,
//             });
//             if (!res.allow) {
//                 showError({ title: "Check-in blocked", message: res.message || "Outside allowed zone." });
//                 return; // stop here
//             }
//         } catch (e) {
//             showError({ title: "Location error", message: "Unable to get/validate your position." });
//             return; // stop here on failure
//         }
//         // allowed -> proceed with the original behavior
//         return _origSignInOut.apply(this, args);
//     },
// });

export class CurrentLocation extends Component {
    setup() {
        this.state = useState({
            loading: false,
        });
        this.orm = useService("orm");
        this.action = useService("action");

        this.companyId = this.props.action.context.active_id;
        this.getLocation();
        debugger
    }

    async getLocation() {
        if (!navigator.geolocation) {
            alert("Geolocation is not supported by your browser.");
            this.redirectToForm();
            return;
        }

        this.state.loading = true;

        navigator.geolocation.getCurrentPosition(
            async (position) => {
                const lat = position.coords.latitude;
                const lon = position.coords.longitude;

                try {
                    await this.orm.call(
                        'res.company',
                        'update_coordinates',
                        [[this.companyId], lat, lon],
                        { context: this.env.context }
                    );

                    alert(`Location updated successfully`);
                } catch (e) {
                    alert("Failed to update location on server.");
                } finally {
                    this.state.loading = false;
                    this.redirectToForm();
                }
            },
            async (error) => {
                alert(`Error getting location: ${error.message}`);
                this.state.loading = false;
                this.redirectToForm();
            }
        );
    }

    redirectToForm() {
        this.env.config.historyBack();
    }
        
}

CurrentLocation.template = "attendance_location_validator.CurrentLocationTemplate";

registry.category("actions").add("attendance_location_validator.current_location_action", CurrentLocation);

