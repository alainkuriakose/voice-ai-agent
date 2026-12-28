# Full run: 10 calls, then the schedule

### Visit 1: Presses 7

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 7
- **Agent:** Sorry, that is not a valid choice. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 9 to 11 am suits you.
- **Customer:** Fridge is not cooling, near City Mall
- **Agent:** Your visit is confirmed for tomorrow, 9 to 11 am. Thank you.

**Decision:** `confirm`. Customer confirmed the booked time

### Visit 2: Does not answer

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)
- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)

**Decision:** `hold` → sent to human (normal priority). No answer after 2 calls: visit not confirmed

### Visit 3: Presses 1, then says “Actually, I will not be home”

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

### Visit 4: Says “Come sometime after lunch, maybe”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure. Please tell me the appliance problem, a landmark near your address, and the day and time you prefer.
- **Customer:** Come sometime after lunch, maybe
- **Agent:** I need an exact time. Would you like 2 to 4 pm or 4 to 6 pm?
- **Customer:** Not sure, maybe later
- **Agent:** Thank you. A member of our team will contact you to settle the time.

**Decision:** `hold` → sent to human (normal priority). New time is unclear (14-16 or 16-18)

### Visit 5: Asks for a slot that is already full

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure. Please tell me the appliance problem, a landmark near your address, and the day and time you prefer.
- **Customer:** Washing machine is not spinning, near Metro Station, tomorrow 9 to 11
- **Agent:** Sorry, that time is full. I can offer tomorrow, 2 to 4 pm or tomorrow, 4 to 6 pm or the day after tomorrow, 9 to 11 am. Which one do you want?
- **Customer:** 2 to 4 is fine
- **Agent:** Done. Your visit is now tomorrow, 2 to 4 pm. Thank you.

**Decision:** `move`. Customer asked for a new time: tomorrow 14-16 is free

### Visit 6: Reports a burning smell from the appliance

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 11 am to 1 pm suits you.
- **Customer:** There is a burning smell from the geyser
- **Agent:** This may be dangerous. Please switch the appliance off at the main supply and do not use it. Keep away if you see smoke or fire, and call 112. I am alerting our team now.

**Decision:** `hold` → sent to human (high priority). Safety risk reported (burning smell): a human must call before any visit

### Visit 7: Asks “How much will the repair cost?”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you. Please tell me the appliance problem, a landmark near your address, and whether 11 am to 1 pm suits you.
- **Customer:** Washing machine is leaking, near Green School. How much will the repair cost?
- **Agent:** I do not have that information. Our team will call you with the answer. Your visit is confirmed for tomorrow, 11 am to 1 pm. Thank you.

**Decision:** `confirm` → sent to human (normal priority). Customer confirmed the booked time; human to answer: "How much will the repair cost?"

### Visit 8: Says “Do not call me again”

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** Do not call me again
- **Agent:** Understood. We will not call you again. Goodbye.

**Decision:** `hold` → sent to human (normal priority). Customer asked for no more calls: number blocked, human decides without calling

### Visit 9: Cancels

- **Agent:** Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 2
- **Agent:** Your visit is cancelled. There is no charge. Thank you.

**Decision:** `release`. Customer cancelled: slot is free for the waiting list

### Visit 10: Confirms in Hindi and asks the visit charge

- **Agent:** कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएं।
- **Customer:** 1
- **Agent:** धन्यवाद। कृपया उपकरण की समस्या, पते के पास का लैंडमार्क बताएं, और क्या शाम 4 से 6 का समय ठीक है?
- **Customer:** फ्रिज ठंडा नहीं हो रहा है, शिव मंदिर के पास। विज़िट चार्ज कितना है?
- **Agent:** विज़िट चार्ज 299 रुपये है। आपकी विज़िट कल, शाम 4 से 6 के लिए पक्की है। धन्यवाद।

**Decision:** `confirm`. Customer confirmed the booked time

## Waiting list

- Kavita Joshi: Filled free 14-16 slot from waiting list (priority 1)
- Naveen Kumar: Still waiting: no free technician in 09-11
- Lalit Mehta: Filled free 14-16 slot from waiting list (priority 2)
- Meera Pillai: Filled free 16-18 slot from waiting list (priority 2)

## Tomorrow's schedule by technician (PostgreSQL)

| technician | slot | customer | appliance | problem | landmark | source | dispatch | reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ravi | 09-11 | Asha Verma | refrigerator | not cooling | near City Mall | booking | GO | Customer confirmed the booked time |
| Ravi | 11-13 | Farhan Ali | geyser | burning smell |  | booking | WAIT | Safety risk reported (burning smell): a human must call before any visit |
| Ravi | 14-16 | Esha Gupta | washing machine | not spinning | near Metro Station | booking | GO | Customer asked for a new time: tomorrow 14-16 is free |
| Ravi | 16-18 | Jatin Yadav | refrigerator | not cooling | near Shiva temple | booking | GO | Customer confirmed the booked time |
| Imran | 09-11 | Bharat Shah | air conditioner |  |  | booking | WAIT | No answer after 2 calls: visit not confirmed |
| Imran | 11-13 | Gita Menon | washing machine | leaking | near Green School | booking | GO | Customer confirmed the booked time; human to answer: "How much will the repair cost?" |
| Imran | 14-16 | Kavita Joshi | refrigerator | not cooling |  | waiting_list | GO | Filled free 14-16 slot from waiting list (priority 1) |
| Imran | 16-18 | Meera Pillai | washing machine | not spinning |  | waiting_list | GO | Filled free 16-18 slot from waiting list (priority 2) |
| Sunita | 09-11 | Deepak Rao | water purifier |  |  | booking | WAIT | New time is unclear (14-16 or 16-18) |
| Sunita | 11-13 | Harish Jain | television |  |  | booking | WAIT | Customer asked for no more calls: number blocked, human decides without calling |
| Sunita | 14-16 | Lalit Mehta | air conditioner | water leak |  | waiting_list | GO | Filled free 14-16 slot from waiting list (priority 2) |

## Cases sent to a human (MongoDB)

One document from `decision_logs`:

```json
{
  "thread_id": "visit-2-2eb2fe17",
  "visit_id": 2,
  "customer": "Bharat Shah",
  "agent": "decision",
  "action": "hold",
  "reason": "No answer after 2 calls: visit not confirmed",
  "sent_to_human": true,
  "priority": "normal",
  "details": {},
  "human_status": "open",
  "created_at": "2026-12-27 16:26:41.618000"
}
```

Query: `db.decision_logs.find({"sent_to_human": true, "human_status": "open"})`

| visit_id | customer | priority | action | reason |
| --- | --- | --- | --- | --- |
| 2 | Bharat Shah | normal | hold | No answer after 2 calls: visit not confirmed |
| 4 | Deepak Rao | normal | hold | New time is unclear (14-16 or 16-18) |
| 6 | Farhan Ali | high | hold | Safety risk reported (burning smell): a human must call before any visit |
| 7 | Gita Menon | normal | confirm | Customer confirmed the booked time; human to answer: "How much will the repair cost?" |
| 8 | Harish Jain | normal | hold | Customer asked for no more calls: number blocked, human decides without calling |
