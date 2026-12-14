"""Fixed messages in English and Hindi."""

CHOOSE_LANGUAGE = (
    "Namaste! I am Saathi, an AI learning tool for students.\n"
    "Please choose your language / कृपया भाषा चुनिए:\n"
    "1 - English\n2 - हिंदी (Hindi)\nReply 1 or 2."
)

T = {
 "en": {
  "consent": ("Before we start: I am Saathi, an AI learning tool, not a human. To help you better I will save your name, "
              "class, goals and progress, and your teacher may see your progress. You can delete everything any time with /delete. "
              "Do you agree? Reply YES or NO."),
  "consent_no": "No problem. I have not saved anything. Send /start if you change your mind.",
  "consent_retry": "Please reply YES or NO.",
  "ask_name": "Great! What is your name?",
  "ask_class": "Nice to meet you, {name}! Which class are you in? Reply with a number from 1 to 12.",
  "bad_class": "Please reply with your class as a number from 1 to 12.",
  "welcome": ("Welcome, {name}! I can help you explore careers in Arts, Science and Commerce, try small missions, and set goals.\n"
              "Remember: I am an AI learning tool, so I may make mistakes. Please check important things with your teacher.\n\n"
              "Commands: /goal, /task, /done, /mission, /checkin, /tasks, /goals, /language, /privacy, /delete, /help\n\n"
              "To begin: what do you enjoy doing most in school or at home?"),
  "welcome_back": "Welcome back, {name}! What would you like to do today? Try /task, /mission or just ask me something.",
  "help": ("I am Saathi, an AI learning tool (not a human).\n"
           "/goal <your goal> - save a goal\n/goals - see your goals\n/task - get one small task\n/tasks - see open tasks\n"
           "/done <how it went> - finish your oldest open task\n/mission - try an Arts, Science or Commerce mission\n"
           "/checkin - tell me how confident you feel about your future (1 to 5)\n/language - change language\n"
           "/privacy - what I save\n/delete - delete all your data"),
  "ai_error": "Sorry, I could not think of an answer right now. Please try again in a few minutes.",
  "need_goal": "First tell me a goal, like: /goal I want to become a designer",
  "goal_saved": "Goal saved: {goal}\nNow try /task to get a small first step.",
  "goal_usage": "Write your goal after the command, like: /goal I want to become a designer",
  "no_goals": "You have no goals yet. Try: /goal I want to become a designer",
  "goals_head": "Your goals:\n{items}",
  "task_new": "Your task:\n{task}\n\nWhen you finish, send /done and one line on how it went.",
  "tasks_none": "No open tasks. Try /task to get one.",
  "tasks_head": "Open tasks:\n{items}",
  "done_none": "You have no open task. Try /task to get one.",
  "done_ok": "Well done, {name}! Task finished: {task}\nTry /task for the next step, or /checkin to tell me how you feel.",
  "checkin_prompt": "How confident do you feel about your future career? Choose 1 (not at all) to 5 (very confident).",
  "checkin_saved": "Thank you. Saved: {score}/5.{change}",
  "checkin_change": " Your first score was {first}/5.",
  "checkin_usage": "Send a number from 1 to 5, like /checkin 3",
  "mission_list": "Pick a mission:\n/mission arts - {arts}\n/mission science - {science}\n/mission commerce - {commerce}",
  "mission_start": "Mission: {title}\n\n{steps}\n\nWhen you finish, send /done and one line on what you learned.",
  "language_ask": "Choose your language:\n1 - English\n2 - हिंदी (Hindi)\nReply 1 or 2.",
  "language_set": "Language changed to English.",
  "privacy": ("I save: your name, class, language, goals, tasks, short memory notes and recent messages. "
              "Your teacher can see your goals and progress. I never ask for your phone number or address. "
              "Send /delete to remove everything."),
  "deleted": "All your data has been deleted. Send /start to begin again.",
  "followup_task": "Hi {name}, how did your task go? \"{task}\"\nWhen you finish, send /done and one line about it.",
  "followup_checkin": "Hi {name}! A quick check-in: how confident do you feel about your future career? Choose 1 to 5.",
  "not_teacher": "This command is only for teachers.",
  "unknown": "I do not know that command. Send /help to see what I can do.",
  "start_first": "Please send /start first.",
 },
 "hi": {
  "consent": ("शुरू करने से पहले: मैं साथी हूँ, एक AI लर्निंग टूल, इंसान नहीं। आपकी बेहतर मदद के लिए आपका नाम, कक्षा, लक्ष्य और प्रगति सेव की जाएगी, "
              "और आपके शिक्षक आपकी प्रगति देख सकते हैं। आप कभी भी /delete से सब कुछ हटा सकते हैं। क्या आप सहमत हैं? हाँ या नहीं लिखिए।"),
  "consent_no": "कोई बात नहीं। मैंने कुछ भी सेव नहीं किया है। मन बदले तो /start भेजिए।",
  "consent_retry": "कृपया हाँ या नहीं लिखिए।",
  "ask_name": "बहुत अच्छा! आपका नाम क्या है?",
  "ask_class": "आपसे मिलकर अच्छा लगा, {name}! आप किस कक्षा में हैं? 1 से 12 के बीच संख्या लिखिए।",
  "bad_class": "कृपया अपनी कक्षा 1 से 12 के बीच संख्या में लिखिए।",
  "welcome": ("स्वागत है, {name}! मैं आपको कला, विज्ञान और वाणिज्य के करियर समझने, छोटे मिशन आज़माने और लक्ष्य बनाने में मदद कर सकता हूँ।\n"
              "ध्यान रखिए: मैं एक AI लर्निंग टूल हूँ, इसलिए गलती कर सकता हूँ। ज़रूरी बातें अपने शिक्षक से भी पूछिए।\n\n"
              "कमांड: /goal, /task, /done, /mission, /checkin, /tasks, /goals, /language, /privacy, /delete, /help\n\n"
              "शुरू करने के लिए बताइए: स्कूल या घर में आपको सबसे ज़्यादा क्या करना पसंद है?"),
  "welcome_back": "वापस स्वागत है, {name}! आज क्या करना चाहेंगे? /task, /mission आज़माइए या मुझसे कुछ भी पूछिए।",
  "help": ("मैं साथी हूँ, एक AI लर्निंग टूल (इंसान नहीं)।\n"
           "/goal <आपका लक्ष्य> - लक्ष्य सेव करें\n/goals - अपने लक्ष्य देखें\n/task - एक छोटा काम पाएँ\n/tasks - खुले काम देखें\n"
           "/done <कैसा रहा> - सबसे पुराना खुला काम पूरा करें\n/mission - कला, विज्ञान या वाणिज्य का मिशन\n"
           "/checkin - अपने भविष्य को लेकर भरोसा बताइए (1 से 5)\n/language - भाषा बदलें\n"
           "/privacy - मैं क्या सेव करता हूँ\n/delete - अपना सारा डेटा हटाएँ"),
  "ai_error": "माफ़ कीजिए, अभी जवाब नहीं सोच पाया। कृपया कुछ मिनट बाद फिर कोशिश कीजिए।",
  "need_goal": "पहले एक लक्ष्य बताइए, जैसे: /goal मुझे डिज़ाइनर बनना है",
  "goal_saved": "लक्ष्य सेव हुआ: {goal}\nअब /task से पहला छोटा कदम पाइए।",
  "goal_usage": "कमांड के बाद अपना लक्ष्य लिखिए, जैसे: /goal मुझे डिज़ाइनर बनना है",
  "no_goals": "अभी कोई लक्ष्य नहीं है। आज़माइए: /goal मुझे डिज़ाइनर बनना है",
  "goals_head": "आपके लक्ष्य:\n{items}",
  "task_new": "आपका काम:\n{task}\n\nपूरा होने पर /done भेजिए और एक लाइन में बताइए कैसा रहा।",
  "tasks_none": "कोई खुला काम नहीं है। /task से एक पाइए।",
  "tasks_head": "खुले काम:\n{items}",
  "done_none": "आपका कोई खुला काम नहीं है। /task से एक पाइए।",
  "done_ok": "शाबाश, {name}! काम पूरा हुआ: {task}\nअगले कदम के लिए /task आज़माइए, या /checkin से बताइए कैसा लग रहा है।",
  "checkin_prompt": "अपने भविष्य के करियर को लेकर आपको कितना भरोसा है? 1 (बिल्कुल नहीं) से 5 (बहुत ज़्यादा) चुनिए।",
  "checkin_saved": "धन्यवाद। सेव हुआ: {score}/5.{change}",
  "checkin_change": " आपका पहला स्कोर {first}/5 था।",
  "checkin_usage": "1 से 5 के बीच संख्या भेजिए, जैसे /checkin 3",
  "mission_list": "एक मिशन चुनिए:\n/mission arts - {arts}\n/mission science - {science}\n/mission commerce - {commerce}",
  "mission_start": "मिशन: {title}\n\n{steps}\n\nपूरा होने पर /done भेजिए और एक लाइन में बताइए आपने क्या सीखा।",
  "language_ask": "भाषा चुनिए:\n1 - English\n2 - हिंदी (Hindi)\n1 या 2 लिखिए।",
  "language_set": "भाषा हिंदी कर दी गई।",
  "privacy": ("मैं सेव करता हूँ: आपका नाम, कक्षा, भाषा, लक्ष्य, काम, छोटे मेमोरी नोट्स और हाल के संदेश। "
              "आपके शिक्षक आपके लक्ष्य और प्रगति देख सकते हैं। मैं कभी आपका फ़ोन नंबर या पता नहीं माँगता। "
              "सब कुछ हटाने के लिए /delete भेजिए।"),
  "deleted": "आपका सारा डेटा हटा दिया गया है। दोबारा शुरू करने के लिए /start भेजिए।",
  "followup_task": "नमस्ते {name}, आपका काम कैसा रहा? \"{task}\"\nपूरा होने पर /done भेजिए और एक लाइन में बताइए।",
  "followup_checkin": "नमस्ते {name}! छोटा सा चेक-इन: अपने भविष्य के करियर को लेकर कितना भरोसा है? 1 से 5 चुनिए।",
  "not_teacher": "यह कमांड सिर्फ़ शिक्षकों के लिए है।",
  "unknown": "यह कमांड मुझे नहीं आती। /help भेजकर देखिए मैं क्या कर सकता हूँ।",
  "start_first": "कृपया पहले /start भेजिए।",
 },
}

YES = {"yes", "y", "yeah", "ok", "okay", "haan", "han", "ha", "haa", "हाँ", "हां", "हा", "जी", "जी हाँ", "1"}
NO = {"no", "n", "nahi", "nahin", "nope", "नहीं", "नही", "ना", "2"}
