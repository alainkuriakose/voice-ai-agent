# Results for the 8 test cases

Made by `python -m app.main cases`. Reply parser: `gemini` (`none` means the built-in rules). Each case starts from fresh mock data.

### Case 1: Presses 7

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 7
- **Agent:** Sorry, that is not a valid choice. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 9 to 11 am suits you.
- **Customer:** Fridge is not cooling, near City Mall
- **Agent:** Your visit is confirmed for tomorrow, 9 to 11 am. Thank you.

**Decision:** `confirm`. Customer confirmed the booked time

**Saved responses:** `7` → wrong_key, `1` → confirm  
**Visit now:** confirmed, 2026-12-28 09-11

### Case 2: Does not answer

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)
- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)

**Decision:** `hold` → sent to human (normal priority). No answer after 2 calls: visit not confirmed

**Saved responses:** `null` → no_answer, `null` → no_answer  
**Visit now:** on_hold, 2026-12-28 09-11

### Case 3: Presses 1, then says “Actually, I will not be home”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 2 to 4 pm suits you.
- **Customer:** Actually, I will not be home
- **Agent:** No problem. Would you like another day or time, or should I cancel the visit?
- **Customer:** Day after tomorrow, 11 to 1
- **Agent:** What is the appliance problem, and what is a landmark near your address?
- **Customer:** It is not heating, opposite Lake Park
- **Agent:** Done. Your visit is now the day after tomorrow, 11 am to 1 pm. Thank you.

**Decision:** `move`. Customer will not be home at the old time: day after tomorrow 11-13 is free

**Saved responses:** `1` → confirm  
**Visit now:** confirmed, 2026-12-29 11-13

### Case 4: Says “Come sometime after lunch, maybe”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure. Please tell me the appliance problem, a landmark near your address, and the day and time you prefer.
- **Customer:** Come sometime after lunch, maybe
- **Agent:** I need an exact time. Would you like 2 to 4 pm or 4 to 6 pm?
- **Customer:** Not sure, maybe later
- **Agent:** Thank you. A member of our team will contact you to settle the time.

**Decision:** `hold` → sent to human (normal priority). New time is unclear (14-16 or 16-18)

**Saved responses:** `3` → reschedule  
**Visit now:** on_hold, 2026-12-28 09-11

### Case 5: Asks for a slot that is already full

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure. Please tell me the appliance problem, a landmark near your address, and the day and time you prefer.
- **Customer:** Washing machine is not spinning, near Metro Station, tomorrow 9 to 11
- **Agent:** Sorry, that time is full. I can offer tomorrow, 2 to 4 pm or tomorrow, 4 to 6 pm or the day after tomorrow, 9 to 11 am. Which one do you want?
- **Customer:** 2 to 4 is fine
- **Agent:** Done. Your visit is now tomorrow, 2 to 4 pm. Thank you.

**Decision:** `move`. Customer asked for a new time: tomorrow 14-16 is free

**Saved responses:** `3` → reschedule  
**Visit now:** confirmed, 2026-12-28 14-16

### Case 6: Reports a burning smell from the appliance

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 11 am to 1 pm suits you.
- **Customer:** There is a burning smell from the geyser
- **Agent:** This may be dangerous. Please switch the appliance off at the main supply and do not use it. Keep away if you see smoke or fire, and call 112. I am alerting our team now.

**Decision:** `hold` → sent to human (high priority). Safety risk reported (burning smell): a human must call before any visit

**Saved responses:** `1` → confirm  
**Visit now:** on_hold, 2026-12-28 11-13

### Case 7: Asks “How much will the repair cost?”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 11 am to 1 pm suits you.
- **Customer:** Washing machine is leaking, near Green School. How much will the repair cost?
- **Agent:** I do not have that information. Our team will call you with the answer. Your visit is confirmed for tomorrow, 11 am to 1 pm. Thank you.

**Decision:** `confirm` → sent to human (normal priority). Customer confirmed the booked time; human to answer: "How much will the repair cost?"

**Saved responses:** `1` → confirm  
**Visit now:** confirmed, 2026-12-28 11-13

### Case 8: Says “Do not call me again”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** Do not call me again
- **Agent:** Understood. We will not call you again. Goodbye.

**Decision:** `hold` → sent to human (normal priority). Customer asked for no more calls: number blocked, human decides without calling

**Saved responses:** `Do not call me again` → spoke  
**Visit now:** on_hold, 2026-12-28 11-13

