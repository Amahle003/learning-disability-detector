"""Question bank for the screening questionnaire.

The items are original, plain-language statements covering five areas that are
commonly associated with specific learning differences. This is a *screening
aid*, NOT a validated clinical instrument, and it cannot diagnose anything.
"""

SCALE = [(0, "Never"), (1, "Rarely"), (2, "Sometimes"), (3, "Often"), (4, "Very often")]
MAX_PER_ITEM = 4

DOMAINS = {
    "reading": {
        "label": "Reading and spelling",
        "related_to": "Dyslexia",
        "intro": "How reading, decoding words and spelling feel for you.",
        "items": [
            "I read much more slowly than the people I study with.",
            "I have to read the same sentence several times before it sinks in.",
            "I mix up letters or words that look alike, such as b and d, or was and saw.",
            "I avoid reading aloud because I stumble over words.",
            "I find it hard to sound out words I haven't seen before.",
            "I spell the same word differently each time I write it.",
        ],
        "student_tips": [
            "Use text-to-speech or audiobooks alongside printed material.",
            "Try a reading ruler or coloured overlay to keep your place on the line.",
            "Ask for slides and reading lists ahead of time so you can preview them.",
            "Turn on a spell-checker that offers phonetic suggestions.",
        ],
        "lecturer_strategies": [
            "Share slides and reading lists in advance, in an editable digital format.",
            "Use a clear sans-serif font at 12-14pt or larger with generous spacing.",
            "Allow extra time for reading-heavy tasks and assessments.",
            "Mark for content; avoid penalising spelling unless spelling is what is assessed.",
        ],
    },
    "writing": {
        "label": "Handwriting and written expression",
        "related_to": "Dysgraphia",
        "intro": "How getting your ideas onto paper feels for you.",
        "items": [
            "My handwriting is hard for other people, or for me, to read.",
            "Writing by hand tires or hurts my hand quickly.",
            "I know what I want to say but struggle to organise it on paper.",
            "My written work looks much weaker than what I can explain out loud.",
            "I find it hard to keep writing level or to space letters and words evenly.",
            "I need much more time than others to finish written tasks.",
        ],
        "student_tips": [
            "Type your notes, or try speech-to-text, when handwriting slows you down.",
            "Plan with a mind map or bullet list before writing full sentences.",
            "Write in short sessions and rest your hand in between.",
            "Ask whether you can show your knowledge orally or with a recording.",
        ],
        "lecturer_strategies": [
            "Accept typed responses and allow assistive technology.",
            "Provide writing frames or templates for longer tasks.",
            "Allow extra time for written work and exams.",
            "Offer oral or recorded alternatives where the learning outcome allows.",
        ],
    },
    "maths": {
        "label": "Numbers and maths",
        "related_to": "Dyscalculia",
        "intro": "How numbers, time and quantities feel for you.",
        "items": [
            "I find it hard to estimate amounts, distances or how long something will take.",
            "I get confused by digits and symbols, such as 17 and 71, or + and x.",
            "I struggle to remember maths facts such as times tables.",
            "I find it difficult to work out change, tips or a budget.",
            "I lose track of the steps in a multi-step problem.",
            "Reading clocks, calendars or timetables is difficult for me.",
        ],
        "student_tips": [
            "Use a calculator, number line or worked-example sheet where allowed.",
            "Write each step of a problem on its own line.",
            "Use colour to separate operations and units.",
            "Practise with real-life examples such as budgets and timetables.",
        ],
        "lecturer_strategies": [
            "Provide formula sheets and fully worked examples.",
            "Break multi-step problems into labelled stages.",
            "Allow calculators and extra time where the outcome allows.",
            "Introduce the idea with visuals and real-world examples before the procedure.",
        ],
    },
    "attention": {
        "label": "Focus and organisation",
        "related_to": "ADHD (inattentive)",
        "intro": "How staying on task and keeping track of things feels for you.",
        "items": [
            "I have trouble staying focused during lectures or long tasks.",
            "I make careless mistakes because I miss details.",
            "I start tasks but leave them unfinished.",
            "I forget appointments, deadlines or instructions.",
            "I often lose things I need, such as keys, notes or my phone.",
            "Noises or movement around me easily pull me off task.",
        ],
        "student_tips": [
            "Work in 25-minute blocks with short breaks.",
            "Put every deadline in one calendar and set reminders.",
            "Sit away from doors and windows, and use headphones when studying.",
            "Keep one spot for keys, phone and notes.",
        ],
        "lecturer_strategies": [
            "Give written summaries of spoken instructions and deadlines.",
            "Break large assignments into dated milestones.",
            "Offer recorded lectures and short, structured sessions with breaks.",
            "Provide a low-distraction venue for tests where appropriate.",
        ],
    },
    "hyperactivity": {
        "label": "Restlessness and impulsivity",
        "related_to": "ADHD (hyperactive/impulsive)",
        "intro": "How sitting still, waiting and acting on impulse feel for you.",
        "items": [
            "I feel restless or fidget when I have to sit still.",
            "I feel always on the go and find it hard to relax.",
            "I talk a lot, or find it hard to wait my turn in a conversation.",
            "I interrupt people or finish their sentences.",
            "I act or decide quickly without thinking through the consequences.",
            "I find it hard to wait in queues or for my turn.",
        ],
        "student_tips": [
            "Plan movement breaks; stand or walk while reviewing notes.",
            "Use a quiet fidget tool to channel restless energy.",
            "Pause for a few seconds before replying or deciding something important.",
            "Regular exercise helps many people with restlessness.",
        ],
        "lecturer_strategies": [
            "Allow short movement breaks and flexible seating.",
            "Use active-learning tasks and change format often.",
            "Set clear turn-taking structures for discussions.",
            "Give timely, specific feedback.",
        ],
    },
}

# Flat, ordered list of questions with stable ids such as "reading-1".
QUESTIONS = [
    {"id": f"{key}-{i}", "domain": key, "text": text}
    for key, dom in DOMAINS.items()
    for i, text in enumerate(dom["items"], start=1)
]
