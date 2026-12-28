"""Everything the agent says, in English and Hindi. Fixed text, so it can never invent a promise."""

SLOT_WORDS = {
    "en": {"09-11": "9 to 11 am", "11-13": "11 am to 1 pm", "14-16": "2 to 4 pm", "16-18": "4 to 6 pm"},
    "hi": {"09-11": "सुबह 9 से 11", "11-13": "11 से 1 बजे", "14-16": "दोपहर 2 से 4", "16-18": "शाम 4 से 6"},
}
DAY_WORDS = {
    "en": {"tomorrow": "tomorrow", "day_after_tomorrow": "the day after tomorrow"},
    "hi": {"tomorrow": "कल", "day_after_tomorrow": "परसों"},
}
TEXT = {
    "en": {
        "menu": "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "wrong_key": "Sorry, that is not a valid choice.",
        "confirm_details": "Thank you. Please tell me the appliance problem, a landmark near your address, "
                           "and whether {slot} suits you.",
        "reschedule_details": "Sure. Please tell me the appliance problem, a landmark near your address, "
                              "and the day and time you prefer.",
        "ask_time": "Which time should I book: 9 to 11, 11 to 1, 2 to 4, or 4 to 6?",
        "ask_exact": "I need an exact time. Would you like {options}?",
        "ask_new_time": "No problem. Would you like another day or time, or should I cancel the visit?",
        "slot_full": "Sorry, that time is full. I can offer {options}. Which one do you want?",
        "ask_problem": "What is the problem with the appliance?",
        "ask_landmark": "What is a landmark near your address?",
        "ask_both": "What is the appliance problem, and what is a landmark near your address?",
        "not_in_faq": "I do not have that information. Our team will call you with the answer.",
        "bye_confirm": "Your visit is confirmed for {when}. Thank you.",
        "bye_move": "Done. Your visit is now {when}. Thank you.",
        "bye_cancel": "Your visit is cancelled. There is no charge. Thank you.",
        "bye_release": "I have cancelled tomorrow's visit. Our team will contact you to fix a new time.",
        "bye_human": "Thank you. A member of our team will contact you to settle the time.",
        "bye_urgent": "This may be dangerous. Please switch the appliance off at the main supply and do not use it. "
                      "Keep away if you see smoke or fire, and call 112. I am alerting our team now.",
        "bye_dnc": "Understood. We will not call you again. Goodbye.",
        "bye_wrong_key": "I could not get a valid choice. Our team will contact you.",
    },
    "hi": {
        "menu": "कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएं।",
        "wrong_key": "माफ़ कीजिए, यह विकल्प सही नहीं है।",
        "confirm_details": "धन्यवाद। कृपया उपकरण की समस्या, पते के पास का लैंडमार्क बताएं, और क्या {slot} का समय ठीक है?",
        "reschedule_details": "ज़रूर। कृपया उपकरण की समस्या, पते के पास का लैंडमार्क, और पसंद का दिन और समय बताएं।",
        "ask_time": "कौन सा समय रखूं: 9 से 11, 11 से 1, 2 से 4, या 4 से 6?",
        "ask_exact": "मुझे सही समय चाहिए। क्या आप {options} चाहेंगे?",
        "ask_new_time": "कोई बात नहीं। क्या आप दूसरा दिन या समय चाहेंगे, या विज़िट रद्द कर दूं?",
        "slot_full": "माफ़ कीजिए, वह समय भर चुका है। मैं {options} दे सकता हूं। आप कौन सा चाहेंगे?",
        "ask_problem": "उपकरण में क्या समस्या है?",
        "ask_landmark": "आपके पते के पास का लैंडमार्क क्या है?",
        "ask_both": "उपकरण में क्या समस्या है, और पते के पास का लैंडमार्क क्या है?",
        "not_in_faq": "यह जानकारी मेरे पास नहीं है। हमारी टीम आपको कॉल करके बताएगी।",
        "bye_confirm": "आपकी विज़िट {when} के लिए पक्की है। धन्यवाद।",
        "bye_move": "हो गया। आपकी विज़िट अब {when} है। धन्यवाद।",
        "bye_cancel": "आपकी विज़िट रद्द कर दी गई है। कोई शुल्क नहीं है। धन्यवाद।",
        "bye_release": "मैंने कल की विज़िट रद्द कर दी है। नया समय तय करने के लिए हमारी टीम आपसे संपर्क करेगी।",
        "bye_human": "धन्यवाद। समय तय करने के लिए हमारी टीम आपसे संपर्क करेगी।",
        "bye_urgent": "यह खतरनाक हो सकता है। कृपया उपकरण को मेन स्विच से बंद करें और इस्तेमाल न करें। "
                      "धुआं या आग दिखे तो दूर रहें और 112 पर कॉल करें। मैं अभी टीम को सूचना दे रहा हूं।",
        "bye_dnc": "ठीक है। हम आपको दोबारा कॉल नहीं करेंगे। नमस्ते।",
        "bye_wrong_key": "मुझे सही विकल्प नहीं मिला। हमारी टीम आपसे संपर्क करेगी।",
    },
}


def say(key: str, language: str, **values) -> str:
    return TEXT[language][key].format(**values)


def when(day: str, slot: str, language: str) -> str:
    return f"{DAY_WORDS[language][day]}, {SLOT_WORDS[language][slot]}"


def join_options(options: list[str], language: str) -> str:
    joiner = " या " if language == "hi" else " or "
    return joiner.join(options)
