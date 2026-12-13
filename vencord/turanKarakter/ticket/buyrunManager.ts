import { sendMessage } from "@utils/discord";
import { Channel, Message } from "@vencord/discord-types";
import { GuildMemberStore, RestAPI } from "@webpack/common";
import { acknowledgeAction, getBridgeConfig, postEvent } from "../bridge/client";
import { settings } from "../config/settings";
import { BridgeAction, BridgeConfig } from "../bridge/protocol";
import { MessageLike } from "../character/characterDetector";
import { logBridgeIssue } from "../utils/logger";

type ChannelLike = Channel & {
    parent_id?: string | null;
    owner_id?: string | null;
};

const pendingChannels = new Map<string, string>();
const inFlightChannels = new Set<string>();
const completedChannels = new Set<string>();
const retryChannels = new Map<string, string>();

function validId(value: unknown): value is string {
    return typeof value === "string" && /^[0-9]{15,22}$/.test(value);
}

async function memberRoles(guildId: string, userId: string): Promise<string[] | null> {
    const cached = GuildMemberStore.getMember(guildId, userId);
    if (cached) return cached.roles;

    const response = await RestAPI.get({ url: `/guilds/${guildId}/members/${userId}` });
    const body = response.body as { roles?: unknown } | undefined;
    return body && Array.isArray(body.roles) && body.roles.every(role => typeof role === "string")
        ? body.roles
        : null;
}

function messageMentionsRole(message: Message, roleId: string): boolean {
    if (message.mentionRoles.includes(roleId)) return true;
    const mention = `<@&${roleId}>`;
    const parts = [message.content ?? ""];
    for (const embed of message.embeds ?? []) {
        parts.push(embed.author?.name ?? "");
        parts.push(embed.rawTitle ?? "", embed.rawDescription ?? "");
        parts.push(embed.footer?.text ?? "");
        for (const field of embed.fields ?? []) {
            parts.push(field.rawName ?? "", field.rawValue ?? "");
        }
    }
    return parts.some(part => part.includes(mention));
}

async function inspectHistory(channelId: string, guildId: string, config: BridgeConfig) {
    const response = await RestAPI.get({
        url: `/channels/${channelId}/messages?limit=100`
    });
    const messages = response.body as Message[] | undefined;
    if (!Array.isArray(messages)) {
        return {
            history_complete: false,
            role_mentioned: false,
            staff_replied: null,
            requester_id: null
        };
    }

    const roleMentioned = messages.some(message =>
        messageMentionsRole(message, config.required_role_id)
    );
    if (messages.length >= 100) {
        return {
            history_complete: false,
            role_mentioned: roleMentioned,
            staff_replied: null,
            requester_id: null
        };
    }

    const authors = [...new Set(messages.map(message => message.author?.id).filter(validId))];
    if (authors.length > 25) {
        return {
            history_complete: false,
            role_mentioned: roleMentioned,
            staff_replied: null,
            requester_id: null
        };
    }

    const rolesByAuthor = new Map<string, string[]>();
    for (const authorId of authors) {
        const roles = await memberRoles(guildId, authorId);
        if (!roles) {
            return {
                history_complete: false,
                role_mentioned: roleMentioned,
                staff_replied: null,
                requester_id: null
            };
        }
        rolesByAuthor.set(authorId, roles);
    }

    const staffReplied = authors.some(authorId =>
        rolesByAuthor.get(authorId)?.includes(config.required_role_id)
    );
    const ordered = [...messages].sort((left, right) =>
        BigInt(left.id) < BigInt(right.id) ? -1 : BigInt(left.id) > BigInt(right.id) ? 1 : 0
    );
    const requesterId = ordered
        .find(message => {
            const authorId = message.author?.id;
            return message.author?.bot !== true
                && validId(authorId)
                && !rolesByAuthor.get(authorId)?.includes(config.required_role_id);
        })
        ?.author?.id ?? null;

    return {
        history_complete: true,
        role_mentioned: roleMentioned,
        staff_replied: staffReplied,
        requester_id: requesterId
    };
}

function completeTicket(channelId: string): void {
    completedChannels.add(channelId);
    pendingChannels.delete(channelId);
    if (completedChannels.size > 500) {
        const oldest = completedChannels.values().next().value;
        if (oldest) completedChannels.delete(oldest);
    }
}

