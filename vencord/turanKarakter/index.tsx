import definePlugin from "@utils/types";
import { Channel } from "@vencord/discord-types";
import { settings } from "./config/settings";
import { clearCharacterState, handleCharacterMessage } from "./character/characterNotifications";
import { clearTicketState, onChannelCreate, onTicketMessage } from "./ticket/buyrunManager";
import { bridgeRequest } from "./bridge/client";
import { logBridgeIssue } from "./utils/logger";

let pingTimer: ReturnType<typeof setInterval> | undefined;

function pingBridge(): void {
    const { port, token } = settings.store;
    void bridgeRequest(port, token, "/ping").catch(() =>
        logBridgeIssue("Python bridge is unavailable; the next heartbeat will retry.")
    );
}

export default definePlugin({
    name: "TuranKarakterKontrol",
    description: "Reports configured Discord events to the local Turan Oto Yardim application.",
    authors: [{ name: "Emirhan", id: 0n }],
    settings,

    start() {
        clearTicketState();
        clearCharacterState();
        pingBridge();
        pingTimer = setInterval(pingBridge, 5000);
    },

    stop() {
        if (pingTimer) clearInterval(pingTimer);
        pingTimer = undefined;
        clearTicketState();
        clearCharacterState();
    },

    flux: {
        CHANNEL_CREATE({ channel }: { channel: Channel; }) {
            onChannelCreate(channel);
        },

        MESSAGE_CREATE({
            message,
            guildId,
            optimistic
        }: {
            message: Parameters<typeof onTicketMessage>[0];
            guildId?: string | null;
            optimistic?: boolean;
        }) {
            if (optimistic || !message?.author?.id) return;
            onTicketMessage(message, guildId);
            if (guildId) {
                const { port, token } = settings.store;
                void handleCharacterMessage(message, guildId, port, token).catch(() =>
                    logBridgeIssue("Could not process a character application message.")
                );
            }
        }
    }
});
