"""Multilingual vocabulary for Symptom Saathi.

Covers Tamil (script), Tanglish (Tamil typed/recognised in Latin letters),
English and Hindi (Devanagari + romanised). Speech recognisers for ta-IN
often return English medical words such as "fever" either in Latin script
or transliterated into Tamil script, so both forms are listed.
"""

# canonical symptom -> list of surface forms
SYMPTOMS: dict[str, list[str]] = {
    "fever": ["காய்ச்சல்", "காய்ச்சல", "ஜுரம்", "ஜூரம்", "ஃபீவர்", "பீவர்", "fever", "kaichal",
              "kaaichal", "kaychal", "juram", "jwaram", "bukhar", "बुखार", "ज्वर", "बुख़ार"],
    "cough": ["இருமல்", "இருமுது", "கஃப்", "cough", "irumal", "khansi", "खांसी", "खाँसी"],
    "headache": ["தலைவலி", "தலை வலி", "தலை வலிக்", "headache", "head ache", "head pain", "thalai vali",
                 "thalaivali", "सिर दर्द", "सिरदर्द", "sir dard"],
    "body_pain": ["உடம்பு வலி", "உடல் வலி", "உடம்பு வலிக்", "உடம்பெல்லாம் வலி", "udambu vali",
                  "udambu valikkudhu", "body pain", "body ache", "bodyache", "बदन दर्द", "शरीर में दर्द",
                  "शरीर दर्द", "badan dard"],
    "vomiting": ["வாந்தி", "வாமிட்", "vomit", "vomiting", "vaanthi", "vanthi", "उल्टी", "ulti", "ultee"],
    "diarrhea": ["வயிற்றுப்போக்கு", "வயித்தால போகுது", "பேதி", "loose motion", "diarrhea", "diarrhoea",
                 "dast", "दस्त", "बार बार शौच"],
    "stomach_pain": ["வயிறு வலி", "வயிற்று வலி", "வயித்து வலி", "வயிறு வலிக்", "vayiru vali", "vayithu vali",
                     "stomach pain", "stomach ache", "abdominal pain", "पेट दर्द", "पेट में दर्द", "pet dard"],
    "chest_pain": ["நெஞ்சு வலி", "நெஞ்சுவலி", "நெஞ்சு வலிக்", "நெஞ்சில் வலி", "nenju vali", "nenjuvali",
                   "chest pain", "chest ache", "सीने में दर्द", "छाती में दर्द", "seene mein dard"],
    "breathlessness": ["மூச்சுத் திணறல்", "மூச்சு திணறல்", "மூச்சு வாங்கு", "மூச்சு விட முடிய", "மூச்சு முட்டு",
                       "moochu thinaral", "moochu vanguthu", "breathless", "breathlessness",
                       "shortness of breath", "difficulty breathing", "breathing difficulty", "cannot breathe",
                       "can't breathe", "सांस फूल", "सांस लेने में", "साँस", "saans"],
    "dizziness": ["தலைச்சுற்றல்", "தலை சுற்று", "தலை சுத்து", "தலைசுத்து", "மயக்கமா", "மயக்கம்", "dizzy",
                  "dizziness", "giddy", "giddiness", "thalai suthu", "mayakkam", "चक्कर", "chakkar"],
    "bleeding": ["இரத்தம்", "ரத்தம்", "இரத்தப்போக்கு", "ரத்தப்போக்கு", "ratham", "bleeding", "blood",
                 "खून", "khoon", "रक्तस्राव"],
    "rash": ["தடிப்பு", "சிவப்பு புள்ளி", "புள்ளி புள்ளியா", "rash", "red spots", "spots on", "दाने",
             "चकत्ते"],
    "sweating": ["வியர்வை", "வியர்க்கு", "வேர்க்கு", "வேர்வை", "sweat", "sweating", "vervai", "पसीना",
                 "paseena"],
    "confusion": ["குழப்பம", "நினைவு இல்ல", "சுயநினைவு", "மயங்கி விழு", "confused", "confusion",
                  "unconscious", "fainted", "बेहोश", "behosh"],
    "seizure": ["வலிப்பு", "fits", "seizure", "convulsion", "valippu", "दौरा", "मिर्गी"],
    "weakness": ["சோர்வு", "களைப்பு", "தெம்பு இல்ல", "weakness", "tired", "weak", "sorvu", "कमजोरी",
                 "कमज़ोरी", "kamzori"],
    "cold": ["சளி", "ஜலதோஷம்", "மூக்கு ஒழுகு", "cold", "runny nose", "sali", "जुकाम", "zukam", "नज़ला"],
    "sore_throat": ["தொண்டை வலி", "தொண்டை கரகர", "thondai vali", "sore throat", "throat pain", "गले में दर्द",
                    "gale mein dard"],
    "burning_urine": ["சிறுநீர் எரிச்சல்", "மூத்திரம் எரிச்ச", "நீர்க்கடுப்பு", "burning urine",
                      "burning urination", "burning while passing urine", "पेशाब में जलन"],
    "pregnancy": ["கர்ப்பம்", "கர்ப்பமா", "pregnant", "pregnancy", "garbam", "गर्भवती", "प्रेग्नेंट"],
    "joint_pain": ["மூட்டு வலி", "மூட்டுவலி", "joint pain", "knee pain", "muttu vali", "जोड़ों में दर्द",
                   "घुटने में दर्द"],
    "blurred_vision": ["பார்வை மங்க", "கண் மங்க", "blurred vision", "blurry", "धुंधला"],
}

