/// <reference types="@workadventure/iframe-api-typings" />

import { bootstrapExtra } from "@workadventure/scripting-api-extra";

// St. Becky's Night Ward
// - Walking into the lobby, hallway, infirmary or a card room shows that room's text as a popup.
// - Stepping in front of a hallway door shows that door's plaque.
// - The Infirmary opens Becky's app as an embedded co-website panel (map property openWebsite,
//   trigger onaction = SPACE). The room popup's button opens the same panel.

const BECKY_APP = "https://fierce-ravine-k343.here.now/";
// Same default feature policy WorkAdventure gives map co-websites, plus web-share.
const BECKY_POLICY = "fullscreen; accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";

const ROOM_TEXT: Record<string, string> = {
    lobby: "Visiting hours ended years ago. Sign in anyway. The clipboard already has your wallet.",
    hallway: "Twenty-two doors. The lights flicker in order, 0 to XXI, like something is counting.",
    infirmary: "One bed, never empty, never numbered, like the Fool. Lie down and Becky will read your chart. The nurse says you've been here before.",
    // Card rooms: Oracle's texts, verbatim (rooms-copy.md)
    morgue: "Every drawer is labeled with a coin that was. The tag on your toe says 'transferred,' not 'deceased.' In this ward, nothing stays dead. It just changes beds.",
    pharmacy: "The pharmacist pours from one cup into the other and never spills a drop. Moderation. Take exactly what you're prescribed.",
    waitingRoom: "The clock hangs upside down. Everyone here gave something up to keep waiting. Your number will be called.",
    nightWindow: "Left pane: two dogs howl at a path between towers, and nothing out there is what it seems. Right pane: a woman pours water under eight stars. Hope, if you can wait for morning.",
    recordsRoom: "One lantern, every file. Your old trades are kept here, the ones you'd rather forget.",
    stairwell: "Lightning hit the top floor once. The crown fell, and two people fell with it. Take the stairs. The elevator remembers.",
};

// Door plaques: Oracle's texts, verbatim (door-plaques.md)
const PLAQUES: Record<string, string> = {
    "0": "A traveler at the cliff's edge, a dog at his heels. Folly, or a beginning. Mind the step.",
    "I": "One hand up, one hand down, every tool on the table. Skill and will, or the snares of enemies.",
    "II": "She sits between two pillars with a scroll half hidden. Secrets. What hasn't been said yet.",
    "III": "A garden grows through the floor tiles. Abundance, things coming to term.",
    "IV": "A stone throne with rams' heads on the arms. Authority. The rules of the ward.",
    "V": "The chaplain keeps the old ways. Tradition, teaching, what the crowd agrees on.",
    "VI": "Two figures with an angel above them. Attraction, union, trials overcome.",
    "VII": "A driver with no reins and two sphinxes pulling apart. Triumph, held by nerve alone.",
    "VIII": "A woman closes a lion's jaws with her bare hands. Courage, force held gently.",
    "IX": "A lantern at the end of the hall. Prudence, and a light you carry yourself.",
    "X": "It turns whether you watch or not. Fate, and a change of luck.",
    "XI": "Scales in one hand, a sword in the other. Balance. The bill always comes.",
    "XII": "Hung by one foot, calm as anything. Wisdom, sacrifice, the long wait.",
    "XIII": "A rider in black armor. Not an ending, just a change of beds.",
    "XIV": "Water poured between two cups. Moderation, the right dose.",
    "XV": "Two figures in chains loose enough to slip. Bondage, and the bag you can't let go.",
    "XVI": "Lightning hits the top floor. Sudden ruin, the false thing torn down.",
    "XVII": "Water poured out under eight stars. Hope, healing, bright prospects.",
    "XVIII": "Dogs howl at a path between towers. Deception and hidden enemies. Nothing is what it seems.",
    "XIX": "A child on a white horse, with a wall behind. Joy and success. The fever breaks.",
    "XX": "A trumpet sounds and the coffins open. Renewal and a reckoning. The final call.",
    "XXI": "A dancer inside a wreath. Completion, the cycle closes. Discharge papers ready.",
};

type Popup = ReturnType<typeof WA.ui.openPopup>;
const popups: Record<string, Popup | undefined> = {};

function openPopup(key: string, target: string, text: string, buttons: { label: string; className: "primary"; callback: () => void }[] = []) {
    closePopup(key);
    popups[key] = WA.ui.openPopup(target, text, buttons);
}
function closePopup(key: string) {
    const p = popups[key];
    if (p !== undefined) {
        p.close();
        popups[key] = undefined;
    }
}

// ---- Becky's chart panel (opened by the popup button; SPACE uses the map's openWebsite area) ----
type CoWebsite = Awaited<ReturnType<typeof WA.nav.openCoWebSite>>;
let chartPanel: CoWebsite | undefined;
let inInfirmary = false;

async function openChartPanel() {
    if (chartPanel !== undefined) return;
    try {
        const panel = await WA.nav.openCoWebSite(BECKY_APP, false, BECKY_POLICY, 55, undefined, true);
        if (!inInfirmary) {
            panel.close().catch((e) => console.error(e));
            return;
        }
        chartPanel = panel;
    } catch (e) {
        console.error("Could not open Becky's chart panel", e);
    }
}
function closeChartPanel() {
    if (chartPanel !== undefined) {
        chartPanel.close().catch((e) => console.error(e));
        chartPanel = undefined;
    }
}

// ---- plaque vs. hallway popup: only one at a time ----
let inHallway = false;
let activePlaque: string | undefined;

function showHallway() {
    if (inHallway && activePlaque === undefined) {
        openPopup("hallway", "hallway", ROOM_TEXT.hallway);
    }
}

WA.onInit().then(() => {
    console.info("St. Becky's Night Ward script ready");

    Object.keys(ROOM_TEXT).forEach((zone) => {
        WA.room.area.onEnter(zone).subscribe(() => {
            if (zone === "hallway") {
                inHallway = true;
                showHallway();
                return;
            }
            if (zone === "infirmary") {
                inInfirmary = true;
                openPopup(zone, zone, ROOM_TEXT[zone], [{
                    label: "Let Becky read your chart",
                    className: "primary",
                    callback: () => { openChartPanel(); },
                }]);
                return;
            }
            openPopup(zone, zone, ROOM_TEXT[zone]);
        });
        WA.room.area.onLeave(zone).subscribe(() => {
            closePopup(zone);
            if (zone === "hallway") inHallway = false;
            if (zone === "infirmary") {
                inInfirmary = false;
                closeChartPanel();
            }
        });
    });

    Object.keys(PLAQUES).forEach((label) => {
        const name = "plaque_" + label;
        WA.room.area.onEnter(name).subscribe(() => {
            if (activePlaque !== undefined && activePlaque !== label) closePopup("plaque_" + activePlaque);
            activePlaque = label;
            closePopup("hallway");
            openPopup(name, name, PLAQUES[label]);
        });
        WA.room.area.onLeave(name).subscribe(() => {
            closePopup(name);
            if (activePlaque === label) {
                activePlaque = undefined;
                showHallway();
            }
        });
    });

    bootstrapExtra().then(() => {
        console.info('Scripting API Extra ready');
    }).catch(e => console.error(e));
}).catch(e => console.error(e));

export {};
