import { definePluginSettings } from "@api/Settings";
import { OptionType } from "@utils/types";

export const settings = definePluginSettings({
    port: {
        type: OptionType.NUMBER,
        description: "Turan Oto Yardım uygulamasındaki yerel bağlantı portuyla aynı olmalıdır.",
        default: 8765,
        min: 1024,
        max: 65535
    },
    token: {
        type: OptionType.STRING,
        description: "Turan Oto Yardım ayarlarından kopyaladığınız gizli anahtar.",
        default: ""
    }
});
