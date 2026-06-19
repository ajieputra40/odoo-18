import json
import requests
import time
import math
import unicodedata
from odoo import models, api, fields, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class HrGreatDayConnector(models.Model):
    _name = "hr.greatday.connector"
    _description = "GreatDay HR Integration"

    def _gd_get_encode(self, value: str) -> str:
        result = ""
        for ch in value:
            code = ord(ch)
            if 0x80 <= code <= 0x7FF:
                result += chr(192 | (code >> 6))
                result += chr(128 | (code & 63))
            elif 0x800 <= code <= 0xFFFF:
                result += chr(224 | (code >> 12))
                result += chr(128 | ((code >> 6) & 63))
                result += chr(128 | (code & 63))
            else:
                result += ch
        return result

    def _gd_rotl(self, value, shift):
        return ((value << shift) | (value >> (32 - shift))) & 0xFFFFFFFF

    def _gd_f(self, t, b, c, d):
        if t == 0:
            return (b & c) ^ (~b & d)
        if t == 1 or t == 3:
            return b ^ c ^ d
        if t == 2:
            return (b & c) ^ (b & d) ^ (c & d)
        return 0

    def _gd_to_hex(self, value):
        result = ""
        for i in range(7, -1, -1):
            result += format((value >> (4 * i)) & 0xF, "x")
        return result

    def _gd_set_hash(self, value: str):
        value = self._gd_get_encode(value)
        keys = [1518500249, 1859775393, 2400959708, 3395469782]

        value += "\x80"
        blocks = math.ceil((len(value) / 4 + 2) / 16)
        message = []

        for i in range(blocks):
            block = []
            for j in range(16):
                idx = 64 * i + 4 * j

                def char_code(k):
                    return ord(value[k]) if k < len(value) else 0

                block.append(
                    (char_code(idx) << 24)
                    | (char_code(idx + 1) << 16)
                    | (char_code(idx + 2) << 8)
                    | char_code(idx + 3)
                )
            message.append(block)

        message[-1][14] = math.floor((8 * (len(value) - 1)) / (2 ** 32))
        message[-1][15] = (8 * (len(value) - 1)) & 0xFFFFFFFF

        h0 = 1732584193
        h1 = 4023233417
        h2 = 2562383102
        h3 = 271733878
        h4 = 3285377520

        for block in message:
            words = [0] * 80
            for i in range(16):
                words[i] = block[i]
            for i in range(16, 80):
                words[i] = self._gd_rotl(words[i - 3] ^ words[i - 8] ^ words[i - 14] ^ words[i - 16], 1)

            a, b, c, d, e_val = h0, h1, h2, h3, h4
            for i in range(80):
                t = i // 20
                temp = (
                    self._gd_rotl(a, 5)
                    + self._gd_f(t, b, c, d)
                    + e_val
                    + keys[t]
                    + words[i]
                ) & 0xFFFFFFFF

                e_val = d
                d = c
                c = self._gd_rotl(b, 30)
                b = a
                a = temp

            h0 = (h0 + a) & 0xFFFFFFFF
            h1 = (h1 + b) & 0xFFFFFFFF
            h2 = (h2 + c) & 0xFFFFFFFF
            h3 = (h3 + d) & 0xFFFFFFFF
            h4 = (h4 + e_val) & 0xFFFFFFFF

        return (
            self._gd_to_hex(h0)
            + self._gd_to_hex(h1)
            + self._gd_to_hex(h2)
            + self._gd_to_hex(h3)
            + self._gd_to_hex(h4)
        ).upper()

    def _gd_sort_recursive(self, obj):
        if isinstance(obj, list):
            return [self._gd_sort_recursive(item) for item in obj]
        if isinstance(obj, dict):
            return {key: self._gd_sort_recursive(obj[key]) for key in sorted(obj.keys())}
        return obj

    def _generate_x_gd_params(self, payload: dict, secret="5unf15hD4740N", rounds=7) -> str:
        payload = unicodedata.normalize("NFKC", json.dumps(payload))
        payload = json.loads(payload)
        sorted_body = self._gd_sort_recursive(payload)
        body_string = json.dumps(sorted_body, separators=(",", ":")).strip()
        reversed_secret = secret[::-1]

        result = self._gd_set_hash(body_string + reversed_secret)
        for _ in range(1, rounds):
            result = self._gd_set_hash(result + reversed_secret)
        return result

    def _request_with_retry(self, method, url, attempts=3, retry_delay=1, timeout=30, **kwargs):
        last_error = None
        response = None

        for attempt in range(1, attempts + 1):
            try:
                response = requests.request(method, url, timeout=timeout, **kwargs)
                return response
            except requests.exceptions.RequestException as exc:
                last_error = exc
                _logger.warning(
                    "GreatDay request failed on attempt %s/%s for %s: %s",
                    attempt,
                    attempts,
                    url,
                    exc,
                )
                if attempt < attempts:
                    time.sleep(retry_delay)

        raise UserError(
            _(
                "GreatDay connection failed after %(attempts)s attempts for %(url)s. "
                "Please check DNS/network or GreatDay base URL. Error: %(error)s"
            ) % {
                "attempts": attempts,
                "url": url,
                "error": last_error,
            }
        )

    def _get_base_url(self):
        icp = self.env["ir.config_parameter"].sudo()
        env = icp.get_param("gdh.env", "dev")
        if env == "prod":
            return icp.get_param("gdh.prod.url")
        return icp.get_param("gdh.dev.url")

    def _get_headers(self):
        icp = self.env["ir.config_parameter"].sudo()
        token = icp.get_param("gdh.token")
        _logger.error(f"tokentokentokentoken: {token}")


        if not token:
            token = self._refresh_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def _refresh_token(self):
        icp = self.env["ir.config_parameter"].sudo()
        base_url = self._get_base_url()

        payload = {
            "accessKey": icp.get_param("gdh.access.key"),
            "accessSecret": icp.get_param("gdh.access.secret")
        }

        auth_url = base_url.rstrip("/") + "/auth/login"
        headers = {
            "Content-Type": "application/json",
            "X-Gd-Params": self._generate_x_gd_params(payload),
        }
        resp = self._request_with_retry("post", auth_url, json=payload, headers=headers)

        if resp.status_code != 201:
            raise UserError(_("Failed to authenticate with GreatDayHR"))

        token = resp.json().get("access_token")
        icp.set_param("gdh.token", token)
        return token

    def send_transaction(self, employee, transaction_type, extra_data=None):
        if not employee.x_nik_karyawan:
            raise UserError(_("Employee does not have NIK registered for GreatDay"))

        base_url = self._get_base_url()
        url = base_url.rstrip("/") + "/employees/update"

        data = extra_data or {}
    
        data.update({
            "transactionType": transaction_type,
            "empNo": employee.x_nik_karyawan,
        })

        payload = [data]
        headers = self._get_headers()

        resp = self._request_with_retry("post", url, json=payload, headers=headers)

        log_vals = {
            "transaction_type": transaction_type,
            "employee_id": employee.id,
            "payload": json.dumps(payload),
            "response": resp.text,
            "status_code": str(resp.status_code),
            "workflow_model": employee._name,
            "workflow_res_id": employee.id,
        }
        
        if resp.status_code in (200, 201):
            log_vals["status_state"] = "success"
        else:
            log_vals["status_state"] = "failed"

        # Token expired? retry once
        if resp.status_code == 401:
            self._refresh_token()
            headers = self._get_headers()
            resp = self._request_with_retry("post", url, json=payload, headers=headers)
            log_vals["response"] = resp.text
            log_vals["status_code"] = str(resp.status_code)
            log_vals["status_state"] = "success" if resp.status_code in (200, 201) else "failed"

        # Log to model
        self.env["hr.greatday.log"].sudo().create(log_vals)

        if resp.status_code not in (200, 201):
            raise UserError(_(f"GreatDay API failed: {resp.text}"))

        return True
    

    def fetch_employees(self, page=0, limit=100):
        """
        Fetch paginated employees from GreatDayHR
        """
        base_url = self._get_base_url()
        url = base_url.rstrip("/") + "/employees"

        _logger.info("ssssssss")
        _logger.info(url)

        headers = self._get_headers()
        payload = {
            "page": page,
            "limit": limit,
            "empStatus":"active"
        }

        resp = self._request_with_retry("post", url, json=payload, headers=headers)

        # Retry once if token expired
        if resp.status_code == 401:
            self._refresh_token()
            headers = self._get_headers()
            resp = self._request_with_retry("post", url, json=payload, headers=headers)

        if resp.status_code not in (200, 201):
            raise UserError(_(f"❌ GreatDay API failed: {resp.text}"))

        data = resp.json()

        # Log API call
        self.env["hr.greatday.log"].sudo().create({
            "transaction_type": "GET_EMPLOYEES",
            "payload": json.dumps(payload),
            "response": resp.text,
            "status_code": str(resp.status_code),
            "status_state": "success",
        })

        _logger.info(f"✅ GreatDayHR: Page {page} fetched ({len(data.get('data', []))} employees)")
        return data
    

    def _parse_date(self, date_str):
        """
        Convert GreatDay ISO format date ➜ Python date
        Example input:
        "2024-02-20T00:00:00.000Z"
        "2023-10-01T00:00:00"
        or None
        """
        if not date_str:
            return False

        try:
            # Strip trailing Z if exists
            clean = date_str.replace("Z", "").split("T")[0]
            return fields.Date.from_string(clean)
        except Exception as e:
            _logger.warning(f"⚠️ Date parsing failed for {date_str}: {e}")
            return False