async function dispatchActions(
    actions: BridgeAction[],
    config: BridgeConfig,
    port: number,
    token: string,
    ticketChannelId: string
): Promise<void> {
    for (const action of actions) {
        if (
            action.type !== "send_message"
            || !validId(action.channel_id)
            || action.content.length < 1
            || action.content.length > 2000
        ) continue;

        const isTicketAction = Boolean(action.action_id);
        const targetIsAllowed = isTicketAction
            ? action.channel_id === ticketChannelId
            : action.channel_id === config.notification_channel_id;
        if (!targetIsAllowed) continue;

        try {
            await sendMessage(
                action.channel_id,
                { content: action.content },
                true,
                { allowedMentions: { parse: [], replied_user: false } }
            );
            if (action.action_id) {
                await acknowledgeAction(port, token, action.action_id, true);
            }
        } catch {
            if (action.action_id) {
                try {
                    await acknowledgeAction(port, token, action.action_id, false, "client_send_failed");
                } catch {
                    logBridgeIssue("Başarısız mesaj gönderimi yerel uygulamaya bildirilemedi.");
                }
            }
            logBridgeIssue("Discord istemcisinden mesaj gönderilemedi.");
        }
    }
}

async function runTicket(channelId: string, guildId: string, ownerId?: string | null): Promise<void> {
    if (inFlightChannels.has(channelId) || completedChannels.has(channelId)) return;
    inFlightChannels.add(channelId);
    try {
        const { port, token } = settings.store;
        const config = await getBridgeConfig(port, token);
        if (config.guild_id !== guildId || pendingChannels.get(channelId) !== config.ticket_category_id) {
            pendingChannels.delete(channelId);
            return;
        }
        if (
            !config.features.ticket_automation
            || !config.features.buyrun_message
            || !config.buyrun_enabled
            || !config.required_role_id
        ) {
            pendingChannels.delete(channelId);
            return;
        }

        const history = await inspectHistory(channelId, guildId, config);
        if (history.staff_replied === true) {
            completeTicket(channelId);
            return;
        }
        if (!history.role_mentioned) return;

        const requesterId = ownerId && validId(ownerId) ? ownerId : history.requester_id;
        const actions = await postEvent(port, token, {
            type: "ticket_open",
            guild_id: guildId,
            channel_id: channelId,
            category_id: pendingChannels.get(channelId),
            requester_id: requesterId,
            role_mentioned: history.role_mentioned,
            history_complete: history.history_complete,
            staff_replied: history.staff_replied
        });
        await dispatchActions(actions, config, port, token, channelId);
        if (history.history_complete && requesterId) {
            completeTicket(channelId);
        }
    } finally {
        inFlightChannels.delete(channelId);
        const retryGuild = retryChannels.get(channelId);
        if (retryGuild) {
            retryChannels.delete(channelId);
            if (!completedChannels.has(channelId)) {
                setTimeout(() => {
                    void runTicket(channelId, retryGuild).catch(() =>
                        logBridgeIssue("Destek bileti geçmişi yeniden incelenemedi.")
                    );
                }, 0);
            }
        }
    }
}

export function onChannelCreate(channel: ChannelLike): void {
    if (!validId(channel.id) || !validId(channel.guild_id) || !validId(channel.parent_id)) return;
    pendingChannels.set(channel.id, channel.parent_id);
    void runTicket(channel.id, channel.guild_id, channel.owner_id).catch(() =>
        logBridgeIssue("Yeni kanal incelenemedi.")
    );
}

export function onTicketMessage(message: MessageLike, guildId: string | null | undefined): void {
    const categoryId = pendingChannels.get(message.channel_id);
    if (!categoryId || completedChannels.has(message.channel_id)) return;
    if (!guildId || !validId(guildId)) return;
    if (inFlightChannels.has(message.channel_id)) {
        retryChannels.set(message.channel_id, guildId);
        return;
    }
    void runTicket(message.channel_id, guildId).catch(() =>
        logBridgeIssue("Destek bileti mesajı işlenemedi.")
    );
}

export function clearTicketState(): void {
    pendingChannels.clear();
    inFlightChannels.clear();
    completedChannels.clear();
    retryChannels.clear();
}
