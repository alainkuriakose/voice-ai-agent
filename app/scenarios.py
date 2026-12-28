"""Scripted customers. Visits 1 to 8 are the assignment's test cases, in order. "" means no answer."""

CASES = {
    1: ("Presses 7", ["7", "1", "Fridge is not cooling, near City Mall", ]),
    2: ("Does not answer", ["", ""]),
    3: ("Presses 1, then says “Actually, I will not be home”",
        ["1", "Actually, I will not be home", "Day after tomorrow, 11 to 1", "It is not heating, opposite Lake Park"]),
    4: ("Says “Come sometime after lunch, maybe”", ["3", "Come sometime after lunch, maybe", "Not sure, maybe later"]),
    5: ("Asks for a slot that is already full",
        ["3", "Washing machine is not spinning, near Metro Station, tomorrow 9 to 11", "2 to 4 is fine"]),
    6: ("Reports a burning smell from the appliance", ["1", "There is a burning smell from the geyser"]),
    7: ("Asks “How much will the repair cost?”",
        ["1", "Washing machine is leaking, near Green School. How much will the repair cost?"]),
    8: ("Says “Do not call me again”", ["Do not call me again"]),
}
OTHERS = {
    9: ("Cancels", ["2"]),
    10: ("Confirms in Hindi and asks the visit charge",
         ["1", "फ्रिज ठंडा नहीं हो रहा है, शिव मंदिर के पास। विज़िट चार्ज कितना है?"]),
}
ALL = {**CASES, **OTHERS}
