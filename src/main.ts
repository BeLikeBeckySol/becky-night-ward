/// <reference types="@workadventure/iframe-api-typings" />

import { bootstrapExtra } from "@workadventure/scripting-api-extra";

// St. Becky's Night Ward: room text shown when a player walks into each area.
// The Infirmary area also has an openWebsite property (trigger: onaction) that
// opens Becky's app; the popup below offers the same link as a button.

const BECKY_APP = "https://fierce-ravine-k343.here.now/";

const ROOM_TEXT = {
    lobby: "Visiting hours ended years ago. Sign in anyway. The clipboard already has your wallet.",
    hallway: "Twenty-two doors. The lights flicker in order, 0 to XXI, like something is counting.",
    infirmary: "One bed, never empty, never numbered, like the Fool. Lie down and Becky will read your chart. The nurse says you've been here before.",
};

type Popup = ReturnType<typeof WA.ui.openPopup>;
const popups: Record<string, Popup | undefined> = {};

function showRoom(zone: keyof typeof ROOM_TEXT) {
    closeRoom(zone);
    const buttons = zone === "infirmary"
        ? [{
            label: "Let Becky read your chart",
            className: "primary" as const,
            callback: () => { WA.nav.openTab(BECKY_APP); },
        }]
        : [];
    popups[zone] = WA.ui.openPopup(zone + "Popup", ROOM_TEXT[zone], buttons);
}

function closeRoom(zone: string) {
    const p = popups[zone];
    if (p !== undefined) {
        p.close();
        popups[zone] = undefined;
    }
}

WA.onInit().then(() => {
    console.info("St. Becky's Night Ward script ready");

    (Object.keys(ROOM_TEXT) as (keyof typeof ROOM_TEXT)[]).forEach((zone) => {
        WA.room.area.onEnter(zone).subscribe(() => showRoom(zone));
        WA.room.area.onLeave(zone).subscribe(() => closeRoom(zone));
    });

    bootstrapExtra().then(() => {
        console.info('Scripting API Extra ready');
    }).catch(e => console.error(e));
}).catch(e => console.error(e));

export {};
