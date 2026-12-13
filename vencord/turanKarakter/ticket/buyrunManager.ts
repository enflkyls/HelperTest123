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

async function inspectHistory(channelId: string, guildId: string, config: BridgeConfig) {
    const response = await RestAPI.get({
        url: `/channels/${channelId}/messages?limit=100`
    });
    const messages = response.body as Message[] | undefined;
    if (!Array.isArray(messages) || messages.length >= 100) {
        return { history_complete: false, staff_replied: null, requester_id: null };
    }

    const authors = [...new Set(messages.map(message => message.author?.id).filter(validId))];
    if (authors.length > 25) {
        return { history_complete: false, staff_replied: null, requester_id: null };
    }

    const rolesByAuthor = new Map<string, string[]>();
    for (const authorId of authors) {
        const roles = await memberRoles(guildId, authorId);
        if (!roles) return { history_complete: false, staff_replied: null, requester_id: null };
        rolesByAuthor.set(authorId, roles);
    }

    const staffReplied = authors.some(authorId =>
        rolesByAuthor.get(authorId)?.includes(config.required_role_id)
    );
    const ordered = [...messages].sort((left, right) =>
        BigInt(left.id) < BigInt(right.id) ? -1 : 1
    );
    const requesterId = ordered
        .map(message => message.author?.id)
        .find((authorId): authorId is string =>
            validId(authorId) && !rolesByAuthor.get(authorId)?.includes(config.required_role_id)
        ) ?? null;

    return {
        history_complete: true,
        staff_replied: staffReplied,
        requester_id: requesterId
    };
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
                    logBridgeIssue("Could not acknowledge a failed message action.");
                }
            }
            logBridgeIssue("A client message action failed.");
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
        const requesterId = ownerId && validId(ownerId) ? ownerId : history.requester_id;
        const actions = await postEvent(port, token, {
            type: "ticket_open",
            guild_id: guildId,
            channel_id: channelId,
            category_id: pendingChannels.get(channelId),
            requester_id: requesterId,
            history_complete: history.history_complete,
            staff_replied: history.staff_replied
        });
        await dispatchActions(actions, config, port, token, channelId);
        if (history.history_complete && (requesterId || history.staff_replied === true)) {
            completedChannels.add(channelId);
            pendingChannels.delete(channelId);
            if (completedChannels.size > 500) {
                const oldest = completedChannels.values().next().value;
                if (oldest) completedChannels.delete(oldest);
            }
        }
    } finally {
        inFlightChannels.delete(channelId);
        const retryGuild = retryChannels.get(channelId);
        if (retryGuild) {
            retryChannels.delete(channelId);
            if (!completedChannels.has(channelId)) {
                setTimeout(() => {
                    void runTicket(channelId, retryGuild).catch(() =>
                        logBridgeIssue("Could not retry ticket history inspection.")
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
        logBridgeIssue("Could not inspect a newly created channel.")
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
        logBridgeIssue("Could not process a ticket message.")
    );
}

export function clearTicketState(): void {
    pendingChannels.clear();
    inFlightChannels.clear();
    completedChannels.clear();
    retryChannels.clear();
}
