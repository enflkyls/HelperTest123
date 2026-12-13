export type BridgeConfig = {
    guild_id: string;
    ticket_category_id: string;
    required_role_id: string;
    booster_role_id: string;
    notification_channel_id: string;
    character_channel_id: string;
    excluded_user_ids: string[];
    features: {
        ticket_automation: boolean;
        buyrun_message: boolean;
        character_rule_check: boolean;
        turkish_character_check: boolean;
        famous_person_check: boolean;
        booster_check: boolean;
    };
    buyrun_enabled: boolean;
};

export type BridgeAction = {
    action_id?: string;
    type: "send_message";
    channel_id: string;
    content: string;
};

export type BridgeResult = {
    ok: boolean;
    status: number;
    data: unknown;
};
