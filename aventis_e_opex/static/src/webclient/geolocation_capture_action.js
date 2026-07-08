/** @odoo-module **/

import { registry } from "@web/core/registry";

async function getCurrentPosition() {
    return await new Promise((resolve, reject) => {
        if (!navigator.geolocation) {
            reject(new Error("Browser tidak mendukung geolocation."));
            return;
        }
        navigator.geolocation.getCurrentPosition(
            (position) => resolve(position),
            (error) => reject(error),
            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 0,
            }
        );
    });
}

registry.category("actions").add("aventis_e_opex_capture_geolocation", async (env, action) => {
    const params = action.params || {};
    const model = params.model;
    const resId = params.res_id;
    const latitudeField = params.latitude_field;
    const longitudeField = params.longitude_field;
    const datetimeField = params.datetime_field;
    const label = params.label || "lokasi";
    const nextMethod = params.next_method;

    if (!model || !resId || !latitudeField || !longitudeField) {
        env.services.notification.add("Parameter capture lokasi tidak valid.", { type: "danger" });
        return false;
    }

    try {
        const pos = await getCurrentPosition();
        const values = {
            [latitudeField]: Number(pos.coords.latitude.toFixed(6)),
            [longitudeField]: Number(pos.coords.longitude.toFixed(6)),
        };
        if (datetimeField) {
            values[datetimeField] = new Date().toISOString().slice(0, 19).replace("T", " ");
        }

        await env.services.orm.write(model, [resId], values);

        if (nextMethod) {
            await env.services.orm.call(model, nextMethod, [[resId]], {});
        }

        env.services.notification.add(`Berhasil capture ${label}.`, { type: "success" });
        await env.services.action.doAction({ type: "ir.actions.client", tag: "reload" });
    } catch (err) {
        let message = "Gagal capture lokasi.";
        if (err && typeof err.code !== "undefined") {
            if (err.code === 1) message = "Izin lokasi ditolak. Silakan izinkan akses lokasi di browser.";
            if (err.code === 2) message = "Lokasi tidak tersedia. Pastikan GPS atau location service aktif.";
            if (err.code === 3) message = "Permintaan lokasi timeout. Silakan coba lagi.";
        } else if (err && err.data && err.data.message) {
            message = err.data.message;
        } else if (err && err.message && err.message !== "Odoo Server Error") {
            message = err.message;
        }
        env.services.notification.add(message, { type: "danger" });
    }
    return false;
});
