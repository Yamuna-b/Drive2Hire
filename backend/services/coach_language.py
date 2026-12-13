"""Offline coaching templates in every supported interview language."""
TEMPLATES={
 'English':('Describe a project where you used {skill}. What failed, how did you debug it, and what would you change?', 'Build a small {skill} project, add tests, and document a measurable outcome.', 'Review your {skill} example: explain the failing case, debugging steps, tradeoff and a test or repository link. If you have not used it, start with a small exercise.'),
 'Tamil':('{skill} பயன்படுத்திய ஒரு திட்டத்தை விவரிக்கவும். என்ன தவறு ஏற்பட்டது? எவ்வாறு பிழை நீக்கினீர்கள்? எதை மாற்றுவீர்கள்?', '{skill} பயன்படுத்தி ஒரு சிறிய திட்டத்தை உருவாக்கி, சோதனைகளைச் சேர்த்து, அளவிடக்கூடிய முடிவைப் பதிவு செய்யவும்.', 'உங்கள் {skill} எடுத்துக்காட்டில் தோல்வியடைந்த நிலை, பிழை நீக்கப் படிகள், தேர்வுகளுக்கான காரணம் மற்றும் சோதனை அல்லது களஞ்சிய இணைப்பை விளக்கவும். பயன்படுத்தியதில்லை என்றால் சிறிய பயிற்சியுடன் தொடங்கவும்.'),
 'Hindi':('ऐसे प्रोजेक्ट का वर्णन करें जिसमें आपने {skill} इस्तेमाल किया। क्या विफल हुआ, कैसे ठीक किया और क्या बदलेंगे?', '{skill} का छोटा प्रोजेक्ट बनाएँ, tests जोड़ें और मापने योग्य परिणाम लिखें।', 'अपने {skill} उदाहरण में विफल स्थिति, debugging के कदम, निर्णय के कारण और test या repository link बताएँ। इस्तेमाल नहीं किया है तो छोटे अभ्यास से शुरू करें।'),
 'Telugu':('మీరు {skill} ఉపయోగించిన ప్రాజెక్ట్‌ను వివరించండి. ఏది విఫలమైంది? ఎలా debug చేశారు? ఏమి మారుస్తారు?', '{skill}తో చిన్న ప్రాజెక్ట్ నిర్మించి, tests జోడించి, కొలవగల ఫలితాన్ని నమోదు చేయండి.', 'మీ {skill} ఉదాహరణలో విఫలమైన పరిస్థితి, debugging దశలు, నిర్ణయానికి కారణం మరియు test లేదా repository link వివరించండి. ఉపయోగించకపోతే చిన్న అభ్యాసంతో ప్రారంభించండి.'),
 'Bengali':('যে প্রোজেক্টে {skill} ব্যবহার করেছেন তা বর্ণনা করুন। কী ব্যর্থ হয়েছিল, কীভাবে debug করেছেন এবং কী বদলাবেন?', '{skill} দিয়ে ছোট প্রোজেক্ট তৈরি করুন, tests যোগ করুন এবং পরিমাপযোগ্য ফল লিখুন।', 'আপনার {skill} উদাহরণে ব্যর্থ পরিস্থিতি, debugging-এর ধাপ, সিদ্ধান্তের কারণ এবং test বা repository link বলুন। ব্যবহার না করলে ছোট অনুশীলন দিয়ে শুরু করুন।')
}

def local_coaching(skills, language, has_answers):
    question,recommendation,review=TEMPLATES[language]
    return [question.format(skill=s) for s in skills],[(review if has_answers else recommendation).format(skill=s) for s in skills]
