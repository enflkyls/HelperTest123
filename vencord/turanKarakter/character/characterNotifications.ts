import { sendMessage } from "@utils/discord";
import { UserStore } from "@webpack/common";
import { MessageLike, getBoosterStatus, isCharacterApplicationChannel, parseApplicationName } from "./characterDetector";
import { getBridgeConfig, postEvent } from "../bridge/client";
import { BridgeAction, BridgeConfig } from "../bridge/protocol";
import { logBridgeIssue } from "../utils/logger";

const seenMessages = new Set<string>();

async function dispatchNotifications(
    actions: BridgeAction[],
    config: BridgeConfig
): Promise<void> {
    for (const action of actions) {
        if (
            action.type !== "send_message"
            || action.channel_id !== config.notification_channel_id
            || action.content.length < 1
            || action.content.length > 2000
        ) continue;
        try {
            await sendMessage(
                action.channel_id,
                { content: action.content },
                true,
                { allowedMentions: { parse: [], replied_user: false } }
            );
        } catch {
            logBridgeIssue("A character notification failed to send.");
        }
    }
}

export async function handleCharacterMessage(
    message: MessageLike,
    guildId: string,
    port: number,
    token: string
): Promise<void> {
    if (
        !message?.id
        || !message.author?.id
        || message.author.id === UserStore.getCurrentUser()?.id
        || seenMessages.has(message.id)
    ) return;
    const config = await getBridgeConfig(port, token);
    if (!isCharacterApplicationChannel(config, guildId, message.channel_id)) return;
    const application = parseApplicationName(message);
    if (!application) return;

    seenMessages.add(message.id);
    const isBoosting = config.features.booster_check
        ? getBoosterStatus(config, guildId, message.author.id)
        : null;
    const actions = await postEvent(port, token, {
        type: "character_application",
        guild_id: guildId,
        channel_id: message.channel_id,
        user_id: message.author.id,
        message_id: message.id,
        name: application.name,
        age: application.age,
        is_boosting: isBoosting
    });
    await dispatchNotifications(actions, config);
}

export function clearCharacterState(): void {
    seenMessages.clear();
}
