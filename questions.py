# -*- coding: utf-8 -*-
"""
questions.py — QUIZORA Strict Six-Language Question Bank
Languages: en (English), ml (Malayalam), hi (Hindi), te (Telugu), kn (Kannada), ta (Tamil)

STRICT RULE:
Every question, all 4 options, and its explanation MUST belong strictly to the
same language. Zero cross-language mixing.

COMPATIBILITY:
Exports QUESTIONS_ML, QUESTIONS_EN, and QUESTIONS_TA in legacy (question, options, correct_idx)
tuple format so existing features.py imports continue to work cleanly.
"""

from typing import Dict, List, Tuple

SUPPORTED_LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {"code": "en", "name": "English", "native": "English", "flag": "🇬🇧", "label": "🇬🇧 English"},
    "ml": {"code": "ml", "name": "Malayalam", "native": "മലയാളം", "flag": "🇮🇳", "label": "🇮🇳 മലയാളം"},
    "hi": {"code": "hi", "name": "Hindi", "native": "हिन्दी", "flag": "🇮🇳", "label": "🇮🇳 हिन्दी"},
    "te": {"code": "te", "name": "Telugu", "native": "తెలుగు", "flag": "🇮🇳", "label": "🇮🇳 తెలుగు"},
    "kn": {"code": "kn", "name": "Kannada", "native": "ಕನ್ನಡ", "flag": "🇮🇳", "label": "🇮🇳 ಕನ್ನಡ"},
    "ta": {"code": "ta", "name": "Tamil", "native": "தமிழ்", "flag": "🇮🇳", "label": "🇮🇳 தமிழ்"},
}

LANGUAGE_ORDER: List[str] = ["en", "ml", "hi", "te", "kn", "ta"]

# Each entry: (lang, question, [opt0, opt1, opt2, opt3], correct_index, explanation, category, difficulty)
QuestionRecord = Tuple[str, str, List[str], int, str, str, str]

