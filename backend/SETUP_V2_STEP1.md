# 🚀 Chat-Bot V2 - שלב 1: התקנה ובדיקה בסיסית

## מה יצרנו בשלב 1:

### 📁 מבנה תיקיות חדש:
```
backend/
├── app/
│   ├── core/           # קונפיגורציה והגדרות
│   ├── rag/            # עיבוד מסמכים וחיפוש
│   ├── agents/         # Multi-Agent System
│   │   └── tools/      # כלים ספציפיים לכל Agent
│   ├── api/            # API endpoints (נשאר כמו שהיה)
│   └── models/         # מודלים של DB (נשאר כמו שהיה)
├── data/               # נתונים (DB, vector store)
│   └── chroma/         # ChromaDB
└── tests/
    └── sanity_check.py # בדיקה בסיסית
```

### 📦 קבצים חדשים:
- `requirements-v2.txt` - חבילות Python חדשות
- `env.example` - דוגמה להגדרות סביבה
- `app/core/config.py` - קונפיגורציה גמישה
- `tests/sanity_check.py` - בדיקת חיבור בסיסית

---

## 🔧 הוראות התקנה:

### שלב 1: הכנת Google API Key
1. לך ל-[Google AI Studio](https://makersuite.google.com/app/apikey)
2. התחבר עם חשבון Google
3. צור API key חדש
4. העתק את ה-API key

### שלב 2: הגדרת סביבה
```bash
# העתק את קובץ ההגדרות
copy env.example .env

# ערוך את .env והוסף את ה-API key שלך
# GOOGLE_API_KEY=your_actual_api_key_here
```

### שלב 3: התקנת חבילות
```bash
# התקן את החבילות החדשות
pip install -r requirements-v2.txt
```

### שלב 4: בדיקה בסיסית
```bash
# הרץ את הבדיקה הבסיסית
python tests/sanity_check.py
```

---

## ✅ מה אמור לקרות בבדיקה:

### בדיקת קונפיגורציה:
```
🔧 Testing configuration...
✅ LLM Provider: google
✅ LLM Model: gemini-1.5-flash
✅ Embeddings Provider: google
✅ Embeddings Model: text-embedding-004
```

### בדיקת חיבור ל-LLM:
```
🤖 Testing LLM connection...
✅ LLM Response: Hello from V2!
```

### בדיקת embeddings:
```
🔤 Testing embeddings...
✅ Embedding generated: 768 dimensions
✅ First 5 values: [0.1, -0.2, 0.3, ...]
```

### בדיקת vector store:
```
🗄️  Testing vector store...
✅ Vector store created and tested
✅ Retrieved 1 documents
✅ Document content: This is a test document for V2...
```

### תוצאה סופית:
```
📊 Sanity Check Results:
✅ All tests passed (4/4)
🎉 V2 system is ready!
```

---

## 🚨 פתרון בעיות:

### שגיאה: "Google API key is required"
- ודא שהוספת את ה-API key ל-`.env`
- ודא שהקובץ נקרא `.env` (לא `env.example`)

### שגיאה: "ModuleNotFoundError"
- הרץ: `pip install -r requirements-v2.txt`
- ודא שאתה בתיקיית `backend`

### שגיאה: "Permission denied" ב-ChromaDB
- ודא שתיקיית `data/chroma` נוצרה
- נסה להריץ PowerShell כ-Administrator

---

## 📋 מה הבא?

אחרי שהבדיקה תעבור בהצלחה, נעבור לשלב 2:
- יצירת BaseAgent עם LangChain
- המרת Research Agent ל-RAG עם ChromaDB
- בדיקת שאילה על PDF

---

## 💡 טיפים:

1. **שמור את ה-API key במקום בטוח** - אל תשתף אותו
2. **Google Gemini חינמי** - יש לך 60 בקשות לדקה
3. **ChromaDB נשמר מקומית** - הנתונים לא נעלמים בין הרצות
4. **אם משהו לא עובד** - בדוק את הלוגים ב-console

**מחכה לאישור שהבדיקה עברה! 🎯**
