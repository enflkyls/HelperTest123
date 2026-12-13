import { PluginNative } from "@utils/types";
import { BridgeAction, BridgeConfig, BridgeResult } from "./protocol";

const Native = VencordNative.pluginHelpers.TuranKarakterKontrol as PluginNative<typeof import("../native")>;

export async function bridgeRequest(
    port: number,
    token: string,
    path: "/ping" | "/config" | "/event" | "/ack",
    body?: unknown
): Promise<BridgeResult> {
    const result = await Native.bridge(port, token, path, body);
    if (!result.ok) throw new Error(`Yerel bağlantı isteği başarısız oldu (${result.status}).`);
    return result;
}

export async function getBridgeConfig(port: number, token: string): Promise<BridgeConfig> {
    const result = await bridgeRequest(port, token, "/config");
    const value = result.data as BridgeConfig;
    if (
        !value
        || typeof value.guild_id !== "string"
        || typeof value.ticket_category_id !== "string"
        || typeof value.notification_channel_id !== "string"
        || !value.features
    ) {
        throw new Error("Yerel bağlantı geçersiz ayar bilgisi döndürdü.");
    }
    return value;
}

export async function postEvent(port: number, token: string, event: unknown): Promise<BridgeAction[]> {
    const result = await bridgeRequest(port, token, "/event", event);
    const actions = (result.data as { actions?: unknown })?.actions;
    if (!Array.isArray(actions)) throw new Error("Yerel bağlantı geçersiz işlem bilgisi döndürdü.");
    return actions.filter((action): action is BridgeAction =>
        Boolean(action)
        && typeof action === "object"
        && (action as BridgeAction).type === "send_message"
        && typeof (action as BridgeAction).channel_id === "string"
        && typeof (action as BridgeAction).content === "string"
        && (!(action as BridgeAction).action_id || typeof (action as BridgeAction).action_id === "string")
    );
}

export async function acknowledgeAction(
    port: number,
    token: string,
    actionId: string,
    success: boolean,
    error = ""
): Promise<void> {
    await bridgeRequest(port, token, "/ack", {
        action_id: actionId,
        success,
        error: error.slice(0, 160)
    });
}
