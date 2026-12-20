// Client-side offline triage rules (vanilla JS)
export function evaluateOfflineTriage(answers, birthWeightKg, coldNight) {
    // answers = { feetCold: bool, feeding: 'well'|'less'|'none', kmcHours: number, hardToWake: bool, chestIndrawing: bool }
    let reasons = [];
    let level = "GREEN";
    let guide = ["Topi aur moze pehnayein", "Garam kapde mein rakhein"];

    const isRed =
        answers.feeding === "none" ||
        answers.hardToWake === true ||
        answers.chestIndrawing === true ||
        (answers.feetCold === true && birthWeightKg < 2.0);

    const isAmber =
        answers.feetCold === true ||
        answers.feeding === "less" ||
        (coldNight && answers.kmcHours < 2.0);

    if (isRed) {
        level = "RED";
        reasons.push("Grave danger signs detected (feeding issue, breathing or lethargy).");
        guide = [
            "Turant 108 ambulance par call karein",
            "Asha worker ko bulayein",
            "Skin-to-skin contact (KMC) shuru karein"
        ];
    } else if (isAmber) {
        level = "AMBER";
        reasons.push("Cold feet or low warmth/feeding detected during cold night.");
        guide = [
            "Kangaroo Mother Care (KMC) 2 ghante se zyada karein",
            "Garam topi aur socks pehnayein"
        ];
    } else {
        guide = [
            "Thand se bachane ke liye topi aur socks kah layein",
            "Garam dungariya aur raai ke kapde pehnayein"
        ];
    }

    return { level, reasons, guide };
}