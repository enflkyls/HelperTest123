import { definePluginSettings } from "@api/Settings";
import { OptionType } from "@utils/types";

export const settings = definePluginSettings({
    port: {
        type: OptionType.NUMBER,
        description: "Python bridge port. Configure the matching value in Turan Oto Yardim.",
        default: 8765,
        min: 1024,
        max: 65535
    },
    token: {
        type: OptionType.STRING,
        description: "Local bridge token copied from the Turan Oto Yardim settings window.",
        default: ""
    }
});
