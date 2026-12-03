# Text annotation guidelines: Home Speaker messages

Each text is either a **voice command** spoken to the Home Speaker, or a **customer message** sent to its support team. Every text gets three labels: **Intent**, **Sentiment**, and **Named Entities (NER)**.

---

## 1. TEXT - Voice Assistant & Customer Support (Intent Classification)

### Objective
Read the message and select the ONE intent category that best represents what the user wants to do.

### Task Instructions
1. Read the full message before selecting a category.
2. Identify the main purpose of the message.
3. Select only one category, even if multiple intents exist.
4. Choose the dominant intent: what the user MOST wants to happen.
5. If the message asks a question and also gives an opinion or a problem, label the question ("Can I return this? It doesn't work with my TV." → **support_request**).

### Intent Categories
- **set_alarm** → Wake up or be alerted at a set time. "Wake me up" counts. (e.g. "Set an alarm for 7:30")
- **set_timer** → Count down a length of time. (e.g. "Set a timer for 25 minutes")
- **set_reminder** → Be reminded, or remind someone else, to do something. (e.g. "Remind me to call Mom")
- **play_media** → Start music, a podcast, or other audio. (e.g. "Play some jazz")
- **media_control** → Change what is already playing or happening: stop, repeat, louder, quieter, speaker volume. (e.g. "Stop.", "volume down to 30 percent")
- **weather** → Get weather information. (e.g. "Will it rain in Paris?")
- **calendar** → Check a schedule or events. (e.g. "What's on my calendar?")
- **call** → Make a phone call. (e.g. "Call Dr. Lee's office")
- **send_message** → Send a text or message to someone. (e.g. "Text Priya…")
- **smart_home** → Control home devices such as lights or the thermostat (not the speaker's own volume). (e.g. "Turn off the lights")
- **device_help** → Ask how to use or fix the speaker; asks *how* or *why*. (e.g. "How do I reset my speaker?")
- **support_request** → Returns, refunds, warranty, or account questions. (e.g. "Can I return this?")
- **feedback** → Share an opinion or report an experience without asking for anything. (e.g. "Love the sound quality")
- **other** → Greetings, or too unclear to tell. (e.g. "Hey.")

### Quick Tip
Label what the user wants done, not the topic:
- Reports a problem without asking for anything → **feedback** ("I've reset it three times and it still won't pair")
- Asks how or why → **device_help** ("Why won't it pair with my phone?")
- Asks about returns, refunds, or warranty, even if a problem is mentioned → **support_request**

---

## 2. TEXT - Voice Assistant & Customer Support (Sentiment Analysis)

### Objective
Read the message and assign the sentiment label that best reflects the overall feeling expressed.

### Task Instructions
1. Read the full message before selecting a label.
2. Judge the feeling the user expresses, not the topic.
3. Read sarcasm as its real meaning.
4. Treat commands and plain questions as having no feeling, unless they clearly express one.
5. Select only one label.

### Sentiment Labels
- **Positive** → Satisfaction, happiness, praise; a smooth or easy experience. (e.g. "Best purchase I've made this year!")
- **Negative** → Errors, failures, complaints, frustration, anger, including problem reports without angry words, and questions about a repeated failure. (e.g. "It still won't pair with my phone.", "Why does my speaker keep saying it can't connect?")
- **Neutral** → Commands, questions, plain facts, or a single lukewarm comment with no clear feeling. (e.g. "Set a timer for 25 minutes", "It's fine I guess.")
- **Mixed** → Two opposing judgments are both stated: one positive, one negative. (e.g. "Great sound, but the app is confusing.", "Not bad for the price, not great either.")

### Quick Tip
- Sarcasm flips the words: "Oh great, another update that broke my alarms" → **Negative**.
- One lukewarm statement is **Neutral** ("It's fine I guess"). Two opposing judgments are **Mixed** ("not bad…, not great either").

---

## 3. TEXT - Voice Assistant & Customer Support (Named Entity Recognition)

### Objective
Highlight text spans that name a specific person, place, date, time, duration, device, or media item, and assign the correct entity label.

### Task Instructions
1. Read the full text first.
2. Highlight the **complete** name or expression: keep every word that is part of it (e.g. **this weekend**, **every Monday**, **every night**, **this year**, **bedroom speaker**, **Dr. Lee**).
3. Leave out words around it that are not part of it: "the", "my", "at", "on", "in", "for", "by" (e.g. "at **6 pm**", "in the **kitchen**", "my **phone**").
4. Possessive "'s": leave it out when the tool allows. If the tool highlights whole words and can't separate it, include it ("**Dr. Lee's**" is accepted).
5. Tag each occurrence separately. A text with no entities is a valid answer.

### Entity Labels
- **PERSON** → Names of people, and relatives or contact groups used as a name. (e.g. **Mom**, **Priya**, **Dr. Lee**, **Maya**, **family group**)
- **LOCATION** → Cities, places, buildings, and rooms. (e.g. **Seattle**, **Lincoln Elementary**, **kitchen**, **living room**)
- **DATE** → Days, dates, and recurring days, including words like "this" and "every" that belong to them. (e.g. **tomorrow**, **Friday**, **December 12**, **this weekend**, **this year**, **every Monday**, **weekdays**)
- **TIME** → Clock times and parts of the day, including "every" when it belongs to them. (e.g. **6 pm**, **7:30**, **every night**)
- **DURATION** → Lengths of time. (e.g. **25 minutes**, **two minutes**)
- **DEVICE** → Hardware the user owns or controls. A room before a device is part of the device's name, not a separate LOCATION. (e.g. **speaker**, **bedroom speaker**, **phone**, **TV**, **thermostat**, **lights**)
- **MEDIA** → Songs, artists, bands, albums, podcasts, and music genres. Artists and bands are MEDIA, not PERSON. (e.g. **Bohemian Rhapsody**, **Queen**, **Morning Brief**, **jazz**)

### Do not highlight
- Relationships that aren't used as a name: "my husband", "my daughter", "the kids" (but do tag a name next to them: "my daughter **Maya**")
- Numbers and counts that aren't times or durations: "30 percent", "70 degrees", "three times", "four tries"
- Apps, features, settings, and qualities: "the app", "voice profiles", "volume", "sound", "timer", "calendar"
- Departments and services: "customer support", "Wi-Fi"
- Vague requests: "something relaxing", "bedtime stories"

### Quick Tip
Highlight the whole expression, nothing around it: "call **Mom** at **6 pm** **tomorrow**", "weather **this weekend**", "remind me **every Monday**". Quick checks: DEVICE = can you touch it? MEDIA = can you play it? DURATION = is it a length of time?
