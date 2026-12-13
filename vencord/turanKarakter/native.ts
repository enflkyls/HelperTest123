import { IpcMainInvokeEvent } from "electron";

const routes = new Set(["/ping", "/config", "/event", "/ack"]);
const maxBodyBytes = 64 * 1024;
const timeoutMs = 15000;

export async function bridge(
    _: IpcMainInvokeEvent,
    port: number,
    token: string,
    path: string,
    body?: unknown
) {
    if (
        !Number.isInteger(port)
        || port < 1024
        || port > 65535
        || typeof token !== "string"
        || token.length < 32
        || token.length > 256
        || !routes.has(path)
    ) return { ok: false, status: 0, data: null };

    let serialized: string | undefined;
    if (body !== undefined) {
        try {
            serialized = JSON.stringify(body);
        } catch {
            return { ok: false, status: 0, data: null };
        }
        if (new TextEncoder().encode(serialized).byteLength > maxBodyBytes) {
            return { ok: false, status: 0, data: null };
        }
    }

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), timeoutMs);
    try {
        const res = await fetch(`http://127.0.0.1:${port}${path}`, {
            method: serialized === undefined ? "GET" : "POST",
            headers: { "Content-Type": "application/json", "X-Turan-Token": token },
            body: serialized,
            signal: controller.signal
        });
        const text = await res.text();
        if (new TextEncoder().encode(text).byteLength > maxBodyBytes) {
            return { ok: false, status: res.status, data: null };
        }
        let data: unknown = null;
        if (text) {
            try {
                data = JSON.parse(text);
            } catch {
                return { ok: false, status: res.status, data: null };
            }
        }
        return { ok: res.ok, status: res.status, data };
    } catch {
        return { ok: false, status: 0, data: null };
    } finally {
        clearTimeout(timeout);
    }
}
