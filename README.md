# 🤖 Attendance Bot — 3 Classes Setup Guide

Auto-marks attendance for all 3 of your classes:
| Class | Time |
|---|---|
| Class 1 | 2:00 PM – 4:00 PM |
| Class 2 | 4:30 PM – 7:00 PM |
| Class 3 | 7:15 PM – 8:30 PM |

The bot checks every **20 seconds** during each class and clicks the attendance popup the moment it appears — well within the 15-minute window.

---

## ⚙️ Step 1 — Install Python & Dependencies

Open Command Prompt and run:

```
pip install selenium webdriver-manager plyer
```

---

## 🔧 Step 2 — Fill in config.json

| Field | What to put |
|---|---|
| `portal_url` | Login page URL of your college portal |
| `username` | Your roll number / student ID / email |
| `password` | Your portal password |
| `username_selector` | CSS selector for the username input field |
| `password_selector` | CSS selector for the password input field |
| `login_button_selector` | CSS selector for the login button |
| `attendance_button_keywords` | Words found in the attendance button (keep defaults or add your own) |
| `attendance_button_selector` | (Optional) direct CSS selector for the attendance button |
| `popup_selector` | (Optional) CSS selector for the attendance popup itself |
| `check_interval_seconds` | How often to check — 20 seconds is safe |
| `headless` | `true` = runs silently, `false` = shows the browser window |

### 🔍 How to find CSS Selectors

1. Open your college portal in Chrome
2. Right-click on the username/password field → **Inspect**
3. Find the `id="..."` attribute on the element
4. Use `#id_value` as the selector (e.g. `#user_login`)

---

## ▶️ Step 3 — Run the Bot

```
python attendance_bot.py
```

- Start it any time before 2 PM — it will wait automatically
- During each class it checks every 20 seconds
- Between classes it sleeps until the next one starts
- Desktop notification sent each time attendance is marked
- End-of-day summary shows which classes were marked ✅ / missed ❌
- Full log saved to `attendance_bot.log`

---

## 🪟 Auto-start with Windows Task Scheduler (Recommended)

1. Open **Task Scheduler** → Create Basic Task
2. Name: "Attendance Bot"
3. Trigger: **Daily** at **1:55 PM**
4. Action: Start a program → `python.exe`
5. Arguments: full path to `attendance_bot.py`
6. Start in: folder containing the bot

---

## ❓ Troubleshooting

| Problem | Fix |
|---|---|
| Login fails | Check `username_selector`, `password_selector`, `login_button_selector` |
| Button not found | Add keywords to `attendance_button_keywords` or set `attendance_button_selector` |
| Popup not detected | Inspect the popup element in Chrome and set `popup_selector` |
| ChromeDriver error | Run `pip install --upgrade webdriver-manager` |
| No desktop popup | Run `pip install plyer` |
