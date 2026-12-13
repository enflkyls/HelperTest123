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
        logBridgeIssue("Python uygulamasına bağlanılamadı; bağlantı yeniden denenecek.")
    );
}

export default definePlugin({
    name: "TuranKarakterKontrol",
    description: "Yapılandırılmış Discord olaylarını yerel Turan Oto Yardım uygulamasına iletir.",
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
                    logBridgeIssue("Karakter başvuru mesajı incelenemedi.")
                );
            }
        }
    }
});