# phrases that contain a symptom word but are not that symptom
FALSE_FRIENDS = ["blood pressure", "blood sugar", "blood test", "bp", "இரத்த அழுத்தம்", "ரத்த அழுத்தம்",
                 "இரத்த சர்க்கரை", "cold water", "cold drink"]

NEGATIONS_AFTER = ["இல்லை", "இல்ல", "illa", "illai", "nahi", "nahin", "नहीं", "नही", "not there", "no more"]
NEGATIONS_BEFORE = ["no ", "not ", "without ", "never ", "न ", "बिना "]

SEVERE_WORDS = ["ரொம்ப", "மிகவும்", "அதிகமா", "தாங்க முடியல", "romba", "very", "severe", "a lot",
                "unbearable", "bahut", "बहुत", "ज्यादा", "तेज"]

MEDICINES = {
    "paracetamol": ["paracetamol", "பாராசிட்டமால்", "பாரசிட்டமால்", "dolo", "டோலோ", "crocin", "குரோசின்",
                    "calpol", "पैरासिटामोल", "डोलो"],
    "ibuprofen": ["ibuprofen", "brufen", "combiflam", "காம்பிஃப்ளாம்"],
    "antibiotic": ["antibiotic", "amoxicillin", "azithromycin", "azee", "ஆன்டிபயாடிக்"],
    "cough syrup": ["cough syrup", "syrup", "சிரப்", "இருமல் மருந்து", "कफ सिरप"],
    "ORS": ["ors", "ஓ ஆர் எஸ்", "ओआरएस"],
    "diabetes tablet": ["metformin", "sugar tablet", "சுகர் மாத்திரை", "சர்க்கரை மாத்திரை", "शुगर की गोली"],
    "BP tablet": ["amlodipine", "bp tablet", "பிபி மாத்திரை", "பிரஷர் மாத்திரை", "बीपी की गोली"],
    "insulin": ["insulin", "இன்சுலின்", "इंसुलिन"],
    "home remedy": ["kashayam", "கசாயம்", "kashaya", "kadha", "काढ़ा", "நிலவேம்பு", "nilavembu"],
    "unknown tablet": ["tablet", "மாத்திரை", "maathirai", "mathirai", "goli", "गोली", "दवा", "dawai",
                       "medicine", "மருந்து"],
}

YES = ["ஆம்", "ஆமா", "ஆமாம்", "ஆமாங்க", "ஓம்", "ஆ ஆ", "சரி", "சரிதான்", "இருக்கு", "ஆமாம", "yes", "yeah",
       "yep", "correct", "right", "aama", "aamaa", "aamam", "iruku", "irukku", "sari", "haan", "han", "ha",
       "हाँ", "हां", "हा", "जी", "सही"]