SEED_QUESTIONS: List[QuestionRecord] = [
    # ------------------------------------------------------------------
    # ENGLISH (en) — 100% Pure English
    # ------------------------------------------------------------------
    ("en", "Which is the smallest continent in the world?", ["Europe", "Australia", "Antarctica", "South America"], 1, "Australia is the smallest continent by land area.", "Geography", "Easy"),
    ("en", "Which gas do plants mainly absorb during photosynthesis?", ["Oxygen", "Nitrogen", "Carbon Dioxide", "Hydrogen"], 2, "Plants absorb carbon dioxide to produce food using sunlight.", "Science", "Easy"),
    ("en", "How many bones are in an adult human body?", ["198", "206", "212", "256"], 1, "An adult human skeleton normally has 206 bones.", "Science", "Easy"),
    ("en", "Which planet is known as the Morning Star?", ["Mars", "Jupiter", "Venus", "Saturn"], 2, "Venus shines brightly before sunrise and after sunset.", "Space", "Easy"),
    ("en", "What is the hardest natural substance on Earth?", ["Gold", "Iron", "Diamond", "Quartz"], 2, "Diamond ranks 10 on the Mohs hardness scale.", "Science", "Easy"),
    ("en", "Which country gifted the Statue of Liberty to the USA?", ["Spain", "France", "Germany", "United Kingdom"], 1, "France gifted the Statue of Liberty to the United States in 1886.", "History", "Medium"),
    ("en", "What is the SI unit of electric current?", ["Volt", "Watt", "Ampere", "Ohm"], 2, "Electric current is measured in amperes.", "Science", "Medium"),
    ("en", "Who wrote the play Romeo and Juliet?", ["Charles Dickens", "William Shakespeare", "Leo Tolstoy", "Mark Twain"], 1, "William Shakespeare wrote Romeo and Juliet in the 1590s.", "Literature", "Easy"),
    ("en", "Which ocean is the deepest in the world?", ["Atlantic Ocean", "Indian Ocean", "Pacific Ocean", "Arctic Ocean"], 2, "The Mariana Trench in the Pacific Ocean is the deepest known point.", "Geography", "Easy"),
    ("en", "What is the official currency of Japan?", ["Won", "Yuan", "Yen", "Baht"], 2, "The Japanese yen is the official currency of Japan.", "General Knowledge", "Easy"),
    ("en", "Who discovered penicillin?", ["Louis Pasteur", "Alexander Fleming", "Marie Curie", "Edward Jenner"], 1, "Alexander Fleming discovered penicillin in 1928.", "Science", "Medium"),
    ("en", "Which metal is liquid at room temperature?", ["Sodium", "Mercury", "Aluminium", "Lead"], 1, "Mercury remains liquid at standard room temperature.", "Science", "Easy"),
    ("en", "In which year did World War II end?", ["1942", "1945", "1948", "1950"], 1, "World War II ended in September 1945.", "History", "Medium"),
    ("en", "Which instrument measures atmospheric pressure?", ["Thermometer", "Barometer", "Anemometer", "Hygrometer"], 1, "A barometer is used to measure atmospheric pressure.", "Science", "Medium"),
    ("en", "Which city is called the Silicon Valley of India?", ["Hyderabad", "Pune", "Bengaluru", "Chennai"], 2, "Bengaluru is India's leading information technology hub.", "Geography", "Easy"),
    ("en", "How many players are on the field for one cricket team?", ["Nine", "Ten", "Eleven", "Twelve"], 2, "A cricket team fields eleven players at a time.", "Sports", "Easy"),
    ("en", "Which planet has the most prominent ring system?", ["Mars", "Saturn", "Mercury", "Venus"], 1, "Saturn is famous for its bright icy rings.", "Space", "Easy"),
    ("en", "Which river is the longest in the world?", ["Amazon", "Nile", "Ganga", "Mississippi"], 1, "The Nile is traditionally recognized as the longest river.", "Geography", "Easy"),
    ("en", "What is the chemical symbol for gold?", ["Ag", "Gd", "Au", "Go"], 2, "Gold's chemical symbol comes from the Latin word aurum.", "Science", "Medium"),
    ("en", "Which organ pumps blood throughout the human body?", ["Lungs", "Liver", "Heart", "Kidney"], 2, "The heart continuously pumps blood through the circulatory system.", "Science", "Easy"),
    ("en", "Who is known as the Father of the Computer?", ["Alan Turing", "Charles Babbage", "Bill Gates", "Tim Berners-Lee"], 1, "Charles Babbage designed the Analytical Engine.", "Technology", "Easy"),
    ("en", "Which sport uses the term Grand Slam for its four major events?", ["Basketball", "Tennis", "Hockey", "Volleyball"], 1, "Tennis has four annual Grand Slam tournaments.", "Sports", "Medium"),
    ("en", "Which continent has the largest population?", ["Africa", "Europe", "Asia", "South America"], 2, "Asia is home to more than half of the global population.", "Geography", "Easy"),
    ("en", "Which vitamin is produced by human skin in sunlight?", ["Vitamin A", "Vitamin B", "Vitamin C", "Vitamin D"], 3, "Sunlight helps the skin synthesize Vitamin D.", "Science", "Easy"),

    # ------------------------------------------------------------------
    # MALAYALAM (ml) — 100% Pure Malayalam (No English mixing!)
    # ------------------------------------------------------------------
    ("ml", "കേരളത്തിലെ ഏറ്റവും നീളം കൂടിയ നദി ഏതാണ്?", ["ഭാരതപ്പുഴ", "പെരിയാർ", "പമ്പ", "ചാലിയാർ"], 1, "പെരിയാർ ആണ് കേരളത്തിലെ ഏറ്റവും നീളം കൂടിയ നദി.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "ഇന്ത്യയുടെ ദേശീയ വൃക്ഷം ഏതാണ്?", ["ആൽമരം", "തെങ്ങ്", "മാവ്", "അരയാൽ"], 0, "ആൽമരമാണ് ഇന്ത്യയുടെ ദേശീയ വൃക്ഷം.", "പൊതുവിജ്ഞാനം", "Easy"),
    ("ml", "കേരളത്തിൽ ആകെ എത്ര ജില്ലകളുണ്ട്?", ["പന്ത്രണ്ട്", "പതിമൂന്ന്", "പതിനാല്", "പതിനഞ്ച്"], 2, "കേരളത്തിൽ ആകെ പതിനാല് ജില്ലകളാണ് ഉള്ളത്.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "ഇന്ത്യയുടെ തലസ്ഥാനം ഏതാണ്?", ["മുംബൈ", "ന്യൂഡൽഹി", "കൊൽക്കത്ത", "ചെന്നൈ"], 1, "ന്യൂഡൽഹിയാണ് ഇന്ത്യയുടെ തലസ്ഥാനം.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "കേരളത്തിന്റെ തലസ്ഥാനം ഏതാണ്?", ["കൊച്ചി", "കോഴിക്കോട്", "തിരുവനന്തപുരം", "കണ്ണൂർ"], 2, "തിരുവനന്തപുരമാണ് കേരളത്തിന്റെ തലസ്ഥാനം.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "ഇന്ത്യയുടെ ദേശീയ മൃഗം ഏതാണ്?", ["സിംഹം", "കടുവ", "ആന", "പുലി"], 1, "കടുവയാണ് ഇന്ത്യയുടെ ദേശീയ മൃഗം.", "പൊതുവിജ്ഞാനം", "Easy"),
    ("ml", "ഇന്ത്യയുടെ ദേശീയ പക്ഷി ഏതാണ്?", ["തത്ത", "മയിൽ", "പരുന്ത്", "കുയിൽ"], 1, "മയിലാണ് ഇന്ത്യയുടെ ദേശീയ പക്ഷി.", "പൊതുവിജ്ഞാനം", "Easy"),
    ("ml", "ഇന്ത്യയുടെ ദേശീയ പുഷ്പം ഏതാണ്?", ["റോസാപ്പൂവ്", "താമര", "സൂര്യകാന്തി", "മുല്ല"], 1, "താമരയാണ് ഇന്ത്യയുടെ ദേശീയ പുഷ്പം.", "പൊതുവിജ്ഞാനം", "Easy"),
    ("ml", "സൂര്യനോട് ഏറ്റവും അടുത്തുള്ള ഗ്രഹം ഏതാണ്?", ["ശുക്രൻ", "ബുധൻ", "ചൊവ്വ", "ഭൂമി"], 1, "സൗരയൂഥത്തിൽ സൂര്യനോട് ഏറ്റവും അടുത്തുള്ള ഗ്രഹം ബുധനാണ്.", "ശാസ്ത്രം", "Easy"),
    ("ml", "ചുവന്ന ഗ്രഹം എന്നറിയപ്പെടുന്നത് ഏതാണ്?", ["വ്യാഴം", "ചൊവ്വ", "ശനി", "ശുക്രൻ"], 1, "ഇരുമ്പ് ഓക്സൈഡ് കാരണമാണ് ചൊവ്വ ചുവന്ന ഗ്രഹമായി അറിയപ്പെടുന്നത്.", "ശാസ്ത്രം", "Easy"),
    ("ml", "സൗരയൂഥത്തിലെ ഏറ്റവും വലിയ ഗ്രഹം ഏതാണ്?", ["ഭൂമി", "ചൊവ്വ", "വ്യാഴം", "ശുക്രൻ"], 2, "വ്യാഴമാണ് സൗരയൂഥത്തിലെ ഏറ്റവും വലിയ ഗ്രഹം.", "ശാസ്ത്രം", "Easy"),
    ("ml", "ലോകത്തിലെ ഏറ്റവും വലിയ ഭൂഖണ്ഡം ഏതാണ്?", ["ആഫ്രിക്ക", "യൂറോപ്പ്", "ഏഷ്യ", "ഓസ്ട്രേലിയ"], 2, "വിസ്തീർണ്ണത്തിലും ജനസംഖ്യയിലും ഏഷ്യയാണ് ഏറ്റവും വലിയ ഭൂഖണ്ഡം.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "ലോകത്തിലെ ഏറ്റവും വലിയ സമുദ്രം ഏതാണ്?", ["ഇന്ത്യൻ മഹാസമുദ്രം", "അറ്റ്ലാന്റിക് സമുദ്രം", "പസഫിക് സമുദ്രം", "ആർട്ടിക് സമുദ്രം"], 2, "പസഫിക് സമുദ്രമാണ് ലോകത്തിലെ ഏറ്റവും വലിയതും ആഴമുള്ളതുമായ സമുദ്രം.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "കേരളത്തിന്റെ ഔദ്യോഗിക പുഷ്പം ഏതാണ്?", ["ചെമ്പരത്തി", "കണിക്കൊന്ന", "താമര", "മുല്ല"], 1, "വിഷുക്കാലത്ത് പൂക്കുന്ന കണിക്കൊന്നയാണ് കേരളത്തിന്റെ ഔദ്യോഗിക പുഷ്പം.", "പൊതുവിജ്ഞാനം", "Easy"),
    ("ml", "കേരളത്തിന്റെ ഔദ്യോഗിക പക്ഷി ഏതാണ്?", ["മയിൽ", "മലമുഴക്കി വേഴാമ്പൽ", "കുയിൽ", "തത്ത"], 1, "മലമുഴക്കി വേഴാമ്പലാണ് കേരളത്തിന്റെ സംസ്ഥാന പക്ഷി.", "പൊതുവിജ്ഞാനം", "Medium"),
    ("ml", "രക്തം ശുദ്ധീകരിക്കുന്ന മനുഷ്യ ശരീരത്തിലെ പ്രധാന അവയവം ഏതാണ്?", ["ഹൃദയം", "വൃക്ക", "ആമാശയം", "കഴുത്ത്"], 1, "വൃക്കകളാണ് രക്തത്തിലെ മാലിന്യങ്ങൾ നീക്കി ശുദ്ധീകരിക്കുന്നത്.", "ശാസ്ത്രം", "Easy"),
    ("ml", "മനുഷ്യ ശരീരത്തിലെ ഏറ്റവും വലിയ അവയവം ഏതാണ്?", ["ഹൃദയം", "കരൾ", "ത്വക്ക്", "തലച്ചോറ്"], 2, "പുറമെ മൂടിയിരിക്കുന്ന ത്വക്കാണ് മനുഷ്യ ശരീരത്തിലെ ഏറ്റവും വലിയ അവയവം.", "ശാസ്ത്രം", "Easy"),
    ("ml", "സസ്യങ്ങൾ ആഹാരം നിർമ്മിക്കുന്ന പ്രക്രിയയുടെ പേരെന്ത്?", ["ശ്വസനം", "പ്രകാശസംശ്ലേഷണം", "ബാഷ്പീകരണം", "ദഹനം"], 1, "സൂര്യപ്രകാശം ഉപയോഗിച്ച് സസ്യങ്ങൾ ആഹാരം നിർമ്മിക്കുന്നത് പ്രകാശസംശ്ലേഷണത്തിലൂടെയാണ്.", "ശാസ്ത്രം", "Easy"),
    ("ml", "കേരളത്തിലെ ആദ്യത്തെ മുഖ്യമന്ത്രി ആരായിരുന്നു?", ["ഇ എം എസ് നമ്പൂതിരിപ്പാട്", "സി അച്യുതമേനോൻ", "കെ കരുണാകരൻ", "എ കെ ആന്റണി"], 0, "ആയിരത്തിത്തൊള്ളായിരത്തി അമ്പത്തിയേഴിൽ ഇ എം എസ് നമ്പൂതിരിപ്പാട് ആദ്യ മുഖ്യമന്ത്രിയായി.", "ചരിത്രം", "Medium"),
    ("ml", "ഇന്ത്യയുടെ ആദ്യ പ്രധാനമന്ത്രി ആരായിരുന്നു?", ["മഹാത്മാഗാന്ധി", "ജവഹർലാൽ നെഹ്റു", "സർദാർ പട്ടേൽ", "രാജേന്ദ്രപ്രസാദ്"], 1, "സ്വതന്ത്ര ഇന്ത്യയുടെ ആദ്യ പ്രധാനമന്ത്രി ജവഹർലാൽ നെഹ്റു ആയിരുന്നു.", "ചരിത്രം", "Easy"),
    ("ml", "ഇന്ത്യയുടെ ദേശീയ ഗാനം രചിച്ചത് ആരാണ്?", ["ബങ്കിംചന്ദ്ര ചാറ്റർജി", "രവീന്ദ്രനാഥ ടാഗോർ", "കാളിദാസൻ", "വള്ളത്തോൾ"], 1, "രവീന്ദ്രനാഥ ടാഗോറാണ് ജനഗണമന രചിച്ചത്.", "സാഹിത്യം", "Easy"),
    ("ml", "ഇന്ത്യയിലെ ഏറ്റവും വലിയ സംസ്ഥാനം (വിസ്തീർണ്ണം) ഏതാണ്?", ["മഹാരാഷ്ട്ര", "മധ്യപ്രദേശ്", "രാജസ്ഥാൻ", "ഉത്തർപ്രദേശ്"], 2, "വിസ്തീർണ്ണത്തിൽ രാജസ്ഥാനാണ് ഇന്ത്യയിലെ ഏറ്റവും വലിയ സംസ്ഥാനം.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "ലോകത്തിലെ ഏറ്റവും നീളം കൂടിയ നദി ഏതാണ്?", ["ആമസോൺ", "നൈൽ", "ഗംഗ", "പെരിയാർ"], 1, "ആഫ്രിക്കയിലെ നൈൽ നദിയാണ് ലോകത്തിലെ ഏറ്റവും നീളം കൂടിയ നദിയായി അറിയപ്പെടുന്നത്.", "ഭൂമിശാസ്ത്രം", "Easy"),
    ("ml", "ജപ്പാന്റെ തലസ്ഥാനം ഏതാണ്?", ["സോൾ", "ബീജിംഗ്", "ടോക്കിയോ", "ബാങ്കോക്ക്"], 2, "ടോക്കിയോ ആണ് ജപ്പാന്റെ തലസ്ഥാനം.", "ഭൂമിശാസ്ത്രം", "Easy"),

    # ------------------------------------------------------------------
    # HINDI (hi) — 100% Pure Hindi (No English mixing!)
    # ------------------------------------------------------------------
    ("hi", "भारत की राजधानी क्या है?", ["मुंबई", "नई दिल्ली", "कोलकाता", "चेन्नई"], 1, "नई दिल्ली भारत की राष्ट्रीय राजधानी है।", "भूगोल", "Easy"),
    ("hi", "भारत का राष्ट्रीय पशु कौन सा है?", ["शेर", "बाघ", "हाथी", "हिरण"], 1, "बाघ भारत का राष्ट्रीय पशु है।", "सामान्य ज्ञान", "Easy"),
    ("hi", "भारत का राष्ट्रीय पक्षी कौन सा है?", ["तोता", "मोर", "कबूतर", "कोयल"], 1, "मोर भारत का राष्ट्रीय पक्षी है।", "सामान्य ज्ञान", "Easy"),
    ("hi", "भारत का राष्ट्रीय फूल कौन सा है?", ["गुलाब", "कमल", "सूरजमुखी", "चमेली"], 1, "कमल भारत का राष्ट्रीय फूल है।", "सामान्य ज्ञान", "Easy"),
    ("hi", "भारत का राष्ट्रीय वृक्ष कौन सा है?", ["बरगद", "पीपल", "नीम", "आम"], 0, "बरगद का पेड़ भारत का राष्ट्रीय वृक्ष है।", "सामान्य ज्ञान", "Easy"),
    ("hi", "सूर्य के सबसे निकट कौन सा ग्रह है?", ["शुक्र", "बुध", "मंगल", "पृथ्वी"], 1, "बुध ग्रह सूर्य के सबसे नजदीक स्थित है।", "विज्ञान", "Easy"),
    ("hi", "लाल ग्रह के नाम से किसे जाना जाता है?", ["बृहस्पति", "मंगल", "शनि", "शुक्र"], 1, "मंगल की सतह पर लौह ऑक्साइड होने से यह लाल दिखता है।", "विज्ञान", "Easy"),
    ("hi", "सौरमंडल का सबसे बड़ा ग्रह कौन सा है?", ["पृथ्वी", "मंगल", "बृहस्पति", "शनि"], 2, "बृहस्पति सौरमंडल का सबसे बड़ा ग्रह है।", "विज्ञान", "Easy"),
    ("hi", "विश्व का सबसे बड़ा महाद्वीप कौन सा है?", ["अफ्रीका", "यूरोप", "एशिया", "ऑस्ट्रेलिया"], 2, "क्षेत्रफल और जनसंख्या दोनों में एशिया सबसे बड़ा महाद्वीप है।", "भूगोल", "Easy"),
    ("hi", "विश्व का सबसे बड़ा महासागर कौन सा है?", ["हिंद महासागर", "अटलांटिक महासागर", "प्रशांत महासागर", "आर्कटिक महासागर"], 2, "प्रशांत महासागर दुनिया का सबसे बड़ा और गहरा महासागर है।", "भूगोल", "Easy"),
    ("hi", "भारत की सबसे लंबी नदी कौन सी है?", ["यमुना", "गंगा", "नर्मदा", "गोदावरी"], 1, "गंगा भारत की सबसे लंबी नदी है।", "भूगोल", "Easy"),
    ("hi", "भारत का राष्ट्रगान किसने लिखा था?", ["बंकिमचंद्र चटर्जी", "रवींद्रनाथ टैगोर", "कालिदास", "प्रेमचंद"], 1, "जन गण मन की रचना रवींद्रनाथ टैगोर ने की थी।", "साहित्य", "Easy"),
    ("hi", "भारत के प्रथम प्रधानमंत्री कौन थे?", ["महात्मा गांधी", "जवाहरलाल नेहरू", "सरदार पटेल", "राजेंद्र प्रसाद"], 1, "पंडित जवाहरलाल नेहरू स्वतंत्र भारत के प्रथम प्रधानमंत्री थे।", "इतिहास", "Easy"),
    ("hi", "भारतीय संविधान का जनक किसे कहा जाता है?", ["महात्मा गांधी", "भीमराव आंबेडकर", "जवाहरलाल नेहरू", "सुभाषचंद्र बोस"], 1, "डॉ. भीमराव आंबेडकर संविधान प्रारूप समिति के अध्यक्ष थे।", "इतिहास", "Medium"),
    ("hi", "मानव शरीर का सबसे बड़ा अंग कौन सा है?", ["हृदय", "यकृत", "त्वचा", "मस्तिष्क"], 2, "त्वचा मानव शरीर का सबसे बड़ा बाहरी अंग है।", "विज्ञान", "Easy"),
    ("hi", "पौधे भोजन किस प्रक्रिया से बनाते हैं?", ["श्वसन", "प्रकाश संश्लेषण", "वाष्पोत्सर्जन", "पाचन"], 1, "पौधे सूर्य के प्रकाश में प्रकाश संश्लेषण द्वारा भोजन बनाते हैं।", "विज्ञान", "Easy"),
    ("hi", "जापान की राजधानी क्या है?", ["सोल", "बीजिंग", "टोक्यो", "बैंकॉक"], 2, "टोक्यो जापान की राजधानी है।", "भूगोल", "Easy"),
    ("hi", "क्षेत्रफल के अनुसार भारत का सबसे बड़ा राज्य कौन सा है?", ["महाराष्ट्र", "मध्य प्रदेश", "राजस्थान", "उत्तर प्रदेश"], 2, "क्षेत्रफल की दृष्टि से राजस्थान भारत का सबसे बड़ा राज्य है।", "भूगोल", "Easy"),
    ("hi", "विश्व की सबसे ऊँची पर्वत चोटी कौन सी है?", ["कंचनजंगा", "माउंट एवरेस्ट", "नंदा देवी", "धौलागिरी"], 1, "माउंट एवरेस्ट दुनिया की सबसे ऊँची चोटी है।", "भूगोल", "Easy"),
    ("hi", "एक वयस्क मानव शरीर में कितनी हड्डियाँ होती हैं?", ["दो सौ", "दो सौ छह", "दो सौ दस", "दो सौ बारह"], 1, "एक वयस्क मानव के शरीर में दो सौ छह हड्डियाँ होती हैं।", "विज्ञान", "Easy"),
    ("hi", "ताजमहल किस शहर में स्थित है?", ["जयपुर", "आगरा", "लखनऊ", "दिल्ली"], 1, "ताजमहल उत्तर प्रदेश के आगरा शहर में स्थित है।", "इतिहास", "Easy"),
    ("hi", "सूर्य के प्रकाश से शरीर में कौन सा विटामिन बनता है?", ["विटामिन क", "विटामिन ख", "विटामिन ग", "विटामिन घ"], 3, "धूप से शरीर में विटामिन डी का निर्माण होता है।", "विज्ञान", "Medium"),

    # ------------------------------------------------------------------
    # TELUGU (te) — 100% Pure Telugu (No English mixing!)
    # ------------------------------------------------------------------
    ("te", "భారతదేశ రాజధాని ఏది?", ["ముంబై", "న్యూఢిల్లీ", "కోల్‌కతా", "చెన్నై"], 1, "న్యూఢిల్లీ భారతదేశ రాజధాని నగరం.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "భారతదేశ జాతీయ జంతువు ఏది?", ["సింహం", "పులి", "ఏనుగు", "జింక"], 1, "పులి భారతదేశ జాతీయ జంతువు.", "సాధారణ జ్ఞానం", "Easy"),
    ("te", "భారతదేశ జాతీయ పక్షి ఏది?", ["చిలుక", "నెమలి", "కోకిల", "పావురం"], 1, "నెమలి భారతదేశ జాతీయ పక్షి.", "సాధారణ జ్ఞానం", "Easy"),
    ("te", "భారతదేశ జాతీయ పుష్పం ఏది?", ["గులాబీ", "కమలం", "సూర్యకాంతి", "మల్లె"], 1, "కమలం భారతదేశ జాతీయ పుష్పం.", "సాధారణ జ్ఞానం", "Easy"),
    ("te", "సూర్యునికి అత్యంత సమీపంలో ఉన్న గ్రహం ఏది?", ["శుక్రుడు", "బుధుడు", "కుజుడు", "భూమి"], 1, "సౌర కుటుంబంలో బుధుడు సూర్యునికి అత్యంత దగ్గరగా ఉంటాడు.", "విజ్ఞానం", "Easy"),
    ("te", "ఎర్ర గ్రహం అని ఏ గ్రహాన్ని పిలుస్తారు?", ["గురుడు", "కుజుడు", "శని", "శుక్రుడు"], 1, "ఇనుప ఆక్సైడ్ వల్ల కుజ గ్రహం ఎర్రగా కనిపిస్తుంది.", "విజ్ఞానం", "Easy"),
    ("te", "సౌర కుటుంబంలో అతిపెద్ద గ్రహం ఏది?", ["భూమి", "కుజుడు", "గురుడు", "శని"], 2, "గురు గ్రహం సౌర కుటుంబంలో అతిపెద్ద గ్రహం.", "విజ్ఞానం", "Easy"),
    ("te", "ప్రపంచంలో అతిపెద్ద ఖండం ఏది?", ["ఆఫ్రికా", "యూరప్", "ఆసియా", "ఆస్ట్రేలియా"], 2, "విస్తీర్ణం మరియు జనాభాలో ఆసియా అతిపెద్ద ఖండం.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "ప్రపంచంలో అతిపెద్ద మహాసముద్రం ఏది?", ["హిందూ మహాసముద్రం", "అట్లాంటిక్ మహాసముద్రం", "పసిఫిక్ మహాసముద్రం", "ఆర్కిటిక్ మహాసముద్రం"], 2, "పసిఫిక్ మహాసముద్రం ప్రపంచంలోనే అతిపెద్దది మరియు లోతైనది.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "భారతదేశంలో అత్యంత పొడవైన నది ఏది?", ["యమున", "గంగ", "గోదావరి", "కృష్ణ"], 1, "గంగా నది భారతదేశంలో అత్యంత పొడవైన నది.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "భారత జాతీయ గీతాన్ని రచించిన వారు ఎవరు?", ["బంకించంద్ర ఛటర్జీ", "రవీంద్రనాథ్ ఠాగూర్", "కాళిదాసు", "గురజాడ"], 1, "రవీంద్రనాథ్ ఠాగూర్ జనగణమన గీతాన్ని రచించారు.", "సాహిత్యం", "Easy"),
    ("te", "భారతదేశ మొదటి ప్రధానమంత్రి ఎవరు?", ["మహాత్మా గాంధీ", "జవహర్‌లాల్ నెహ్రూ", "సర్దార్ పటేల్", "రాజేంద్ర ప్రసాద్"], 1, "జవహర్‌లాల్ నెహ్రూ స్వతంత్ర భారత తొలి ప్రధానమంత్రి.", "చరిత్ర", "Easy"),
    ("te", "భారత రాజ్యాంగ పితామహుడు ఎవరు?", ["మహాత్మా గాంధీ", "భీమ్‌రావ్ అంబేద్కర్", "జవహర్‌లాల్ నెహ్రూ", "సుభాష్ చంద్రబోస్"], 1, "డాక్టర్ భీమ్‌రావ్ అంబేద్కర్ భారత రాజ్యాంగ రూపకర్త.", "చరిత్ర", "Medium"),
    ("te", "మానవ శరీరంలో అతిపెద్ద అవయవం ఏది?", ["గుండె", "కాలేయం", "చర్మం", "మెదడు"], 2, "చర్మం మానవ శరీరంలో అతిపెద్ద అవయవం.", "విజ్ఞానం", "Easy"),
    ("te", "మొక్కలు ఆహారాన్ని తయారు చేసే ప్రక్రియ ఏది?", ["శ్వాసక్రియ", "కిరణజన్య సంయోగక్రియ", "జీర్ణక్రియ", "భాష్పీభవనం"], 1, "సూర్యకాంతి సహాయంతో మొక్కలు కిరణజన్య సంయోగక్రియ ద్వారా ఆహారాన్ని తయారు చేస్తాయి.", "విజ్ఞానం", "Easy"),
    ("te", "జపాన్ దేశ రాజధాని ఏది?", ["సియోల్", "బీజింగ్", "టోక్యో", "బ్యాంకాక్"], 2, "టోక్యో జపాన్ రాజధాని నగరం.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "విస్తీర్ణంలో భారతదేశంలో అతిపెద్ద రాష్ట్రం ఏది?", ["మహారాష్ట్ర", "మధ్యప్రదేశ్", "రాజస్థాన్", "ఉత్తరప్రదేశ్"], 2, "రాజస్థాన్ విస్తీర్ణంలో భారతదేశంలో అతిపెద్ద రాష్ట్రం.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "ప్రపంచంలో అత్యంత ఎత్తైన పర్వత శిఖరం ఏది?", ["కాంచనగంగ", "మౌంట్ ఎవరెస్ట్", "నందాదేవి", "తిరుమల"], 1, "మౌంట్ ఎవరెస్ట్ ప్రపంచంలోనే అత్యంత ఎత్తైన శిఖరం.", "భూగోళశాస్త్రం", "Easy"),
    ("te", "రక్తాన్ని శుద్ధి చేసే మానవ అవయవం ఏది?", ["గుండె", "మూత్రపిండం", "కడుపు", "చెవి"], 1, "మూత్రపిండాలు రక్తాన్ని వడపోసి శుద్ధి చేస్తాయి.", "విజ్ఞానం", "Easy"),
    ("te", "తాజ్‌మహల్ ఏ నగరంలో ఉంది?", ["జైపూర్", "ఆగ్రా", "హైదరాబాద్", "ఢిల్లీ"], 1, "తాజ్‌మహల్ ఉత్తరప్రదేశ్‌లోని ఆగ్రాలో ఉంది.", "చరిత్ర", "Easy"),
    ("te", "ఒక వారంలో ఎన్ని రోజులు ఉంటాయి?", ["ఐదు", "ఆరు", "ఏడు", "ఎనిమిది"], 2, "ఒక వారంలో ఏడు రోజులు ఉంటాయి.", "సాధారణ జ్ఞానం", "Easy"),

    # ------------------------------------------------------------------
    # KANNADA (kn) — 100% Pure Kannada (No English mixing!)
    # ------------------------------------------------------------------
    ("kn", "ಭಾರತದ ರಾಜಧಾನಿ ಯಾವುದು?", ["ಮುಂಬೈ", "ನವದೆಹಲಿ", "ಕೋಲ್ಕತ್ತಾ", "ಚೆನ್ನೈ"], 1, "ನವದೆಹಲಿ ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ರಾಜಧಾನಿಯಾಗಿದೆ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ಕರ್ನಾಟಕದ ರಾಜಧಾನಿ ಯಾವುದು?", ["ಮೈಸೂರು", "ಬೆಂಗಳೂರು", "ಹುಬ್ಬಳ್ಳಿ", "ಮಂಗಳೂರು"], 1, "ಬೆಂಗಳೂರು ಕರ್ನಾಟಕದ ರಾಜಧಾನಿ ನಗರವಾಗಿದೆ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಪ್ರಾಣಿ ಯಾವುದು?", ["ಸಿಂಹ", "ಹುಲಿ", "ಆನೆ", "ಜಿಂಕೆ"], 1, "ಹುಲಿ ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಪ್ರಾಣಿಯಾಗಿದೆ.", "ಸಾಮಾನ್ಯ ಜ್ಞಾನ", "Easy"),
    ("kn", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಪಕ್ಷಿ ಯಾವುದು?", ["ಗಿಳಿ", "ನವಿಲು", "ಕೋಗಿಲೆ", "ಪಾರಿವಾಳ"], 1, "ನವಿಲು ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಪಕ್ಷಿಯಾಗಿದೆ.", "ಸಾಮಾನ್ಯ ಜ್ಞಾನ", "Easy"),
    ("kn", "ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಹೂವು ಯಾವುದು?", ["ಗುಲಾಬಿ", "ಕಮಲ", "ಸೂರ್ಯಕಾಂತಿ", "ಮಲ್ಲಿಗೆ"], 1, "ಕಮಲ ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಹೂವಾಗಿದೆ.", "ಸಾಮಾನ್ಯ ಜ್ಞಾನ", "Easy"),
    ("kn", "ಸೂರ್ಯನಿಗೆ ಅತ್ಯಂತ ಹತ್ತಿರವಿರುವ ಗ್ರಹ ಯಾವುದು?", ["ಶುಕ್ರ", "ಬುಧ", "ಮಂಗಳ", "ಭೂಮಿ"], 1, "ಸೌರಮಂಡಲದಲ್ಲಿ ಬುಧ ಗ್ರಹ ಸೂರ್ಯನಿಗೆ ಅತ್ಯಂತ ಸಮೀಪದಲ್ಲಿದೆ.", "ವಿಜ್ಞಾನ", "Easy"),
    ("kn", "ಕೆಂಪು ಗ್ರಹ ಎಂದು ಯಾವ ಗ್ರಹವನ್ನು ಕರೆಯುತ್ತಾರೆ?", ["ಗುರು", "ಮಂಗಳ", "ಶನಿ", "ಶುಕ್ರ"], 1, "ಕಬ್ಬಿಣದ ಆಕ್ಸೈಡ್‌ನಿಂದ ಮಂಗಳ ಗ್ರಹ ಕೆಂಪಾಗಿ ಕಾಣುತ್ತದೆ.", "ವಿಜ್ಞಾನ", "Easy"),
    ("kn", "ಸೌರಮಂಡಲದ ಅತ್ಯಂತ ದೊಡ್ಡ ಗ್ರಹ ಯಾವುದು?", ["ಭೂಮಿ", "ಮಂಗಳ", "ಗುರು", "ಶನಿ"], 2, "ಗುರು ಗ್ರಹವು ಸೌರಮಂಡಲದ ಅತ್ಯಂತ ದೊಡ್ಡ ಗ್ರಹವಾಗಿದೆ.", "ವಿಜ್ಞಾನ", "Easy"),
    ("kn", "ವಿಶ್ವದ ಅತ್ಯಂತ ದೊಡ್ಡ ಖಂಡ ಯಾವುದು?", ["ಆಫ್ರಿಕಾ", "ಯುರೋಪ್", "ಏಷ್ಯಾ", "ಆಸ್ಟ್ರೇಲಿಯಾ"], 2, "ವಿಸ್ತೀರ್ಣ ಮತ್ತು ಜನಸಂಖ್ಯೆಯಲ್ಲಿ ಏಷ್ಯಾ ಅತ್ಯಂತ ದೊಡ್ಡ ಖಂಡ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ವಿಶ್ವದ ಅತ್ಯಂತ ದೊಡ್ಡ ಮಹಾಸಾಗರ ಯಾವುದು?", ["ಹಿಂದೂ ಮಹಾಸಾಗರ", "ಅಟ್ಲಾಂಟಿಕ್ ಮಹಾಸಾಗರ", "ಪೆಸಿಫಿಕ್ ಮಹಾಸಾಗರ", "ಆರ್ಕ್ಟಿಕ್ ಮಹಾಸಾಗರ"], 2, "ಪೆಸಿಫಿಕ್ ಮಹಾಸಾಗರ ವಿಶ್ವದ ಅತ್ಯಂತ ದೊಡ್ಡ ಮತ್ತು ಆಳವಾದ ಸಾಗರ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ಭಾರತದ ಅತ್ಯಂತ ಉದ್ದವಾದ ನದಿ ಯಾವುದು?", ["ಯಮುನಾ", "ಗಂಗಾ", "ಕಾವೇರಿ", "ಕೃಷ್ಣಾ"], 1, "ಗಂಗಾ ನದಿ ಭಾರತದ ಅತ್ಯಂತ ಉದ್ದವಾದ ನದಿಯಾಗಿದೆ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ಭಾರತದ ರಾಷ್ಟ್ರಗೀತೆಯನ್ನು ರಚಿಸಿದವರು ಯಾರು?", ["ಬಂಕಿಮಚಂದ್ರ ಚಟರ್ಜಿ", "ರವೀಂದ್ರನಾಥ ಠಾಗೋರ್", "ಕುವೆಂಪು", "ಕಾಳಿದಾಸ"], 1, "ರವೀಂದ್ರನಾಥ ಠಾಗೋರ್ ಅವರು ಜನ ಗಣ ಮನ ಗೀತೆಯನ್ನು ರಚಿಸಿದರು.", "ಸಾಹಿತ್ಯ", "Easy"),
    ("kn", "ಭಾರತದ ಮೊದಲ ಪ್ರಧಾನಮಂತ್ರಿ ಯಾರು?", ["ಮಹಾತ್ಮ ಗಾಂಧಿ", "ಜವಾಹರಲಾಲ್ ನೆಹರು", "ಸರ್ದಾರ್ ಪಟೇಲ್", "ರಾಜೇಂದ್ರ ಪ್ರಸಾದ್"], 1, "ಜವಾಹರಲಾಲ್ ನೆಹರು ಸ್ವತಂತ್ರ ಭಾರತದ ಮೊದಲ ಪ್ರಧಾನಿಯಾಗಿದ್ದರು.", "ಇತಿಹಾಸ", "Easy"),
    ("kn", "ಭಾರತೀಯ ಸಂವಿಧಾನದ ಶಿಲ್ಪಿ ಯಾರು?", ["ಮಹಾತ್ಮ ಗಾಂಧಿ", "ಭೀಮರಾವ್ ಅಂಬೇಡ್ಕರ್", "ಜವಾಹರಲಾಲ್ ನೆಹರು", "ಸುಭಾಷ್ ಚಂದ್ರಬೋಸ್"], 1, "ಡಾ. ಭೀಮರಾವ್ ಅಂಬೇಡ್ಕರ್ ಭಾರತದ ಸಂವಿಧಾನದ ಶಿಲ್ಪಿಯಾಗಿದ್ದಾರೆ.", "ಇತಿಹಾಸ", "Medium"),
    ("kn", "ಮಾನವ ದೇಹದ ಅತ್ಯಂತ ದೊಡ್ಡ ಅಂಗ ಯಾವುದು?", ["ಹೃದಯ", "ಯಕೃತ್ತು", "ಚರ್ಮ", "ಮೆದುಳು"], 2, "ಚರ್ಮವು ಮಾನವ ದೇಹದ ಅತ್ಯಂತ ದೊಡ್ಡ ಅಂಗವಾಗಿದೆ.", "ವಿಜ್ಞಾನ", "Easy"),
    ("kn", "ಸಸ್ಯಗಳು ಆಹಾರ ತಯಾರಿಸುವ ಪ್ರಕ್ರಿಯೆಯ ಹೆಸರೇನು?", ["ಶ್ವಾಸಕ್ರಿಯೆ", "ದ್ಯುತಿಸಂಶ್ಲೇಷಣೆ", "ಜೀರ್ಣಕ್ರಿಯೆ", "ಬಾಷ್ಪೀಕರಣ"], 1, "ಸೂರ್ಯನ ಬೆಳಕಿನಲ್ಲಿ ಸಸ್ಯಗಳು ದ್ಯುತಿಸಂಶ್ಲೇಷಣೆಯಿಂದ ಆಹಾರ ತಯಾರಿಸುತ್ತವೆ.", "ವಿಜ್ಞಾನ", "Easy"),
    ("kn", "ಜಪಾನ್ ದೇಶದ ರಾಜಧಾನಿ ಯಾವುದು?", ["ಸಿಯೋಲ್", "ಬೀಜಿಂಗ್", "ಟೋಕಿಯೋ", "ಬ್ಯಾಂಕಾಕ್"], 2, "ಟೋಕಿಯೋ ಜಪಾನ್ ದೇಶದ ರಾಜಧಾನಿಯಾಗಿದೆ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ವಿಸ್ತೀರ್ಣದಲ್ಲಿ ಭಾರತದ ಅತ್ಯಂತ ದೊಡ್ಡ ರಾಜ್ಯ ಯಾವುದು?", ["ಮಹಾರಾಷ್ಟ್ರ", "ಮಧ್ಯಪ್ರದೇಶ", "ರಾಜಸ್ಥಾನ", "ಉತ್ತರಪ್ರದೇಶ"], 2, "ರಾಜಸ್ಥಾನ ಭಾರತದ ಅತ್ಯಂತ ದೊಡ್ಡ ರಾಜ್ಯವಾಗಿದೆ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ವಿಶ್ವದ ಅತ್ಯಂತ ಎತ್ತರವಾದ ಪರ್ವತ ಶಿಖರ ಯಾವುದು?", ["ಕಾಂಚನಗಂಗಾ", "ಮೌಂಟ್ ಎವರೆಸ್ಟ್", "ನಂದಾದೇವಿ", "ಮುಳ್ಳಯ್ಯನಗಿರಿ"], 1, "ಮೌಂಟ್ ಎವರೆಸ್ಟ್ ವಿಶ್ವದ ಅತ್ಯಂತ ಎತ್ತರವಾದ ಶಿಖರವಾಗಿದೆ.", "ಭೂಗೋಳಶಾಸ್ತ್ರ", "Easy"),
    ("kn", "ರಕ್ತವನ್ನು ಶುದ್ಧೀಕರಿಸುವ ಮಾನವ ಅಂಗ ಯಾವುದು?", ["ಹೃದಯ", "ಮೂತ್ರಪಿಂಡ", "ಹೊಟ್ಟೆ", "ಕಿವಿ"], 1, "ಮೂತ್ರಪಿಂಡಗಳು ರಕ್ತದಲ್ಲಿರುವ ತ್ಯಾಜ್ಯವನ್ನು ಶುದ್ಧೀಕರಿಸುತ್ತವೆ.", "ವಿಜ್ಞಾನ", "Easy"),
    ("kn", "ತಾಜ್ ಮಹಲ್ ಯಾವ ನಗರದಲ್ಲಿದೆ?", ["ಜೈಪುರ", "ಆಗ್ರಾ", "ಮೈಸೂರು", "ದೆಹಲಿ"], 1, "ತಾಜ್ ಮಹಲ್ ಉತ್ತರಪ್ರದೇಶದ ಆಗ್ರಾದಲ್ಲಿದೆ.", "ಇತಿಹಾಸ", "Easy"),
]

# ==============================================================================
# STRUCTURED 6-LANGUAGE EXPANSION -> EXACTLY 1,800 UNIQUE QUESTIONS PER LANGUAGE
# ==============================================================================
import random as _random

from questions_data_gk import (
    BOOKS,
    EXTRA_GK_PAIRS,
    HISTORY_YEARS,
    INDIA_FACTS,
    INDIA_STATES,
    INVENTIONS,
    LANDMARKS,
    SCIENCE_UNITS,
    SPORTS_TEAM_SIZES,
    SPORTS_TROPHIES,
    WORLD_RIVERS,
)
from questions_data_expand import REV_TPL, generate_exact_math_questions
import questions_data_ta as _ta
from questions_data_world import (
    CONTINENTS,
    WORLD_CAPITALS,
    WORLD_CONTINENTS,
    WORLD_CURRENCIES,
)

_LANG_IDX = {"en": 0, "ml": 1, "hi": 2, "te": 3, "kn": 4}

# Pure native-script category labels
_CAT = {
    "geo": ("Geography", "ഭൂമിശാസ്ത്രം", "भूगोल", "భూగోళశాస్త్రం", "ಭೂಗೋಳಶಾಸ್ತ್ರ"),
    "sci": ("Science", "ശാസ്ത്രം", "विज्ञान", "విజ్ఞానం", "ವಿಜ್ಞಾನ"),
    "his": ("History", "ചരിത്രം", "इतिहास", "చరిత్ర", "ಇತಿಹಾಸ"),
    "lit": ("Literature", "സാഹിത്യം", "साहित्य", "సాహిత్యం", "ಸಾಹಿತ್ಯ"),
    "spt": ("Sports", "കായികം", "खेल", "క్రీడలు", "ಕ್ರೀಡೆ"),
    "cul": ("Culture", "സംസ്കാരം", "संस्कृति", "సంస్కృతి", "ಸಂಸ್ಕೃತಿ"),
    "gk": ("General Knowledge", "പൊതുവിജ്ഞാനം", "सामान्य ज्ञान", "సాధారణ జ్ఞానం", "ಸಾಮಾನ್ಯ ಜ್ಞಾನ"),
}

# Pure native-script templates (q_fmt, exp_fmt) per topic & language
_TPL = {
    "world_cap": (
        ("What is the capital of {a}?", "{b} is the capital of {a}."),
        ("{a} എന്ന രാജ്യത്തിന്റെ തലസ്ഥാനം ഏതാണ്?", "{b} ആണ് {a} രാജ്യത്തിന്റെ തലസ്ഥാനം."),
        ("{a} की राजधानी क्या है?", "{b}, {a} की राजधानी है।"),
        ("{a} దేశ రాజధాని ఏది?", "{b} {a} దేశ రాజధాని నగరం."),
        ("{a} ದೇಶದ ರಾಜಧಾನಿ ಯಾವುದು?", "{b} {a} ದೇಶದ ರಾಜಧಾನಿಯಾಗಿದೆ."),
    ),
    "world_cur": (
        ("What is the official currency of {a}?", "{b} is the currency used in {a}."),
        ("{a} എന്ന രാജ്യത്തിന്റെ ഔദ്യോഗിക നാണയം ഏതാണ്?", "{b} ആണ് {a} രാജ്യത്തിന്റെ നാണയം."),
        ("{a} की आधिकारिक मुद्रा क्या है?", "{b}, {a} की आधिकारिक मुद्रा है।"),
        ("{a} దేశ అధికారిక కరెన్సీ ఏది?", "{b} {a} దేశ కరెన్సీ."),
        ("{a} ದೇಶದ ಅಧಿಕೃತ ಕರೆನ್ಸಿ ಯಾವುದು?", "{b} {a} ದೇಶದ ಕರೆನ್ಸಿಯಾಗಿದೆ."),
    ),
    "world_cont": (
        ("In which continent is {a} located?", "{a} is located in {b}."),
        ("{a} ഏത് ഭൂഖണ്ഡത്തിലാണ് സ്ഥിതി ചെയ്യുന്നത്?", "{a} സ്ഥിതി ചെയ്യുന്നത് {b} ഭൂഖണ്ഡത്തിലാണ്."),
        ("{a} किस महाद्वीप में स्थित है?", "{a}, {b} महाद्वीप में स्थित है।"),
        ("{a} ఏ ఖండంలో ఉంది?", "{a} {b} ఖండంలో ఉంది."),
        ("{a} ಯಾವ ಖಂಡದಲ್ಲಿದೆ?", "{a} {b} ಖಂಡದಲ್ಲಿದೆ."),
    ),
    "india_state": (
        ("What is the capital of {a} in India?", "{b} is the capital of {a}."),
        ("ഇന്ത്യയിലെ {a} എന്നതിന്റെ തലസ്ഥാനം ഏതാണ്?", "{b} ആണ് {a} പ്രദേശത്തിന്റെ തലസ്ഥാനം."),
        ("भारत में {a} की राजधानी क्या है?", "{b}, {a} की राजधानी है।"),
        ("భారతదేశంలోని {a} రాజధాని ఏది?", "{b} {a} రాజధాని నగరం."),
        ("ಭಾರತದ {a} ರಾಜಧಾನಿ ಯಾವುದು?", "{b} {a} ರಾಜಧಾನಿಯಾಗಿದೆ."),
    ),
    "invention": (
        ("Who is credited with {a}?", "{b} is credited with {a}."),
        ("{a} എന്നതുമായി ബന്ധപ്പെട്ട ശാസ്ത്രജ്ഞൻ ആരാണ്?", "{b} ആണ് {a} കണ്ടെത്തിയത്."),
        ("{a} से जुड़े वैज्ञानिक या आविष्कारक कौन हैं?", "{b}, {a} के लिए जाने जाते हैं।"),
        ("{a} తో సంబంధం ఉన్న శాస్త్రవేత్త ఎవరు?", "{b} {a} ను ఆవిష్కరించారు."),
        ("{a} ಇದರೊಂದಿಗೆ ಸಂಬಂಧಿಸಿದ ವಿಜ್ಞಾನಿ ಯಾರು?", "{b} {a} ಅನ್ನು ಕಂಡುಹಿಡಿದರು."),
    ),
    "book": (
        ("Who wrote the famous book {a}?", "{b} wrote {a}."),
        ("{a} എന്ന പ്രശസ്ത കൃതി രചിച്ചത് ആരാണ്?", "{b} ആണ് {a} രചിച്ചത്."),
        ("प्रसिद्ध पुस्तक {a} के लेखक कौन हैं?", "{b} ने {a} लिखी है।"),
        ("{a} అనే ప్రసిద్ధ పుస్తకాన్ని ఎవరు రచించారు?", "{b} {a} రచించారు."),
        ("{a} ಎಂಬ ಪ್ರಸಿದ್ಧ ಕೃತಿಯನ್ನು ಬರೆದವರು ಯಾರು?", "{b} {a} ಬರೆದಿದ್ದಾರೆ."),
    ),
    "landmark": (
        ("In which country is {a} located?", "{a} is located in {b}."),
        ("{a} ഏത് രാജ്യത്താണ് സ്ഥിതി ചെയ്യുന്നത്?", "{a} സ്ഥിതി ചെയ്യുന്നത് {b} രാജ്യത്താണ്."),
        ("{a} किस देश में स्थित है?", "{a}, {b} देश में स्थित है।"),
        ("{a} ఏ దేశంలో ఉంది?", "{a} {b} దేశంలో ఉంది."),
        ("{a} ಯಾವ ದೇಶದಲ್ಲಿದೆ?", "{a} {b} ದೇಶದಲ್ಲಿದೆ."),
    ),
    "india_fact": (
        ("Which Indian state is famous for {a}?", "{a} is famously associated with {b}."),
        ("{a} എന്നതുമായി ബന്ധപ്പെട്ട ഇന്ത്യൻ സംസ്ഥാനം ഏതാണ്?", "{b} സംസ്ഥാനമാണ് {a} എന്നതുമായി പ്രശസ്തം."),
        ("{a} भारत के किस राज्य से प्रसिद्ध रूप से जुड़ा है?", "{a} का संबंध {b} राज्य से है।"),
        ("{a} ఏ భారత రాష్ట్రానికి ప్రసిద్ధి?", "{a} {b} రాష్ట్రానికి చెందినది."),
        ("{a} ಯಾವ ಭಾರತೀಯ ರಾಜ್ಯಕ್ಕೆ ಪ್ರಸಿದ್ಧವಾಗಿದೆ?", "{a} {b} ರಾಜ್ಯಕ್ಕೆ ಸೇರಿದೆ."),
    ),
    "unit": (
        ("What is the standard unit used to measure {a}?", "{b} is used to measure {a}."),
        ("{a} അളക്കാൻ ഉപയോഗിക്കുന്ന ഏകകം ഏതാണ്?", "{b} ആണ് {a} അളക്കുന്ന ഏകകം."),
        ("{a} मापने की मानक इकाई क्या है?", "{b} का उपयोग {a} मापने में होता है।"),
        ("{a} ను కొలిచే ప్రామాణిక ప్రమాణం ఏది?", "{a} ను {b} ప్రమాణంలో కొలుస్తారు."),
        ("{a} ಅಳೆಯಲು ಬಳಸುವ ಮಾನಕ ಘಟಕ ಯಾವುದು?", "{a} ಅಳೆಯಲು {b} ಘಟಕವನ್ನು ಬಳಸುತ್ತಾರೆ."),
    ),
    "history_yr": (
        ("In which year did {a} take place?", "{a} took place in {b}."),
        ("{a} നടന്ന വർഷം ഏതാണ്?", "{b} വർഷത്തിലാണ് {a} നടന്നത്."),
        ("{a} किस वर्ष हुआ था?", "{a} वर्ष {b} में हुआ था।"),
        ("{a} ఏ సంవత్సరంలో జరిగింది?", "{a} {b} సంవత్సరంలో జరిగింది."),
        ("{a} ಯಾವ ವರ್ಷದಲ್ಲಿ ನಡೆಯಿತು?", "{a} {b} ವರ್ಷದಲ್ಲಿ ನಡೆಯಿತು."),
    ),
    "team_size": (
        ("How many players per team play on the field in {a}?", "Each team fields {b} players in {a}."),
        ("{a} കളിയിൽ ഒരു ടീമിൽ എത്ര കളിക്കാർ കളത്തിലിറങ്ങുന്നു?", "{a} കളിയിൽ ഒരു ടീമിൽ {b} കളിക്കാരാണുള്ളത്."),
        ("{a} खेल में एक टीम में कितने खिलाड़ी मैदान पर होते हैं?", "{a} में एक टीम में {b} खिलाड़ी होते हैं।"),
        ("{a} క్రీడలో ఒక జట్టులో ఎంతమంది ఆటగాళ్లు ఉంటారు?", "{a} లో ఒక జట్టులో {b} మంది ఆటగాళ్లు ఉంటారు."),
        ("{a} ಆಟದಲ್ಲಿ ಒಂದು ತಂಡದಲ್ಲಿ ಎಷ್ಟು ಆಟಗಾರರು ಇರುತ್ತಾರೆ?", "{a} ಆಟದಲ್ಲಿ ಒಂದು ತಂಡದಲ್ಲಿ {b} ಆಟಗಾರರಿರುತ್ತಾರೆ."),
    ),
    "trophy": (
        ("The {a} is associated with which sport?", "{a} is a famous trophy in {b}."),
        ("{a} ഏത് കായിക ഇനവുമായി ബന്ധപ്പെട്ടതാണ്?", "{a} {b} കായിക ഇനവുമായി ബന്ധപ്പെട്ടതാണ്."),
        ("{a} किस खेल से संबंधित है?", "{a}, {b} खेल से संबंधित है।"),
        ("{a} ఏ క్రీడకు సంబంధించినది?", "{a} {b} క్రీడకు సంబంధించినది."),
        ("{a} ಯಾವ ಕ್ರೀಡೆಗೆ ಸಂಬಂಧಿಸಿದೆ?", "{a} {b} ಕ್ರೀಡೆಗೆ ಸಂಬಂಧಿಸಿದೆ."),
    ),
    "river": (
        ("Through which country does the famous river {a} flow?", "The river {a} flows through {b}."),
        ("{a} എന്ന പ്രശസ്ത നദി ഒഴുകുന്ന രാജ്യം ഏതാണ്?", "{a} നദി ഒഴുകുന്നത് {b} രാജ്യത്തൂടെയാണ്."),
        ("प्रसिद्ध नदी {a} किस देश में बहती है?", "{a} नदी {b} देश में बहती है।"),
        ("ప్రసిద్ధ నది {a} ఏ దేశంలో ప్రవహిస్తుంది?", "{a} నది {b} దేశంలో ప్రవహిస్తుంది."),
        ("ಪ್ರಸಿದ್ಧ ನದಿ {a} ಯಾವ ದೇಶದಲ್ಲಿ ಹರಿಯುತ್ತದೆ?", "{a} ನದಿ {b} ದೇಶದಲ್ಲಿ ಹರಿಯುತ್ತದೆ."),
    ),
    "extra_gk": (
        ("Which of the following is known as {a}?", "{b} is known as {a}."),
        ("{a} എന്ന് അറിയപ്പെടുന്നത് താഴെ പറയുന്നവയിൽ ഏതാണ്?", "{b} ആണ് {a} എന്ന് അറിയപ്പെടുന്നത്."),
        ("निम्न में से किसे {a} के नाम से जाना जाता है?", "{b} को {a} कहा जाता है।"),
        ("కింది వాటిలో {a} గా పిలువబడేది ఏది?", "{b} ను {a} అని పిలుస్తారు."),
        ("ಕೆಳಗಿನವುಗಳಲ್ಲಿ {a} ಎಂದು ಕರೆಯಲ್ಪಡುವುದು ಯಾವುದು?", "{b} ಅನ್ನು {a} ಎಂದು ಕರೆಯುತ್ತಾರೆ."),
    ),
}


def _pick_options(correct: str, pool: List[str], rng: _random.Random) -> Tuple[List[str], int]:
    """Select 3 unique plausible distractors from same semantic pool & shuffle deterministically."""
    unique_pool: List[str] = []
    seen = {correct}
    for cand in pool:
        if cand not in seen:
            seen.add(cand)
            unique_pool.append(cand)
    distractors = rng.sample(unique_pool, 3)
    opts = [correct] + distractors
    rng.shuffle(opts)
    return opts, opts.index(correct)


def _build_per_language(curated: List[QuestionRecord], target: int = 1800) -> List[QuestionRecord]:
    by_lang: Dict[str, List[QuestionRecord]] = {l: [] for l in LANGUAGE_ORDER}
    seen_q: Dict[str, set] = {l: set() for l in LANGUAGE_ORDER}

    def _add(rec: QuestionRecord) -> None:
        lang, q_txt = rec[0], rec[1].strip()
        if len(by_lang[lang]) >= target:
            return
        norm = q_txt.lower()
        if norm in seen_q[lang]:
            return
        seen_q[lang].add(norm)
        by_lang[lang].append(rec)

    def _unique_reverse_pairs(pairs: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
        """Keep ONLY strict 1-to-1 pairs so reverse questions never have ambiguous multiple correct answers."""
        counts_b: Dict[str, int] = {}
        for _, b in pairs:
            counts_b[b] = counts_b.get(b, 0) + 1
        return [(a, b) for a, b in pairs if counts_b[b] == 1]

    # 1. Preserve all curated classic questions first
    for rec in curated:
        _add(rec)

    # Deterministic RNG per language so option ordering is stable across restarts
    def _build_for_lang(lang: str) -> None:
        li = _LANG_IDX[lang]
        rng = _random.Random(f"quizora_1800_{lang}")

        def _emit(tpl_key: str, pairs: List[Tuple[str, str]], pool: List[str], cat_key: str, diff: str) -> None:
            q_fmt, e_fmt = _TPL[tpl_key][li]
            cat_name = _CAT[cat_key][li]
            for a, b in pairs:
                if len(by_lang[lang]) >= target:
                    return
                opts, c_idx = _pick_options(b, pool, rng)
                _add((lang, q_fmt.format(a=a), opts, c_idx, e_fmt.format(a=a, b=b), cat_name, diff))

        def _emit_rev(tpl_key: str, pairs: List[Tuple[str, str]], cat_key: str, diff: str) -> None:
            if tpl_key not in REV_TPL:
                return
            q_fmt, e_fmt = REV_TPL[tpl_key][lang]
            cat_name = _CAT[cat_key][li]
            a_pool = [a for a, _ in pairs]
            for a, b in _unique_reverse_pairs(pairs):
                if len(by_lang[lang]) >= target:
                    return
                opts, c_idx = _pick_options(a, a_pool, rng)
                _add((lang, q_fmt.format(b=b), opts, c_idx, e_fmt.format(a=a, b=b), cat_name, diff))

        cap_pairs = [(c[li], k[li]) for c, k in WORLD_CAPITALS]
        st_pairs = [(s[li], k[li]) for s, k in INDIA_STATES]
        cur_pairs = [(c[li], u[li]) for c, u in WORLD_CURRENCIES]
        cont_pool = [ct[li] for ct in CONTINENTS]
        cont_pairs = [(c[li], cont_pool[ci]) for c, ci in WORLD_CONTINENTS]
        inv_pairs = [(x[li], y[li]) for x, y in INVENTIONS]
        bk_pairs = [(x[li], y[li]) for x, y in BOOKS]
        lm_pairs = [(x[li], y[li]) for x, y in LANDMARKS]
        if_pairs = [(x[li], y[li]) for x, y in INDIA_FACTS]
        su_pairs = [(x[li], y[li]) for x, y in SCIENCE_UNITS]
        yr_pairs = [(ev[li], yr) for ev, yr in HISTORY_YEARS]
        ts_pairs = [(sp[li], cnt) for sp, cnt in SPORTS_TEAM_SIZES]
        tr_pairs = [(t[li], s[li]) for t, s in SPORTS_TROPHIES]
        rv_pairs = [(r[li], c[li]) for r, c in WORLD_RIVERS]
        ex_pairs = [(a[li], b[li]) for a, b in EXTRA_GK_PAIRS]

        # Forward GK (~598 Qs)
        _emit("world_cap", cap_pairs, [k for _, k in cap_pairs], "geo", "Medium")
        _emit("india_state", st_pairs, [k for _, k in st_pairs], "geo", "Easy")
        _emit("world_cur", cur_pairs, [u for _, u in cur_pairs], "gk", "Medium")
        _emit("world_cont", cont_pairs, cont_pool, "geo", "Easy")
        _emit("invention", inv_pairs, [y for _, y in inv_pairs], "sci", "Medium")
        _emit("book", bk_pairs, [y for _, y in bk_pairs], "lit", "Medium")
        _emit("landmark", lm_pairs, [y for _, y in lm_pairs], "geo", "Easy")
        _emit("india_fact", if_pairs, [y for _, y in if_pairs], "cul", "Medium")
        _emit("unit", su_pairs, [y for _, y in su_pairs], "sci", "Hard")
        _emit("history_yr", yr_pairs, [yr for _, yr in yr_pairs], "his", "Hard")
        _emit("team_size", ts_pairs, ["4", "5", "6", "7", "8", "9", "10", "11", "12", "15"], "spt", "Easy")
        _emit("trophy", tr_pairs, [s for _, s in tr_pairs], "spt", "Medium")
        _emit("river", rv_pairs, [c for _, c in rv_pairs], "geo", "Medium")
        _emit("extra_gk", ex_pairs, [b for _, b in ex_pairs], "sci", "Easy")

        # Verified 1-to-1 Reverse GK (~450+ Qs)
        _emit_rev("world_cap", cap_pairs, "geo", "Medium")
        _emit_rev("india_state", st_pairs, "geo", "Easy")
        _emit_rev("world_cur", cur_pairs, "gk", "Medium")
        _emit_rev("invention", inv_pairs, "sci", "Medium")
        _emit_rev("book", bk_pairs, "lit", "Medium")
        _emit_rev("landmark", lm_pairs, "geo", "Medium")
        _emit_rev("india_fact", if_pairs, "cul", "Medium")
        _emit_rev("unit", su_pairs, "sci", "Hard")
        _emit_rev("history_yr", yr_pairs, "his", "Hard")
        _emit_rev("trophy", tr_pairs, "spt", "Medium")
        _emit_rev("river", rv_pairs, "geo", "Medium")
        _emit_rev("extra_gk", ex_pairs, "sci", "Easy")

        # Exact verified native-script Math, Geometry & Science Unit Conversions -> exact target
        needed = target - len(by_lang[lang])
        if needed > 0:
            for rec in generate_exact_math_questions(lang, needed):
                _add(rec)

    def _build_ta() -> None:
        rng = _random.Random("quizora_1800_ta")
        for q_txt, opts, c_idx, exp, cat_name, diff in _ta.TA_CURATED:
            _add(("ta", q_txt, list(opts), int(c_idx), exp, cat_name, diff))

        def _emit_ta(tpl_key: str, pairs: List[Tuple[str, str]], pool: List[str], cat_key: str, diff: str) -> None:
            q_fmt, e_fmt = _ta.TA_TPL[tpl_key]
            cat_name = _ta.TA_CAT[cat_key]
            for a, b in pairs:
                if len(by_lang["ta"]) >= target:
                    return
                opts, c_idx = _pick_options(b, pool, rng)
                _add(("ta", q_fmt.format(a=a), opts, c_idx, e_fmt.format(a=a, b=b), cat_name, diff))

        def _emit_ta_rev(tpl_key: str, pairs: List[Tuple[str, str]], cat_key: str, diff: str) -> None:
            if tpl_key not in REV_TPL:
                return
            q_fmt, e_fmt = REV_TPL[tpl_key]["ta"]
            cat_name = _ta.TA_CAT[cat_key]
            a_pool = [a for a, _ in pairs]
            for a, b in _unique_reverse_pairs(pairs):
                if len(by_lang["ta"]) >= target:
                    return
                opts, c_idx = _pick_options(a, a_pool, rng)
                _add(("ta", q_fmt.format(b=b), opts, c_idx, e_fmt.format(a=a, b=b), cat_name, diff))

        def _lu(table: Dict[str, str], key: str) -> str:
            return table[key]

        cap_pairs = [(_lu(_ta.TA_COUNTRIES, c[0]), _lu(_ta.TA_CITIES, k[0])) for c, k in WORLD_CAPITALS]
        st_pairs = [(_lu(_ta.TA_STATES, s[0]), _lu(_ta.TA_STATE_CAPS, k[0])) for s, k in INDIA_STATES]
        cur_pairs = [(_lu(_ta.TA_COUNTRIES, c[0]), _lu(_ta.TA_CURRENCIES, u[0])) for c, u in WORLD_CURRENCIES]
        cont_pool = [_lu(_ta.TA_CONTINENTS, ct[0]) for ct in CONTINENTS]
        cont_pairs = [(_lu(_ta.TA_COUNTRIES, c[0]), cont_pool[ci]) for c, ci in WORLD_CONTINENTS]
        inv_pairs = [(_lu(_ta.TA_INV_ITEM, x[0]), _lu(_ta.TA_PEOPLE, y[0])) for x, y in INVENTIONS]
        bk_pairs = [(_lu(_ta.TA_BOOKS, x[0]), _lu(_ta.TA_PEOPLE, y[0])) for x, y in BOOKS]
        lm_pairs = [(_lu(_ta.TA_LANDMARKS, x[0]), _lu(_ta.TA_COUNTRIES, y[0])) for x, y in LANDMARKS]
        if_pairs = [(_lu(_ta.TA_INDIA_FACTS, x[0]), _lu(_ta.TA_STATES, y[0])) for x, y in INDIA_FACTS]
        su_pairs = [(_lu(_ta.TA_UNITS_Q, x[0]), _lu(_ta.TA_UNITS_A, y[0])) for x, y in SCIENCE_UNITS]
        yr_pairs = [(_lu(_ta.TA_HISTORY, ev[0]), yr) for ev, yr in HISTORY_YEARS]
        ts_pairs = [(_lu(_ta.TA_SPORTS, sp[0]), cnt) for sp, cnt in SPORTS_TEAM_SIZES]
        tr_pairs = [(_lu(_ta.TA_TROPHIES, t[0]), _lu(_ta.TA_SPORTS, s[0])) for t, s in SPORTS_TROPHIES]
        rv_pairs = [(_lu(_ta.TA_RIVERS, r[0]), _lu(_ta.TA_COUNTRIES, c[0])) for r, c in WORLD_RIVERS]
        ex_pairs = [(_lu(_ta.TA_EXTRA_Q, a[0]), _lu(_ta.TA_EXTRA_A, b[0])) for a, b in EXTRA_GK_PAIRS]

        # Forward GK
        _emit_ta("world_cap", cap_pairs, [k for _, k in cap_pairs], "geo", "Medium")
        _emit_ta("india_state", st_pairs, [k for _, k in st_pairs], "geo", "Easy")
        _emit_ta("world_cur", cur_pairs, [u for _, u in cur_pairs], "gk", "Medium")
        _emit_ta("world_cont", cont_pairs, cont_pool, "geo", "Easy")
        _emit_ta("invention", inv_pairs, [y for _, y in inv_pairs], "sci", "Medium")
        _emit_ta("book", bk_pairs, [y for _, y in bk_pairs], "lit", "Medium")
        _emit_ta("landmark", lm_pairs, [y for _, y in lm_pairs], "geo", "Easy")
        _emit_ta("india_fact", if_pairs, [y for _, y in if_pairs], "cul", "Medium")
        _emit_ta("unit", su_pairs, [y for _, y in su_pairs], "sci", "Hard")
        _emit_ta("history_yr", yr_pairs, [yr for _, yr in yr_pairs], "his", "Hard")
        _emit_ta("team_size", ts_pairs, ["4", "5", "6", "7", "8", "9", "10", "11", "12", "15"], "spt", "Easy")
        _emit_ta("trophy", tr_pairs, [s for _, s in tr_pairs], "spt", "Medium")
        _emit_ta("river", rv_pairs, [c for _, c in rv_pairs], "geo", "Medium")
        _emit_ta("extra_gk", ex_pairs, [b for _, b in ex_pairs], "sci", "Easy")

        # Verified 1-to-1 Reverse GK
        _emit_ta_rev("world_cap", cap_pairs, "geo", "Medium")
        _emit_ta_rev("india_state", st_pairs, "geo", "Easy")
        _emit_ta_rev("world_cur", cur_pairs, "gk", "Medium")
        _emit_ta_rev("invention", inv_pairs, "sci", "Medium")
        _emit_ta_rev("book", bk_pairs, "lit", "Medium")
        _emit_ta_rev("landmark", lm_pairs, "geo", "Medium")
        _emit_ta_rev("india_fact", if_pairs, "cul", "Medium")
        _emit_ta_rev("unit", su_pairs, "sci", "Hard")
        _emit_ta_rev("history_yr", yr_pairs, "his", "Hard")
        _emit_ta_rev("trophy", tr_pairs, "spt", "Medium")
        _emit_ta_rev("river", rv_pairs, "geo", "Medium")
        _emit_ta_rev("extra_gk", ex_pairs, "sci", "Easy")

        needed = target - len(by_lang["ta"])
        if needed > 0:
            for rec in generate_exact_math_questions("ta", needed):
                _add(rec)

    for _lang in LANGUAGE_ORDER:
        if _lang == "ta":
            _build_ta()
        else:
            _build_for_lang(_lang)

    combined: List[QuestionRecord] = []
    for _lang in LANGUAGE_ORDER:
        combined.extend(by_lang[_lang])
    return combined


SEED_QUESTIONS = _build_per_language(SEED_QUESTIONS, target=1800)

# Legacy exports required by existing features.py (`from questions import QUESTIONS_EN, QUESTIONS_ML`)
QUESTIONS_ML: List[Tuple[str, List[str], int]] = [
    (q, opts, idx) for lang, q, opts, idx, _exp, _cat, _diff in SEED_QUESTIONS if lang == "ml"
]
QUESTIONS_EN: List[Tuple[str, List[str], int]] = [
    (q, opts, idx) for lang, q, opts, idx, _exp, _cat, _diff in SEED_QUESTIONS if lang == "en"
]
QUESTIONS_TA: List[Tuple[str, List[str], int]] = [
    (q, opts, idx) for lang, q, opts, idx, _exp, _cat, _diff in SEED_QUESTIONS if lang == "ta"
]

