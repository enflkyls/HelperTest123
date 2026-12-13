import { GuildMemberStore } from "@webpack/common";
import { BridgeConfig } from "../bridge/protocol";

type EmbedField = {
    name?: string;
    value?: string;
    rawName?: string;
    rawValue?: string;
};

type EmbedLike = {
    title?: string;
    description?: string;
    rawTitle?: string;
    rawDescription?: string;
    author?: { name?: string };
    footer?: { text?: string };
    fields?: EmbedField[];
};

export type MessageLike = {
    id: string;
    channel_id: string;
    content?: string;
    author?: { id?: string; bot?: boolean };
    mentionRoles?: string[];
    embeds?: EmbedLike[];
};

export type ParsedApplication = {
    name: string;
    age: number | null;
};

function messageText(message: MessageLike): string {
    const parts = [message.content ?? ""];
    for (const embed of message.embeds ?? []) {
        parts.push(embed.author?.name ?? "");
        parts.push(embed.rawTitle ?? embed.title ?? "");
        parts.push(embed.rawDescription ?? embed.description ?? "");
        parts.push(embed.footer?.text ?? "");
        for (const field of embed.fields ?? []) {
            parts.push(field.rawName ?? field.name ?? "", field.rawValue ?? field.value ?? "");
        }
    }
    return parts.join("\n");
}

export function parseApplicationName(message: MessageLike): ParsedApplication | null {
    const lines = messageText(message).split(/\r?\n/).map(line =>
        line.replace(/[*_`>|]/g, "").trim()
    ).filter(Boolean);

    for (let index = 0; index < lines.length; index++) {
        const label = lines[index].match(/karakter\s+ad[ıi]\s*[:\-]?\s*(.*)$/i);
        if (!label) continue;
        const raw = (label[1] || lines[index + 1] || "").trim();
        const ageMatch = raw.match(/\s+(\d{1,3})$/);
        const name = raw.replace(/\s+\d{1,3}$/, "").trim();
        const age = ageMatch ? Number(ageMatch[1]) : null;
        if (name.length >= 2 && name.length <= 60) {
            return { name, age: age !== null && age >= 1 && age <= 130 ? age : null };
        }
    }
    return null;
}

export function getBoosterStatus(
    config: BridgeConfig,
    guildId: string,
    userId: string
): boolean | null {
    const member = GuildMemberStore.getMember(guildId, userId);
    if (!member) return null;
    if (config.booster_role_id) return member.roles.includes(config.booster_role_id);
    if (member.premiumSince === undefined) return null;
    return member.premiumSince !== null;
}

export function isCharacterApplicationChannel(
    config: BridgeConfig,
    guildId: string,
    channelId: string
): boolean {
    return Boolean(
        config.guild_id
        && config.guild_id === guildId
        && config.character_channel_id
        && config.character_channel_id === channelId
    );
}