NO = ["இல்லை", "இல்ல", "இல்லைங்க", "இல்லீங்க", "வேண்டாம்", "தவறு", "no", "nope", "not", "wrong", "illa",
      "illai", "illainga", "nahi", "nahin", "नहीं", "नही", "ना", "गलत"]
DONT_KNOW = ["தெரியல", "தெரியாது", "don't know", "dont know", "not sure", "theriyala", "theriyadhu",
             "pata nahi", "पता नहीं", "मालूम नहीं"]

NUMBER_WORDS = {
    "ஒரு": 1, "ஒன்று": 1, "ஒண்ணு": 1, "ரெண்டு": 2, "இரண்டு": 2, "மூணு": 3, "மூன்று": 3, "நாலு": 4,
    "நான்கு": 4, "அஞ்சு": 5, "ஐந்து": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10,
    "oru": 1, "onnu": 1, "rendu": 2, "irandu": 2, "moonu": 3, "munu": 3, "naalu": 4, "nalu": 4, "anju": 5,
    "aaru": 6, "ezhu": 7, "ettu": 8, "ombodhu": 9, "pathu": 10,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "a": 1, "an": 1,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "chhe": 6, "saat": 7, "aath": 8, "das": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9,
    "दस": 10,
}
# Tens for spoken ages ("அறுபத்தி ரெண்டு", "sixty two"). Speech-to-text usually writes digits, but not always.
TENS_WORDS = {
    "இருபது": 20, "இருபத்தி": 20, "இருபத்து": 20, "முப்பது": 30, "முப்பத்தி": 30, "முப்பத்து": 30,
    "நாற்பது": 40, "நாப்பது": 40, "நாற்பத்தி": 40, "நாப்பத்தி": 40, "ஐம்பது": 50, "அம்பது": 50,
    "ஐம்பத்தி": 50, "அம்பத்தி": 50, "அறுபது": 60, "அறுபத்தி": 60, "அறுவது": 60, "எழுபது": 70, "எழுவது": 70,
    "எழுபத்தி": 70, "எண்பது": 80, "எம்பது": 80, "எண்பத்தி": 80, "தொண்ணூறு": 90, "தொண்ணூத்தி": 90,
    "irubathu": 20, "irubathi": 20, "muppathu": 30, "muppathi": 30, "naapathu": 40, "naapathi": 40,
    "ambathu": 50, "ambathi": 50, "aruvathu": 60, "arubathu": 60, "aruvathi": 60, "arubathi": 60,
    "ezhuvathu": 70, "ezhubathu": 70, "ezhuvathi": 70, "embathu": 80, "enbathu": 80, "embathi": 80,
    "thonnooru": 90, "thonnuru": 90,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "bees": 20, "tees": 30, "chalis": 40, "chaalis": 40, "pachas": 50, "pachaas": 50, "saath": 60,
    "sattar": 70, "assi": 80, "nabbe": 90,
    "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
}

# Answers to "Are you a man or a woman?" (matched as whole words)
FEMALE = ["பெண்", "பெண்ணு", "பொண்ணு", "பொம்பள", "பொம்பளை", "பெண்தான்", "பொண்ணுதான்", "pen", "ponnu", "pombala",
          "pombalai", "woman", "female", "lady", "girl", "औरत", "महिला", "स्त्री", "लड़की", "aurat", "mahila"]
MALE = ["ஆண்", "ஆம்பள", "ஆம்பளை", "ஆண்தான்", "aan", "aambala", "ambala", "man", "male", "gent", "boy",
        "आदमी", "पुरुष", "मर्द", "लड़का", "aadmi", "purush"]

DAY_UNITS = ["நாளா", "நாளாக", "நாட்களா", "நாட்கள்", "நாள்", "நாள", "naala", "naal", "nala", "days", "day",
             "din", "दिन"]
WEEK_UNITS = ["வாரமா", "வாரம்", "vaaram", "weeks", "week", "hafte", "hafta", "हफ्ते", "हफ्ता", "सप्ताह"]
YESTERDAY = ["நேத்து", "நேற்று", "nethu", "yesterday", "kal raat", "कल रात", "last night"]

LABELS = {
    "ta": {
        "fever": "காய்ச்சல்", "cough": "இருமல்", "headache": "தலைவலி", "body_pain": "உடல் வலி",
        "vomiting": "வாந்தி", "diarrhea": "வயிற்றுப்போக்கு", "stomach_pain": "வயிற்று வலி",
        "chest_pain": "நெஞ்சு வலி", "breathlessness": "மூச்சுத் திணறல்", "dizziness": "தலைச்சுற்றல்",
        "bleeding": "இரத்தப்போக்கு", "rash": "தடிப்பு", "sweating": "வியர்வை", "confusion": "குழப்பம்",
        "seizure": "வலிப்பு", "weakness": "சோர்வு", "cold": "சளி", "sore_throat": "தொண்டை வலி",
        "burning_urine": "சிறுநீர் எரிச்சல்", "pregnancy": "கர்ப்பம்", "joint_pain": "மூட்டு வலி",
        "blurred_vision": "பார்வை மங்கல்", "unable_to_drink": "தண்ணீர் கூட தங்கவில்லை",
        "low_urine": "சிறுநீர் குறைவு", "radiating_pain": "கை அல்லது தாடைக்குப் பரவும் வலி",
        "days": "நாட்கள்", "day": "நாள்", "none": "எதுவும் இல்லை",
        "paracetamol": "பாராசிட்டமால்", "ibuprofen": "வலி மாத்திரை", "antibiotic": "ஆன்டிபயாடிக்",
        "cough syrup": "இருமல் மருந்து", "ORS": "ஓ.ஆர்.எஸ்", "diabetes tablet": "சர்க்கரை மாத்திரை",
        "BP tablet": "பிபி மாத்திரை", "insulin": "இன்சுலின்", "home remedy": "கசாயம்",
        "unknown tablet": "மாத்திரை",
    },
    "en": {
        "fever": "fever", "cough": "cough", "headache": "headache", "body_pain": "body pain",
        "vomiting": "vomiting", "diarrhea": "loose motions", "stomach_pain": "stomach pain",
        "chest_pain": "chest pain", "breathlessness": "breathlessness", "dizziness": "dizziness",
        "bleeding": "bleeding", "rash": "rash", "sweating": "sweating", "confusion": "confusion",
        "seizure": "seizure", "weakness": "weakness", "cold": "cold", "sore_throat": "sore throat",
        "burning_urine": "burning urine", "pregnancy": "pregnant", "joint_pain": "joint pain",
        "blurred_vision": "blurred vision", "unable_to_drink": "cannot keep fluids down",
        "low_urine": "passing less urine", "radiating_pain": "pain spreading to arm or jaw",
        "days": "days", "day": "day", "none": "none",
    },
    "hi": {
        "fever": "बुखार", "cough": "खांसी", "headache": "सिर दर्द", "body_pain": "बदन दर्द",
        "vomiting": "उल्टी", "diarrhea": "दस्त", "stomach_pain": "पेट दर्द", "chest_pain": "सीने में दर्द",
        "breathlessness": "सांस फूलना", "dizziness": "चक्कर", "bleeding": "खून आना", "rash": "दाने",
        "sweating": "पसीना", "confusion": "बेहोशी या उलझन", "seizure": "दौरा", "weakness": "कमजोरी",
        "cold": "जुकाम", "sore_throat": "गले में दर्द", "burning_urine": "पेशाब में जलन",
        "pregnancy": "गर्भवती", "joint_pain": "जोड़ों में दर्द", "blurred_vision": "धुंधला दिखना",
        "unable_to_drink": "पानी भी नहीं रुकता", "low_urine": "पेशाब कम", "radiating_pain": "दर्द हाथ या जबड़े तक",
        "days": "दिन", "day": "दिन", "none": "कुछ नहीं",
        "paracetamol": "पैरासिटामोल", "ibuprofen": "दर्द की गोली", "antibiotic": "एंटीबायोटिक",
        "cough syrup": "कफ सिरप", "ORS": "ओआरएस", "diabetes tablet": "शुगर की गोली", "BP tablet": "बीपी की गोली",
        "insulin": "इंसुलिन", "home remedy": "काढ़ा", "unknown tablet": "गोली",
    },
}


def label(key: str, lang: str) -> str:
    return LABELS.get(lang, LABELS["en"]).get(key, LABELS["en"].get(key, key.replace("_", " ")))
